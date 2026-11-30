"""
Biomechanics & Computer Vision - Ghost Avatar Synthesizer Module
================================================================
Synthesizes the "Ideal Ergonomic Posture" (Ghost Avatar) coordinates for a subject:
- Anchors feet firmly at the worker's detected ankle/heel coordinates.
- Reconstructs the safe squat posture with upright spine (15-20° inclination),
  ergonomic knee flexion (90-100°), lowered pelvis/hips, and arms close to torso.
- Preserves the subject's anthropometric limb dimensions.
- Renders a semi-transparent, neon-green ghost reference skeleton over 2D frames.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Union

import cv2
import numpy as np

from core.pose_detector import LandmarkIndex, POSE_CONNECTIONS, PoseLandmarksResult
from core.spine_spline import compute_spine_spline, SpineSplineResult


@dataclass
class GhostAvatarResult:
    """Encapsulates the synthesized ideal ergonomic posture."""
    landmarks_2d_pixels: np.ndarray  # (33, 2) pixel coordinates
    landmarks_3d_meters: np.ndarray  # (33, 3) metric world coordinates
    visibilities: np.ndarray  # (33,) visibility values (all 1.0)
    trunk_inclination_deg: float
    knee_flexion_deg: float  # Interior knee angle
    connections: List[Tuple[int, int]] = field(default_factory=lambda: POSE_CONNECTIONS)
    spine_spline: Optional[SpineSplineResult] = None

    def draw(
        self,
        image_bgr: np.ndarray,
        alpha: float = 0.55,
        color_bgr: Tuple[int, int, int] = (0, 255, 128),
        joint_color_bgr: Tuple[int, int, int] = (255, 255, 255),
        line_thickness: int = 3,
        joint_radius: int = 5,
    ) -> np.ndarray:
        """
        Renders the semi-transparent ghost avatar skeleton onto an image copy.

        Args:
            image_bgr: Target image in OpenCV BGR format.
            alpha: Transparency factor in [0.0, 1.0] (0 = invisible, 1 = opaque).
            color_bgr: Skeleton bone line color in BGR (default: neon emerald green).
            joint_color_bgr: Joint circle color in BGR.
            line_thickness: Bone line thickness in pixels.
            joint_radius: Joint circle radius in pixels.

        Returns:
            Alpha-blended image with ghost avatar.
        """
        overlay = image_bgr.copy()
        pts_2d = self.landmarks_2d_pixels

        # 1. Draw ghost skeleton bones (shoulders and body down)
        for p1_idx, p2_idx in self.connections:
            if p1_idx < 11 or p2_idx < 11:
                continue
            pt1 = tuple(pts_2d[p1_idx].astype(int))
            pt2 = tuple(pts_2d[p2_idx].astype(int))
            cv2.line(overlay, pt1, pt2, color_bgr, line_thickness, cv2.LINE_AA)

        # 2. Draw ghost joints (shoulders and body down, omitting face)
        for i in range(11, 33):
            pt = tuple(pts_2d[i].astype(int))
            cv2.circle(overlay, pt, joint_radius, joint_color_bgr, -1, cv2.LINE_AA)
            cv2.circle(overlay, pt, joint_radius + 1, color_bgr, 1, cv2.LINE_AA)

        # 3. Alpha blend onto original
        return cv2.addWeighted(overlay, alpha, image_bgr, 1.0 - alpha, 0.0)


class GhostAvatarSynthesizer:
    """
    Biomechanical synthesis engine for ideal reference posture generation.
    Computes anthropometrically scaled ergonomic squat configurations
    for arbitrary human body dimensions.
    """

    def __init__(
        self,
        target_trunk_inclination_deg: float = 18.0,
        target_knee_flexion_deg: float = 95.0,
        target_elbow_flexion_deg: float = 85.0,
    ) -> None:
        """
        Args:
            target_trunk_inclination_deg: Target torso tilt (15-20° for balanced squat).
            target_knee_flexion_deg: Interior knee angle (90-100° deep ergonomic squat).
            target_elbow_flexion_deg: Interior elbow angle (80-90° load close to chest).
        """
        self.target_trunk_deg = target_trunk_inclination_deg
        self.target_knee_deg = target_knee_flexion_deg
        self.target_elbow_deg = target_elbow_flexion_deg

    def generate(
        self,
        pose_result: PoseLandmarksResult,
        target_wrist_x_offset_m: float = 0.25,
    ) -> GhostAvatarResult:
        """
        Synthesizes the ideal ergonomic squat posture for the detected subject.

        Args:
            pose_result: Detected subject pose landmarks (2D and 3D).
            target_wrist_x_offset_m: Target forward distance for hands to load.

        Returns:
            GhostAvatarResult containing the reference posture coordinates.
        """
        if not pose_result.detected:
            # Return zeroed result if no pose detected
            return GhostAvatarResult(
                landmarks_2d_pixels=np.zeros((33, 2), dtype=np.float32),
                landmarks_3d_meters=np.zeros((33, 3), dtype=np.float32),
                visibilities=np.zeros(33, dtype=np.float32),
                trunk_inclination_deg=self.target_trunk_deg,
                knee_flexion_deg=self.target_knee_deg,
            )

        pts_2d = pose_result.landmarks_2d_pixels.copy()
        pts_3d = pose_result.landmarks_3d_meters.copy()

        # Determine subject anthropometric segment lengths in 2D pixels and 3D meters
        ghost_2d = self._synthesize_posture_2d(pts_2d)
        ghost_3d = self._synthesize_posture_3d(pts_3d)

        # Compute spine spline for ghost
        mid_sh_2d = 0.5 * (ghost_2d[LandmarkIndex.LEFT_SHOULDER] + ghost_2d[LandmarkIndex.RIGHT_SHOULDER])
        mid_hip_2d = 0.5 * (ghost_2d[LandmarkIndex.LEFT_HIP] + ghost_2d[LandmarkIndex.RIGHT_HIP])
        c7_2d = mid_sh_2d + 0.15 * (ghost_2d[LandmarkIndex.NOSE] - mid_sh_2d)
        t_mid_2d = 0.5 * (c7_2d + mid_hip_2d)

        ghost_spline = compute_spine_spline(c7_2d, t_mid_2d, mid_hip_2d)

        return GhostAvatarResult(
            landmarks_2d_pixels=ghost_2d,
            landmarks_3d_meters=ghost_3d,
            visibilities=np.ones(33, dtype=np.float32),
            trunk_inclination_deg=self.target_trunk_deg,
            knee_flexion_deg=self.target_knee_deg,
            spine_spline=ghost_spline,
        )

    def _synthesize_posture_2d(self, pts_2d: np.ndarray) -> np.ndarray:
        """Synthesizes ideal 2D pixel coordinates for the squat posture."""
        ghost = pts_2d.copy()

        # 1. ANCHOR FEET: keep ankle, heel, and foot index exactly at subject positions
        foot_indices = [
            LandmarkIndex.LEFT_ANKLE, LandmarkIndex.RIGHT_ANKLE,
            LandmarkIndex.LEFT_HEEL, LandmarkIndex.RIGHT_HEEL,
            LandmarkIndex.LEFT_FOOT_INDEX, LandmarkIndex.RIGHT_FOOT_INDEX,
        ]
        for idx in foot_indices:
            ghost[idx] = pts_2d[idx]

        # Determine sagittal facing direction:
        # If shoulders are to the right of hips, facing right; otherwise left
        mid_sh = 0.5 * (pts_2d[LandmarkIndex.LEFT_SHOULDER] + pts_2d[LandmarkIndex.RIGHT_SHOULDER])
        mid_hip = 0.5 * (pts_2d[LandmarkIndex.LEFT_HIP] + pts_2d[LandmarkIndex.RIGHT_HIP])
        mid_ank = 0.5 * (pts_2d[LandmarkIndex.LEFT_ANKLE] + pts_2d[LandmarkIndex.RIGHT_ANKLE])

        facing_sign = 1.0 if mid_sh[0] >= mid_hip[0] else -1.0

        # Segment lengths from original subject
        l_shank = np.linalg.norm(pts_2d[LandmarkIndex.LEFT_KNEE] - pts_2d[LandmarkIndex.LEFT_ANKLE])
        r_shank = np.linalg.norm(pts_2d[LandmarkIndex.RIGHT_KNEE] - pts_2d[LandmarkIndex.RIGHT_ANKLE])
        shank_len = max(float(0.5 * (l_shank + r_shank)), 40.0)

        l_thigh = np.linalg.norm(pts_2d[LandmarkIndex.LEFT_HIP] - pts_2d[LandmarkIndex.LEFT_KNEE])
        r_thigh = np.linalg.norm(pts_2d[LandmarkIndex.RIGHT_HIP] - pts_2d[LandmarkIndex.RIGHT_KNEE])
        thigh_len = max(float(0.5 * (l_thigh + r_thigh)), 45.0)

        torso_len = max(float(np.linalg.norm(mid_sh - mid_hip)), 50.0)

        # 2. ERGONOMIC SQUAT KINEMATICS:
        # Shanks incline slightly forward (e.g. 20 degrees relative to upward vertical)
        # In image coords: Upward is -Y. Forward inclination has dx in facing_sign direction.
        shank_tilt_rad = np.radians(22.0)
        knee_dx = facing_sign * shank_len * np.sin(shank_tilt_rad)
        knee_dy = -shank_len * np.cos(shank_tilt_rad)  # Upward in image coords

        ghost[LandmarkIndex.LEFT_KNEE] = ghost[LandmarkIndex.LEFT_ANKLE] + np.array([knee_dx, knee_dy])
        ghost[LandmarkIndex.RIGHT_KNEE] = ghost[LandmarkIndex.RIGHT_ANKLE] + np.array([knee_dx, knee_dy])

        # Thighs angle backwards (posterior) to put pelvis directly over heels
        # For knee interior angle ~ 95 degrees:
        # Thigh direction from knee is backwards (-facing_sign) and upward/horizontal
        thigh_tilt_rad = np.radians(15.0)  # Thigh tilts slightly downward or near horizontal
        hip_dx = -facing_sign * thigh_len * np.cos(thigh_tilt_rad)
        hip_dy = -thigh_len * np.sin(thigh_tilt_rad)

        ghost[LandmarkIndex.LEFT_HIP] = ghost[LandmarkIndex.LEFT_KNEE] + np.array([hip_dx, hip_dy])
        ghost[LandmarkIndex.RIGHT_HIP] = ghost[LandmarkIndex.RIGHT_KNEE] + np.array([hip_dx, hip_dy])

        # 3. UPRIGHT TORSO:
        # Spine inclined at target_trunk_deg (15 - 20 degrees) relative to vertical
        trunk_tilt_rad = np.radians(self.target_trunk_deg)
        sh_dx = facing_sign * torso_len * np.sin(trunk_tilt_rad)
        sh_dy = -torso_len * np.cos(trunk_tilt_rad)  # Upward in image coords

        # Lateral shoulder separation
        sh_width_2d = pts_2d[LandmarkIndex.RIGHT_SHOULDER] - pts_2d[LandmarkIndex.LEFT_SHOULDER]

        ghost_mid_hip = 0.5 * (ghost[LandmarkIndex.LEFT_HIP] + ghost[LandmarkIndex.RIGHT_HIP])
        ghost_mid_sh = ghost_mid_hip + np.array([sh_dx, sh_dy])

        ghost[LandmarkIndex.LEFT_SHOULDER] = ghost_mid_sh - 0.5 * sh_width_2d
        ghost[LandmarkIndex.RIGHT_SHOULDER] = ghost_mid_sh + 0.5 * sh_width_2d

        # 4. HEAD / NECK (Neutral cervical alignment):
        neck_len = max(float(np.linalg.norm(pts_2d[LandmarkIndex.NOSE] - mid_sh)), 25.0)
        head_dx = facing_sign * neck_len * np.sin(trunk_tilt_rad)
        head_dy = -neck_len * np.cos(trunk_tilt_rad)

        ghost_nose = ghost_mid_sh + np.array([head_dx, head_dy])
        ghost[LandmarkIndex.NOSE] = ghost_nose
        ghost[LandmarkIndex.LEFT_EYE] = ghost_nose + np.array([-5.0, -8.0])
        ghost[LandmarkIndex.RIGHT_EYE] = ghost_nose + np.array([5.0, -8.0])
        ghost[LandmarkIndex.LEFT_EAR] = ghost_nose + np.array([-15.0, -4.0])
        ghost[LandmarkIndex.RIGHT_EAR] = ghost_nose + np.array([15.0, -4.0])

        # 5. ARMS: Close to chest, elbows bent ~85 degrees
        l_arm = max(float(np.linalg.norm(pts_2d[LandmarkIndex.LEFT_ELBOW] - pts_2d[LandmarkIndex.LEFT_SHOULDER])), 35.0)
        l_fore = max(float(np.linalg.norm(pts_2d[LandmarkIndex.LEFT_WRIST] - pts_2d[LandmarkIndex.LEFT_ELBOW])), 30.0)

        # Upper arms hang slightly forward along torso
        arm_tilt_rad = np.radians(self.target_trunk_deg + 15.0)
        el_dx = facing_sign * l_arm * np.sin(arm_tilt_rad)
        el_dy = l_arm * np.cos(arm_tilt_rad)  # Downward in image coords

        # Forearms reach forward towards load
        fore_tilt_rad = np.radians(65.0)
        wr_dx = facing_sign * l_fore * np.sin(fore_tilt_rad)
        wr_dy = l_fore * np.cos(fore_tilt_rad)

        for sh_idx, el_idx, wr_idx in [
            (LandmarkIndex.LEFT_SHOULDER, LandmarkIndex.LEFT_ELBOW, LandmarkIndex.LEFT_WRIST),
            (LandmarkIndex.RIGHT_SHOULDER, LandmarkIndex.RIGHT_ELBOW, LandmarkIndex.RIGHT_WRIST),
        ]:
            ghost[el_idx] = ghost[sh_idx] + np.array([el_dx, el_dy])
            ghost[wr_idx] = ghost[el_idx] + np.array([wr_dx, wr_dy])
            # Fingers
            ghost[wr_idx + 2] = ghost[wr_idx] + np.array([facing_sign * 8.0, 5.0])
            ghost[wr_idx + 4] = ghost[wr_idx] + np.array([facing_sign * 10.0, 7.0])
            ghost[wr_idx + 6] = ghost[wr_idx] + np.array([facing_sign * 5.0, 4.0])

        return ghost

    def _synthesize_posture_3d(self, pts_3d: np.ndarray) -> np.ndarray:
        """Synthesizes ideal 3D metric coordinates (meters) for the squat posture."""
        ghost = pts_3d.copy()

        # Anchor feet
        for idx in [27, 28, 29, 30, 31, 32]:
            ghost[idx] = pts_3d[idx]

        # Anthropometry in meters
        mid_sh = 0.5 * (pts_3d[11] + pts_3d[12])
        mid_hip = 0.5 * (pts_3d[23] + pts_3d[24])

        shank_len = float(0.5 * (np.linalg.norm(pts_3d[25] - pts_3d[27]) + np.linalg.norm(pts_3d[26] - pts_3d[28])))
        thigh_len = float(0.5 * (np.linalg.norm(pts_3d[23] - pts_3d[25]) + np.linalg.norm(pts_3d[24] - pts_3d[26])))
        torso_len = float(np.linalg.norm(mid_sh - mid_hip))

        shank_len = max(shank_len, 0.40)
        thigh_len = max(thigh_len, 0.42)
        torso_len = max(torso_len, 0.48)

        # In MediaPipe 3D: Y is downward (+Y = down, -Y = up), Z is forward (+Z = forward)
        shank_tilt_rad = np.radians(22.0)
        knee_dz = shank_len * np.sin(shank_tilt_rad)  # Forward in Z
        knee_dy = -shank_len * np.cos(shank_tilt_rad)  # Upward in -Y

        ghost[25] = ghost[27] + np.array([0.0, knee_dy, knee_dz])
        ghost[26] = ghost[28] + np.array([0.0, knee_dy, knee_dz])

        thigh_tilt_rad = np.radians(15.0)
        hip_dz = -thigh_len * np.cos(thigh_tilt_rad)  # Backward in -Z
        hip_dy = -thigh_len * np.sin(thigh_tilt_rad)

        ghost[23] = ghost[25] + np.array([0.0, hip_dy, hip_dz])
        ghost[24] = ghost[26] + np.array([0.0, hip_dy, hip_dz])

        trunk_tilt_rad = np.radians(self.target_trunk_deg)
        sh_dz = torso_len * np.sin(trunk_tilt_rad)
        sh_dy = -torso_len * np.cos(trunk_tilt_rad)

        ghost[11] = ghost[23] + np.array([0.0, sh_dy, sh_dz])
        ghost[12] = ghost[24] + np.array([0.0, sh_dy, sh_dz])

        # Head
        neck_len = 0.22
        ghost[0] = 0.5 * (ghost[11] + ghost[12]) + np.array([0.0, -neck_len * np.cos(trunk_tilt_rad), neck_len * np.sin(trunk_tilt_rad)])

        # Arms close to chest
        arm_len = 0.30
        fore_len = 0.26
        for sh_i, el_i, wr_i in [(11, 13, 15), (12, 14, 16)]:
            ghost[el_i] = ghost[sh_i] + np.array([0.0, arm_len * 0.90, arm_len * 0.40])
            ghost[wr_i] = ghost[el_i] + np.array([0.0, 0.05, fore_len * 0.85])

        return ghost
