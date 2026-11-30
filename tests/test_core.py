"""
Unit Tests for Biomechanics & MediaPipe Core Engine
==================================================
Tests all modules:
- core.pose_detector
- core.kinematics
- core.spine_spline
- core.ergonomics_engine
- core.ghost_avatar
- core.signal_filter
"""

import unittest
import numpy as np
import cv2

from core.pose_detector import (
    LandmarkIndex,
    POSE_CONNECTIONS,
    Landmark2D,
    Landmark3D,
    IntermediatePoints,
    PoseLandmarksResult,
    PoseDetector,
)
from core.kinematics import (
    calculate_angle_3pt,
    calculate_trunk_inclination,
    calculate_knee_flexion,
    calculate_neck_flexion,
    calculate_elbow_flexion,
    calculate_shoulder_flexion,
    calculate_wrist_angle,
    calculate_reach_height,
    determine_side_profile,
    compute_body_dimensions,
)
from core.spine_spline import (
    compute_spine_spline,
    curvature_to_gradient_color,
    render_spine_spline,
    SpineSplineResult,
)
from core.ergonomics_engine import (
    RiskLevel,
    REBA_TABLE_A,
    REBA_TABLE_B,
    REBA_TABLE_C,
    evaluate_reba,
    calculate_niosh_rwl,
    calculate_l5s1_torque,
    ErgonomicsEngine,
)
from core.ghost_avatar import (
    GhostAvatarResult,
    GhostAvatarSynthesizer,
)
from core.signal_filter import (
    OneEuroFilter,
    SavitzkyGolayFilter,
    LandmarkTemporalFilter,
)


class TestPoseDetector(unittest.TestCase):
    """Tests for core.pose_detector module."""

    def test_landmark_indices(self):
        self.assertEqual(int(LandmarkIndex.NOSE), 0)
        self.assertEqual(int(LandmarkIndex.LEFT_SHOULDER), 11)
        self.assertEqual(int(LandmarkIndex.RIGHT_SHOULDER), 12)
        self.assertEqual(int(LandmarkIndex.LEFT_HIP), 23)
        self.assertEqual(int(LandmarkIndex.RIGHT_HIP), 24)
        self.assertEqual(int(LandmarkIndex.LEFT_ANKLE), 27)
        self.assertEqual(int(LandmarkIndex.RIGHT_ANKLE), 28)
        self.assertGreater(len(POSE_CONNECTIONS), 15)

    def test_intermediate_points_computation(self):
        # Create synthetic pixel coordinates (33, 2) and world (33, 3)
        pixels = np.zeros((33, 2), dtype=np.float32)
        world = np.zeros((33, 3), dtype=np.float32)

        # Left shoulder at (100, 200), Right shoulder at (200, 200)
        pixels[LandmarkIndex.LEFT_SHOULDER] = [100.0, 200.0]
        pixels[LandmarkIndex.RIGHT_SHOULDER] = [200.0, 200.0]
        world[LandmarkIndex.LEFT_SHOULDER] = [-0.20, -0.50, 0.0]
        world[LandmarkIndex.RIGHT_SHOULDER] = [0.20, -0.50, 0.0]

        # Left hip at (120, 400), Right hip at (180, 400)
        pixels[LandmarkIndex.LEFT_HIP] = [120.0, 400.0]
        pixels[LandmarkIndex.RIGHT_HIP] = [180.0, 400.0]
        world[LandmarkIndex.LEFT_HIP] = [-0.15, 0.0, 0.0]
        world[LandmarkIndex.RIGHT_HIP] = [0.15, 0.0, 0.0]

        # Nose at (150, 100)
        pixels[LandmarkIndex.NOSE] = [150.0, 100.0]
        world[LandmarkIndex.NOSE] = [0.0, -0.75, 0.0]

        inter = PoseDetector._compute_intermediate_points(pixels, world)

        # Mid-shoulder should be (150, 200)
        np.testing.assert_allclose(inter.mid_shoulder_2d, [150.0, 200.0], atol=1e-3)
        np.testing.assert_allclose(inter.mid_shoulder_3d, [0.0, -0.50, 0.0], atol=1e-3)

        # Mid-hip should be (150, 400)
        np.testing.assert_allclose(inter.mid_hip_2d, [150.0, 400.0], atol=1e-3)
        np.testing.assert_allclose(inter.mid_hip_3d, [0.0, 0.0, 0.0], atol=1e-3)

        # Cervical base should be between mid-shoulder and head
        self.assertLess(inter.cervical_base_2d[1], inter.mid_shoulder_2d[1])
        # Thoracic midpoint should be between cervical base and mid-hip
        self.assertGreater(inter.thoracic_midpoint_2d[1], inter.cervical_base_2d[1])
        self.assertLess(inter.thoracic_midpoint_2d[1], inter.mid_hip_2d[1])

    def test_pose_landmarks_result_getters(self):
        res = PoseLandmarksResult(
            detected=True,
            image_shape=(480, 640),
            landmarks_2d_pixels=np.ones((33, 2), dtype=np.float32) * 50.0,
            landmarks_3d_meters=np.ones((33, 3), dtype=np.float32) * 0.5,
            visibilities=np.ones(33, dtype=np.float32) * 0.95,
        )
        np.testing.assert_allclose(res.get_2d(LandmarkIndex.NOSE), [50.0, 50.0])
        np.testing.assert_allclose(res.get_3d(LandmarkIndex.NOSE), [0.5, 0.5, 0.5])
        self.assertAlmostEqual(res.get_visibility(LandmarkIndex.NOSE), 0.95, places=2)

    def test_detector_empty_frame(self):
        detector = PoseDetector(static_image_mode=True, model_complexity=0)
        empty_img = np.zeros((100, 100, 3), dtype=np.uint8)
        res = detector.process_frame(empty_img)
        self.assertIsInstance(res, PoseLandmarksResult)
        # Empty black frame should not crash
        self.assertFalse(res.detected)
        detector.close()

    def test_draw_landmarks(self):
        detector = PoseDetector(static_image_mode=True, model_complexity=0)
        canvas = np.zeros((200, 200, 3), dtype=np.uint8)
        res = PoseLandmarksResult(
            detected=True,
            image_shape=(200, 200),
            landmarks_2d_pixels=np.full((33, 2), 100.0, dtype=np.float32),
            visibilities=np.ones(33, dtype=np.float32),
        )
        drawn = detector.draw_landmarks(canvas, res)
        self.assertEqual(drawn.shape, canvas.shape)
        detector.close()


class TestKinematics(unittest.TestCase):
    """Tests for core.kinematics module."""

    def test_calculate_angle_3pt_2d(self):
        # 90 degree angle
        a = np.array([0.0, 1.0])
        b = np.array([0.0, 0.0])
        c = np.array([1.0, 0.0])
        angle = calculate_angle_3pt(a, b, c)
        self.assertAlmostEqual(angle, 90.0, places=3)

        # 180 degree straight line
        a = np.array([0.0, 1.0])
        b = np.array([0.0, 0.0])
        c = np.array([0.0, -1.0])
        angle = calculate_angle_3pt(a, b, c)
        self.assertAlmostEqual(angle, 180.0, places=3)

        # 45 degree angle
        a = np.array([1.0, 1.0])
        b = np.array([0.0, 0.0])
        c = np.array([1.0, 0.0])
        angle = calculate_angle_3pt(a, b, c)
        self.assertAlmostEqual(angle, 45.0, places=3)

        # Degenerate zero vector
        angle_zero = calculate_angle_3pt(b, b, c)
        self.assertEqual(angle_zero, 0.0)

    def test_calculate_angle_3pt_3d(self):
        # Orthogonal axes in 3D
        a = np.array([1.0, 0.0, 0.0])
        b = np.array([0.0, 0.0, 0.0])
        c = np.array([0.0, 0.0, 1.0])
        angle = calculate_angle_3pt(a, b, c)
        self.assertAlmostEqual(angle, 90.0, places=3)

    def test_calculate_trunk_inclination_2d(self):
        # Perfectly upright standing in image coordinates (Y points down, up is [0, -1])
        mid_hip = np.array([100.0, 500.0])
        mid_shoulder_upright = np.array([100.0, 200.0])
        angle_upright = calculate_trunk_inclination(mid_hip, mid_shoulder_upright)
        self.assertAlmostEqual(angle_upright, 0.0, places=3)

        # 90 degrees horizontal stoop
        mid_shoulder_stoop = np.array([400.0, 500.0])
        angle_stoop = calculate_trunk_inclination(mid_hip, mid_shoulder_stoop)
        self.assertAlmostEqual(angle_stoop, 90.0, places=3)

        # 45 degrees forward lean
        mid_shoulder_45 = np.array([400.0, 200.0])
        angle_45 = calculate_trunk_inclination(mid_hip, mid_shoulder_45)
        self.assertAlmostEqual(angle_45, 45.0, places=3)

    def test_calculate_trunk_inclination_3d(self):
        # In MediaPipe world coordinates: Y points down, up is [0, -1, 0]
        mid_hip = np.array([0.0, 0.0, 0.0])
        mid_sh_upright = np.array([0.0, -0.55, 0.0])
        angle_upright = calculate_trunk_inclination(mid_hip, mid_sh_upright)
        self.assertAlmostEqual(angle_upright, 0.0, places=3)

        # Bent forward along Z axis
        mid_sh_bent = np.array([0.0, 0.0, 0.55])
        angle_bent = calculate_trunk_inclination(mid_hip, mid_sh_bent)
        self.assertAlmostEqual(angle_bent, 90.0, places=3)

    def test_calculate_knee_flexion(self):
        # Straight leg
        hip = np.array([0.0, 0.0])
        knee = np.array([0.0, 0.45])
        ankle = np.array([0.0, 0.90])
        interior = calculate_knee_flexion(hip, knee, ankle, interior=True)
        flexion = calculate_knee_flexion(hip, knee, ankle, interior=False)
        self.assertAlmostEqual(interior, 180.0, places=3)
        self.assertAlmostEqual(flexion, 0.0, places=3)

        # Right angle knee
        ankle_90 = np.array([0.45, 0.45])
        interior_90 = calculate_knee_flexion(hip, knee, ankle_90, interior=True)
        flexion_90 = calculate_knee_flexion(hip, knee, ankle_90, interior=False)
        self.assertAlmostEqual(interior_90, 90.0, places=3)
        self.assertAlmostEqual(flexion_90, 90.0, places=3)

    def test_calculate_neck_flexion(self):
        sh = np.array([0.0, 200.0])
        head_straight = np.array([0.0, 100.0])
        angle = calculate_neck_flexion(sh, head_straight)
        self.assertAlmostEqual(angle, 0.0, places=3)

    def test_calculate_reach_height(self):
        # 3D world coordinates
        hip_3d = np.array([0.0, 0.0, 0.0])
        wrist_3d = np.array([0.15, -0.20, 0.40])
        ankle_3d = np.array([0.0, 0.90, 0.0])
        reach_vert, reach_fwd = calculate_reach_height(hip_3d, wrist_3d, ankle=ankle_3d)
        # Vertical reach from ankle: -(-0.20 - 0.90) = 1.10 m
        self.assertAlmostEqual(reach_vert, 1.10, places=2)
        # Forward reach: sqrt(0.15^2 + 0.40^2) = 0.427 m
        self.assertAlmostEqual(reach_fwd, 0.427, places=2)

    def test_determine_side_profile(self):
        pixels = np.zeros((33, 2), dtype=np.float32)
        vis = np.zeros(33, dtype=np.float32)

        # Make left side high confidence
        vis[[11, 23, 25, 27, 15]] = 0.9
        vis[[12, 24, 26, 28, 16]] = 0.1
        pixels[11] = [100.0, 200.0]
        pixels[12] = [110.0, 200.0]
        pixels[23] = [100.0, 500.0]

        profile = determine_side_profile(pixels, vis)
        self.assertEqual(profile, "left")

    def test_compute_body_dimensions(self):
        world = np.zeros((33, 3), dtype=np.float32)
        # Shoulders
        world[11] = [-0.20, -0.50, 0.0]
        world[12] = [0.20, -0.50, 0.0]
        # Hips
        world[23] = [-0.15, 0.0, 0.0]
        world[24] = [0.15, 0.0, 0.0]
        # Knees
        world[25] = [-0.15, 0.45, 0.0]
        world[26] = [0.15, 0.45, 0.0]
        # Ankles
        world[27] = [-0.15, 0.88, 0.0]
        world[28] = [0.15, 0.88, 0.0]

        dims = compute_body_dimensions(world)
        self.assertAlmostEqual(dims["torso_length_m"], 0.50, places=2)
        self.assertAlmostEqual(dims["thigh_length_m"], 0.45, places=2)
        self.assertAlmostEqual(dims["shank_length_m"], 0.43, places=2)


class TestSpineSpline(unittest.TestCase):
    """Tests for core.spine_spline module."""

    def test_spine_spline_points_and_curvature(self):
        c7 = np.array([100.0, 100.0])
        t_mid = np.array([100.0, 250.0])
        l5s1 = np.array([100.0, 400.0])
        sacrum = np.array([100.0, 450.0])

        res = compute_spine_spline(c7, t_mid, l5s1, sacrum, num_points=50)
        self.assertIsInstance(res, SpineSplineResult)
        self.assertEqual(len(res.points), 50)
        self.assertEqual(len(res.curvatures), 50)
        self.assertEqual(len(res.strain_indices), 50)
        self.assertEqual(len(res.colors_bgr), 50)

        # Straight spine should have near zero curvature
        self.assertLess(res.mean_curvature, 1e-3)
        self.assertLess(res.max_curvature, 1e-2)

    def test_curved_spine_produces_strain(self):
        # Create heavily curved spine (lumbar bent outward)
        c7 = np.array([100.0, 100.0])
        t_mid = np.array([150.0, 250.0])
        l5s1 = np.array([100.0, 400.0])

        res = compute_spine_spline(c7, t_mid, l5s1, num_points=60)
        self.assertGreater(res.max_curvature, 1e-4)
        self.assertGreater(res.lumbar_strain, 0.0)

    def test_color_gradient_mapping(self):
        # 0.0 strain -> Cyan
        (b, g, r), _ = curvature_to_gradient_color(0.0)
        self.assertEqual((b, g, r), (255, 255, 0))

        # 1.0 strain -> Red
        (b, g, r), _ = curvature_to_gradient_color(1.0)
        self.assertEqual(r, 255)
        self.assertEqual(g, 0)

    def test_render_spine_spline(self):
        img = np.zeros((500, 500, 3), dtype=np.uint8)
        res = compute_spine_spline([150, 100], [180, 250], [150, 400], num_points=40)
        rendered = render_spine_spline(img, res, thickness=3)
        self.assertEqual(rendered.shape, img.shape)
        # Verify rendered image has non-zero pixels
        self.assertGreater(np.count_nonzero(rendered), 0)


class TestErgonomicsEngine(unittest.TestCase):
    """Tests for core.ergonomics_engine module."""

    def test_reba_tables_shape(self):
        self.assertEqual(REBA_TABLE_A.shape, (5, 3, 4))
        self.assertEqual(REBA_TABLE_B.shape, (6, 2, 3))
        self.assertEqual(REBA_TABLE_C.shape, (12, 12))

    def test_reba_ideal_posture(self):
        # Ideal standing upright posture
        reba = evaluate_reba(
            trunk_inclination_deg=2.0,
            neck_flexion_deg=10.0,
            knee_flexion_deg=175.0,  # Straight leg interior
            upper_arm_angle_deg=10.0,
            lower_arm_angle_deg=80.0,
            wrist_angle_deg=5.0,
            load_kg=0.0,
        )
        self.assertEqual(reba.trunk_score, 1)
        self.assertEqual(reba.neck_score, 1)
        self.assertEqual(reba.legs_score, 1)
        self.assertEqual(reba.table_a_score, 1)
        self.assertEqual(reba.total_reba_score, 1)
        self.assertEqual(reba.risk_level, RiskLevel.SAFE)
        self.assertEqual(reba.action_level, 0)

    def test_reba_hazardous_stoop_lift(self):
        # Severe stoop lift (>60 deg trunk flexion, straight legs, 15 kg load)
        reba = evaluate_reba(
            trunk_inclination_deg=70.0,
            neck_flexion_deg=35.0,
            knee_flexion_deg=175.0,
            upper_arm_angle_deg=75.0,
            lower_arm_angle_deg=120.0,
            wrist_angle_deg=25.0,
            load_kg=15.0,
            is_shock_load=True,
            is_twisted_trunk=True,
        )
        self.assertGreaterEqual(reba.trunk_score, 4)
        self.assertGreaterEqual(reba.total_reba_score, 10)
        self.assertIn(reba.risk_level, [RiskLevel.HIGH_RISK, RiskLevel.CRITICAL_RISK])
        self.assertGreater(len(reba.violations), 0)

    def test_niosh_nominal_lift(self):
        # Ideal lift within all standard multipliers
        niosh = calculate_niosh_rwl(
            horizontal_cm=25.0,
            vertical_cm=75.0,
            distance_cm=25.0,
            asymmetry_deg=0.0,
            frequency_lifts_per_min=0.2,
            coupling="good",
            actual_load_kg=10.0,
        )
        self.assertAlmostEqual(niosh.recommended_weight_limit_kg, 23.0, places=1)
        self.assertAlmostEqual(niosh.lifting_index, 0.43, places=2)
        self.assertEqual(niosh.risk_level, RiskLevel.SAFE)

    def test_niosh_hazardous_reach(self):
        # Excessive horizontal reach (60 cm) and heavy load (20 kg)
        niosh = calculate_niosh_rwl(
            horizontal_cm=60.0,
            vertical_cm=50.0,
            distance_cm=60.0,
            actual_load_kg=20.0,
        )
        self.assertLess(niosh.recommended_weight_limit_kg, 10.0)
        self.assertGreater(niosh.lifting_index, 2.0)
        self.assertIn(niosh.risk_level, [RiskLevel.HIGH_RISK, RiskLevel.CRITICAL_RISK])

    def test_calculate_l5s1_torque(self):
        # Standing upright with 0 kg
        torque_upright = calculate_l5s1_torque(
            trunk_inclination_deg=0.0,
            load_mass_kg=0.0,
            worker_mass_kg=75.0,
        )
        self.assertEqual(torque_upright.risk_level, RiskLevel.SAFE)
        self.assertAlmostEqual(torque_upright.total_l5s1_torque_nm, 0.0, places=1)

        # Bent 60 degrees with 15 kg load (~212 Nm -> WARNING)
        torque_bent = calculate_l5s1_torque(
            trunk_inclination_deg=60.0,
            load_mass_kg=15.0,
            worker_mass_kg=75.0,
        )
        self.assertGreater(torque_bent.total_l5s1_torque_nm, 200.0)
        self.assertEqual(torque_bent.risk_level, RiskLevel.WARNING)
        self.assertGreater(torque_bent.compression_force_n, 3000.0)

        # Heavy load 25 kg with 70 degree trunk flex (> 250 Nm -> HIGH RISK / CRITICAL)
        torque_heavy = calculate_l5s1_torque(
            trunk_inclination_deg=70.0,
            load_mass_kg=25.0,
            worker_mass_kg=75.0,
        )
        self.assertGreater(torque_heavy.total_l5s1_torque_nm, 250.0)
        self.assertIn(torque_heavy.risk_level, [RiskLevel.HIGH_RISK, RiskLevel.CRITICAL_RISK])

    def test_master_ergonomics_engine(self):
        engine = ErgonomicsEngine()
        # Safe squat assessment
        safe_eval = engine.assess_frame(
            trunk_inclination_deg=15.0,
            knee_flexion_deg=95.0,
            load_kg=5.0,
            horizontal_reach_cm=30.0,
        )
        self.assertEqual(safe_eval.overall_risk_level, RiskLevel.SAFE)
        self.assertLess(safe_eval.total_score, 45.0)

        # Stoop lift assessment
        stoop_eval = engine.assess_frame(
            trunk_inclination_deg=65.0,
            knee_flexion_deg=175.0,  # Straight knees
            load_kg=20.0,
            horizontal_reach_cm=50.0,
        )
        self.assertIn(stoop_eval.overall_risk_level, [RiskLevel.HIGH_RISK, RiskLevel.CRITICAL_RISK])
        self.assertTrue(any("Stoop Lift" in v for v in stoop_eval.violation_reasons))
        self.assertGreater(len(stoop_eval.recommendations), 0)


class TestGhostAvatar(unittest.TestCase):
    """Tests for core.ghost_avatar module."""

    def test_ghost_avatar_generation(self):
        # Create synthetic detected subject
        pixels = np.zeros((33, 2), dtype=np.float32)
        world = np.zeros((33, 3), dtype=np.float32)

        # Feet at (150, 480) and (180, 480)
        pixels[LandmarkIndex.LEFT_ANKLE] = [150.0, 480.0]
        pixels[LandmarkIndex.RIGHT_ANKLE] = [180.0, 480.0]
        pixels[LandmarkIndex.LEFT_KNEE] = [150.0, 360.0]
        pixels[LandmarkIndex.RIGHT_KNEE] = [180.0, 360.0]
        pixels[LandmarkIndex.LEFT_HIP] = [150.0, 240.0]
        pixels[LandmarkIndex.RIGHT_HIP] = [180.0, 240.0]
        pixels[LandmarkIndex.LEFT_SHOULDER] = [140.0, 120.0]
        pixels[LandmarkIndex.RIGHT_SHOULDER] = [190.0, 120.0]
        pixels[LandmarkIndex.NOSE] = [165.0, 70.0]

        res = PoseLandmarksResult(
            detected=True,
            image_shape=(500, 500),
            landmarks_2d_pixels=pixels,
            landmarks_3d_meters=world,
            visibilities=np.ones(33, dtype=np.float32),
        )

        synthesizer = GhostAvatarSynthesizer()
        ghost = synthesizer.generate(res)

        self.assertIsInstance(ghost, GhostAvatarResult)
        self.assertEqual(ghost.landmarks_2d_pixels.shape, (33, 2))
        self.assertEqual(ghost.landmarks_3d_meters.shape, (33, 3))

        # Feet must remain planted at original ankle positions
        np.testing.assert_allclose(
            ghost.landmarks_2d_pixels[LandmarkIndex.LEFT_ANKLE],
            pixels[LandmarkIndex.LEFT_ANKLE],
        )
        np.testing.assert_allclose(
            ghost.landmarks_2d_pixels[LandmarkIndex.RIGHT_ANKLE],
            pixels[LandmarkIndex.RIGHT_ANKLE],
        )

        # Trunk angle of ghost must be close to target (18 degrees)
        self.assertAlmostEqual(ghost.trunk_inclination_deg, 18.0, places=1)

        # Knees must be lower than original hips
        ghost_knee_y = ghost.landmarks_2d_pixels[LandmarkIndex.LEFT_KNEE, 1]
        self.assertGreater(ghost_knee_y, 250.0)

    def test_ghost_avatar_drawing(self):
        canvas = np.zeros((500, 500, 3), dtype=np.uint8)
        pts = np.full((33, 2), 250.0, dtype=np.float32)
        pts[LandmarkIndex.LEFT_SHOULDER] = [200.0, 150.0]
        pts[LandmarkIndex.RIGHT_SHOULDER] = [300.0, 150.0]
        ghost = GhostAvatarResult(
            landmarks_2d_pixels=pts,
            landmarks_3d_meters=np.zeros((33, 3), dtype=np.float32),
            visibilities=np.ones(33, dtype=np.float32),
            trunk_inclination_deg=18.0,
            knee_flexion_deg=95.0,
        )
        drawn = ghost.draw(canvas)
        self.assertEqual(drawn.shape, canvas.shape)
        self.assertGreater(np.count_nonzero(drawn), 0)


class TestSignalFilter(unittest.TestCase):
    """Tests for core.signal_filter module."""

    def test_one_euro_filter_jitter_reduction(self):
        filt = OneEuroFilter(f_min=1.0, beta=0.005)
        # Create noisy static signal: ground truth = 50.0 with Gaussian noise
        np.random.seed(42)
        clean = 50.0
        noise = np.random.normal(0.0, 3.0, 100)
        noisy_signal = clean + noise

        filtered = [filt.filter(val, timestamp=i * 0.033) for i, val in enumerate(noisy_signal)]

        raw_std = np.std(noisy_signal[20:])
        filtered_std = np.std(filtered[20:])

        # Filtering should significantly reduce noise standard deviation
        self.assertLess(filtered_std, raw_std * 0.6)

    def test_one_euro_filter_multidimensional(self):
        filt = OneEuroFilter()
        arr1 = np.ones((33, 2), dtype=np.float64) * 10.0
        arr2 = np.ones((33, 2), dtype=np.float64) * 11.0

        out1 = filt.filter(arr1)
        out2 = filt.filter(arr2)

        self.assertEqual(out1.shape, (33, 2))
        self.assertEqual(out2.shape, (33, 2))
        # out2 should smooth between 10.0 and 11.0
        self.assertTrue(np.all(out2 > 10.0) and np.all(out2 < 11.0))

    def test_savitzky_golay_filter(self):
        sg = SavitzkyGolayFilter(window_length=7, polyorder=2)
        # Test batch filtering
        t = np.linspace(0, 2 * np.pi, 50)
        signal = np.sin(t) + np.random.normal(0, 0.1, 50)
        smoothed = sg.filter_batch(signal)
        self.assertEqual(smoothed.shape, signal.shape)

        # Test streaming update
        sg.reset()
        for val in signal[:15]:
            stream_out = sg.update_streaming(val)
        self.assertIsNotNone(stream_out)

    def test_landmark_temporal_filter(self):
        ltf = LandmarkTemporalFilter()
        pts_2d = np.ones((33, 2), dtype=np.float32) * 100.0
        pts_3d = np.ones((33, 3), dtype=np.float32) * 0.5

        s_2d, s_3d = ltf.process(pts_2d, pts_3d, timestamp=0.033)
        self.assertEqual(s_2d.shape, (33, 2))
        self.assertEqual(s_3d.shape, (33, 3))


if __name__ == "__main__":
    unittest.main()
