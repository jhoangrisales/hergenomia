"""
Unit & Integration Tests for OSHA Ergonomics AR HUD & Visualizer Engine
Verifies all visualizer modules, drawing primitives, and generates tests/output_hud_test.png.
"""

import os
import unittest
import numpy as np
import cv2

from visualizer import (
    COLOR_SAFE,
    COLOR_WARNING,
    COLOR_HIGH_RISK,
    COLOR_CRITICAL,
    COLOR_CYAN,
    COLOR_MAGENTA,
    COLOR_GHOST,
    COLOR_WHITE,
    get_risk_color,
    interpolate_color,
    get_spine_gradient_color,
    draw_rounded_rect,
    draw_translucent_rounded_rect,
    draw_pill_label,
    draw_concentric_joint,
    draw_angle_arc,
    draw_back_wedge,
    compute_angle_2d,
    draw_skeleton,
    draw_spine_curve,
    draw_articulated_hand,
    synthesize_hand_21,
    HAND_BONES,
    draw_viewfinder_brackets,
    draw_metric_card,
    draw_ghost_avatar,
    generate_ideal_posture,
    draw_risk_badge,
)


class TestVisualizerEngine(unittest.TestCase):
    def setUp(self):
        self.canvas_h = 720
        self.canvas_w = 1280
        # Dark tech slate background
        self.blank_frame = np.full((self.canvas_h, self.canvas_w, 3), 28, dtype=np.uint8)

        # Mock realistic lifting worker landmarks (bending forward to lift a load)
        # Coordinates aligned for 1280x720 canvas
        self.mock_worker = {
            "nose": (520, 240),
            "left_eye": (528, 235),
            "right_eye": (528, 235),
            "left_ear": (542, 238),
            "right_ear": (542, 238),
            "left_shoulder": (565, 275),
            "right_shoulder": (575, 275),
            "left_elbow": (525, 360),
            "right_elbow": (535, 360),
            "left_wrist": (465, 430),
            "right_wrist": (475, 430),
            "left_hip": (675, 375),
            "right_hip": (685, 375),
            "left_knee": (625, 495),
            "right_knee": (640, 495),
            "left_ankle": (690, 620),
            "right_ankle": (710, 620),
        }

    def test_drawing_utils(self):
        frame = self.blank_frame.copy()
        # Test rounded rectangle
        draw_rounded_rect(frame, (50, 50), (200, 150), (255, 0, 0), thickness=-1, radius=10)
        draw_rounded_rect(frame, (50, 50), (200, 150), (0, 255, 0), thickness=2, radius=10)

        # Test translucent rect
        draw_translucent_rounded_rect(frame, (250, 50), (450, 180), bg_color=(20, 25, 35), alpha=0.6)

        # Test pill label
        draw_pill_label(frame, "TEST PILL", (350, 115), text_color=COLOR_WHITE, border_color=COLOR_CYAN)

        # Test concentric joint
        draw_concentric_joint(frame, (500, 100), outer_radius=8, inner_radius=3, outer_color=COLOR_MAGENTA)

        # Assert risk color mappings
        self.assertEqual(get_risk_color("SAFE"), COLOR_SAFE)
        self.assertEqual(get_risk_color("WARNING"), COLOR_WARNING)
        self.assertEqual(get_risk_color("HIGH RISK"), COLOR_HIGH_RISK)
        self.assertEqual(get_risk_color("CRITICAL RISK"), COLOR_CRITICAL)
        self.assertEqual(get_risk_color(2.0), COLOR_SAFE)
        self.assertEqual(get_risk_color(9.0), COLOR_HIGH_RISK)

    def test_angle_arcs(self):
        frame = self.blank_frame.copy()
        v = (300, 300)
        p1 = (300, 200)  # Up
        p2 = (400, 300)  # Right

        angle = compute_angle_2d(v, p1, p2)
        self.assertAlmostEqual(angle, 90.0, places=1)

        # Render arc with filled wedge and label
        res = draw_angle_arc(frame, v, p1, p2, angle_deg=angle, label="Knee", color=COLOR_CYAN, radius=50)
        self.assertIsNotNone(res)

        # Render back wedge
        res_wedge = draw_back_wedge(
            frame,
            hip=(500, 400),
            shoulder=(400, 250),
            angle_deg=125.0,
            color=(0, 255, 200),
            alpha=0.35,
        )
        self.assertIsNotNone(res_wedge)

    def test_skeleton_and_spine(self):
        frame = self.blank_frame.copy()

        # Skeleton with dict input
        res_skel = draw_skeleton(frame, self.mock_worker, risk_color=COLOR_HIGH_RISK)
        self.assertIsNotNone(res_skel)

        # Skeleton with numpy array input
        arr_kpts = np.zeros((17, 3), dtype=np.float32)
        for i, name in enumerate([
            "nose", "left_eye", "right_eye", "left_ear", "right_ear",
            "left_shoulder", "right_shoulder", "left_elbow", "right_elbow",
            "left_wrist", "right_wrist", "left_hip", "right_hip",
            "left_knee", "right_knee", "left_ankle", "right_ankle"
        ]):
            pt = self.mock_worker[name]
            arr_kpts[i] = [pt[0], pt[1], 0.95]

        res_skel2 = draw_skeleton(frame, arr_kpts, risk_color=COLOR_WARNING)
        self.assertIsNotNone(res_skel2)

        # Spine curvature test
        res_spine = draw_spine_curve(
            frame,
            {"hip": self.mock_worker["left_hip"], "shoulder": self.mock_worker["left_shoulder"], "stress": 0.82},
            accent_label="Thoracic Curve",
        )
        self.assertIsNotNone(res_spine)

    def test_articulated_hands(self):
        # Test synthesis for left and right hands
        kpts_l = synthesize_hand_21(self.mock_worker["left_wrist"], self.mock_worker["left_elbow"], is_left=True)
        self.assertEqual(kpts_l.shape, (21, 2))
        self.assertTrue(np.all(np.isfinite(kpts_l)))

        kpts_r = synthesize_hand_21(self.mock_worker["right_wrist"], self.mock_worker["right_elbow"], is_left=False)
        self.assertEqual(kpts_r.shape, (21, 2))
        self.assertTrue(np.all(np.isfinite(kpts_r)))

        # Test hand bone connections count
        self.assertGreaterEqual(len(HAND_BONES), 23)

        # Test direct rendering of articulated hand
        frame = self.blank_frame.copy()
        draw_articulated_hand(frame, kpts_l, hand_color=(255, 0, 210))
        draw_articulated_hand(frame, kpts_r, hand_color=(0, 185, 255))

        # Test skeleton with detected hands dictionary passed
        mock_detected = {"left": kpts_l, "right": kpts_r}
        res = draw_skeleton(frame, self.mock_worker, draw_hands=True, detected_hands=mock_detected)
        self.assertIsNotNone(res)

    def test_hud_renderer(self):
        frame = self.blank_frame.copy()

        # Viewfinder brackets
        draw_viewfinder_brackets(frame, bbox=(100, 80, 1180, 660), color=COLOR_WHITE, length=40, title="SUBJECT POSE TRACKING")

        # Metric Card
        metrics = {
            "Trunk Angle": "58.4°",
            "Knee Angle": "88.0°",
            "L5/S1 Torque": "234.8 Nm",
            "REBA Score": "8 (High)",
            "Status": "HIGH RISK",
        }
        draw_metric_card(frame, x=870, y=100, title="Biomechanics Telemetry", value_dict=metrics, status_color=COLOR_HIGH_RISK)

        # Risk badge
        draw_risk_badge(frame, x=120, y=100, risk_level="HIGH RISK", violation_msg="Trunk Flexion > 60°")

        # Ghost avatar synthesis and render
        ghost_kpts = generate_ideal_posture(self.mock_worker, offset_x=140.0)
        self.assertEqual(ghost_kpts.shape, (17, 2))
        res_ghost = draw_ghost_avatar(frame, ghost_kpts, color=COLOR_GHOST, alpha=0.45)
        self.assertIsNotNone(res_ghost)

    def test_end_to_end_composite_render(self):
        """
        Creates the complete AR HUD overlay, loading a reference image if available
        or generating an aesthetic dark cyber canvas, and saves to tests/output_hud_test.png.
        """
        os.makedirs("tests", exist_ok=True)
        ref_path = "Gemini_Generated_Image_dbwenzdbwenzdbwe.jpg"

        if os.path.exists(ref_path):
            img = cv2.imread(ref_path)
            # Resize for optimal display if very large, or keep native aspect
            canvas = cv2.resize(img, (1920, 1080))
        else:
            # Create high-res slate canvas with subtle tech grid lines
            canvas = np.full((1080, 1920, 3), 22, dtype=np.uint8)
            for y_line in range(0, 1080, 60):
                cv2.line(canvas, (0, y_line), (1920, y_line), (32, 38, 48), 1)
            for x_line in range(0, 1920, 60):
                cv2.line(canvas, (x_line, 0), (x_line, 1080), (32, 38, 48), 1)

        # Scale mock worker to 1920x1080 canvas
        scale_x = 1920 / 1280
        scale_y = 1080 / 720
        worker = {k: (int(v[0] * scale_x), int(v[1] * scale_y)) for k, v in self.mock_worker.items()}

        hip = worker["left_hip"]
        shoulder = worker["left_shoulder"]
        knee = worker["left_knee"]
        ankle = worker["left_ankle"]
        elbow = worker["left_elbow"]
        wrist = worker["left_wrist"]

        # 1. Viewfinder cyber brackets
        draw_viewfinder_brackets(
            canvas,
            bbox=(40, 40, 1880, 1040),
            color=COLOR_WHITE,
            thickness=2,
            length=55,
            show_telemetry=True,
            title="SUBJECT POSE TRACKING | OSHA BIOMECHANICAL AUDIT",
        )

        # 2. Ghost Avatar (Translucent Ideal Ergonomic Posture in Neon Green behind worker)
        ghost_kpts = generate_ideal_posture(worker, offset_x=180.0)
        draw_ghost_avatar(canvas, ghost_kpts, color=COLOR_GHOST, alpha=0.48, glow=True, draw_label=True)

        # 3. Translucent Back Angle Wedge (recreating Image 2 signature 125° back wedge)
        draw_back_wedge(
            canvas,
            hip=hip,
            shoulder=shoulder,
            angle_deg=125.0,
            color=(0, 255, 200),
            alpha=0.35,
            label="Back Angle",
        )

        # 4. Knee Angle Arc
        draw_angle_arc(
            canvas,
            vertex=knee,
            pt1=hip,
            pt2=ankle,
            angle_deg=88.0,
            label="Knee Flexion",
            color=COLOR_CYAN,
            radius=65,
            filled_wedge=True,
            wedge_alpha=0.25,
            show_label=True,
        )

        # 5. Elbow Flexion Arc
        draw_angle_arc(
            canvas,
            vertex=elbow,
            pt1=shoulder,
            pt2=wrist,
            angle_deg=112.0,
            label="Elbow Flex",
            color=(0, 200, 255),
            radius=45,
            filled_wedge=False,
            show_label=True,
        )

        # 6. Spine Curvature Gradient (dense vertebrae dots with stress gradient)
        draw_spine_curve(
            canvas,
            {"hip": hip, "shoulder": shoulder, "stress": 0.88},
            accent_label="Thoracic Curve: High Flexion",
            show_accent_curve=True,
        )

        # 7. Worker Skeleton with glowing bones & concentric neon joints
        draw_skeleton(
            canvas,
            landmarks_2d=worker,
            risk_color=COLOR_HIGH_RISK,
            draw_hands=True,
            node_scale=1.1,
        )

        # 8. Top-Right HUD Metric Card
        metrics = {
            "Worker ID": "WRK-042 (Logistics)",
            "Postural REBA Score": "8 (High Risk)",
            "Trunk Inclination": "58.4° (Limit: 20°)",
            "Knee Flexion": "88.0° (Limit: 90°)",
            "L5/S1 Spinal Torque": "234.8 Nm (Warn: 200)",
            "Spinal Compressive Load": "3,480 N (NIOSH Max)",
            "Risk Assessment": "HIGH RISK",
        }
        draw_metric_card(
            canvas,
            x=1480,
            y=70,
            title="Real-Time Biomechanics",
            value_dict=metrics,
            status_color=COLOR_HIGH_RISK,
            bg_alpha=0.72,
            width=380,
        )

        # 9. Dynamic OSHA Risk Badge
        draw_risk_badge(
            canvas,
            x=60,
            y=70,
            risk_level="HIGH RISK",
            violation_msg="Excessive Trunk Flexion > 60° (L5/S1 Overload)",
            width=460,
        )

        # 10. Secondary Safe Metric Card (Bottom-Left)
        safe_metrics = {
            "Benchmark": "Ghost Avatar v2.4",
            "Optimal Trunk Angle": "18.0° (Upright)",
            "Target Knee Flexion": "95.0° (Squat Lift)",
            "Projected Torque": "82.4 Nm",
            "Projected Status": "SAFE / OSHA COMPLIANT",
        }
        draw_metric_card(
            canvas,
            x=60,
            y=810,
            title="Ideal Posture Target",
            value_dict=safe_metrics,
            status_color=COLOR_SAFE,
            bg_alpha=0.68,
            width=360,
        )

        output_path = os.path.join("tests", "output_hud_test.png")
        success = cv2.imwrite(output_path, canvas)
        self.assertTrue(success, f"Failed to save image to {output_path}")
        self.assertTrue(os.path.exists(output_path), "Output image file does not exist")
        file_size = os.path.getsize(output_path)
        self.assertGreater(file_size, 10000, "Generated image is suspiciously small")
        print(f"[SUCCESS] Successfully generated AR HUD test output: {output_path} ({file_size / 1024:.1f} KB)")


if __name__ == "__main__":
    unittest.main()
