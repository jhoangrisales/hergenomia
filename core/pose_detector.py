"""
Biomechanics & Computer Vision - MediaPipe Pose Detector Module
==============================================================
Wraps MediaPipe Pose (model_complexity=2 by default) to extract 2D pixel coordinates,
3D metric world coordinates (in meters), and biomechanical intermediate reference points
(Mid-Shoulder, Mid-Hip / L5-S1 proxy, Cervical Base / C7 proxy, Thoracic Midpoint).
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple, Union

import cv2
import numpy as np
import mediapipe as mp


class LandmarkIndex(enum.IntEnum):
    """MediaPipe Pose 33 standard landmark indices."""
    NOSE = 0
    LEFT_EYE_INNER = 1
    LEFT_EYE = 2
    LEFT_EYE_OUTER = 3
    RIGHT_EYE_INNER = 4
    RIGHT_EYE = 5
    RIGHT_EYE_OUTER = 6
    LEFT_EAR = 7
    RIGHT_EAR = 8
    MOUTH_LEFT = 9
    MOUTH_RIGHT = 10
    LEFT_SHOULDER = 11
    RIGHT_SHOULDER = 12
    LEFT_ELBOW = 13
    RIGHT_ELBOW = 14
    LEFT_WRIST = 15
    RIGHT_WRIST = 16
    LEFT_PINKY = 17
    RIGHT_PINKY = 18
    LEFT_INDEX = 19
    RIGHT_INDEX = 20
    LEFT_THUMB = 21
    RIGHT_THUMB = 22
    LEFT_HIP = 23
    RIGHT_HIP = 24
    LEFT_KNEE = 25
    RIGHT_KNEE = 26
    LEFT_ANKLE = 27
    RIGHT_ANKLE = 28
    LEFT_HEEL = 29
    RIGHT_HEEL = 30
    LEFT_FOOT_INDEX = 31
    RIGHT_FOOT_INDEX = 32


# Standard anatomical skeleton pairs for visualization
POSE_CONNECTIONS: List[Tuple[int, int]] = [
    # Torso & Hips
    (LandmarkIndex.LEFT_SHOULDER, LandmarkIndex.RIGHT_SHOULDER),
    (LandmarkIndex.LEFT_SHOULDER, LandmarkIndex.LEFT_HIP),
    (LandmarkIndex.RIGHT_SHOULDER, LandmarkIndex.RIGHT_HIP),
    (LandmarkIndex.LEFT_HIP, LandmarkIndex.RIGHT_HIP),
    # Left Arm
    (LandmarkIndex.LEFT_SHOULDER, LandmarkIndex.LEFT_ELBOW),
    (LandmarkIndex.LEFT_ELBOW, LandmarkIndex.LEFT_WRIST),
    (LandmarkIndex.LEFT_WRIST, LandmarkIndex.LEFT_PINKY),
    (LandmarkIndex.LEFT_WRIST, LandmarkIndex.LEFT_INDEX),
    (LandmarkIndex.LEFT_INDEX, LandmarkIndex.LEFT_THUMB),
    # Right Arm
    (LandmarkIndex.RIGHT_SHOULDER, LandmarkIndex.RIGHT_ELBOW),
    (LandmarkIndex.RIGHT_ELBOW, LandmarkIndex.RIGHT_WRIST),
    (LandmarkIndex.RIGHT_WRIST, LandmarkIndex.RIGHT_PINKY),
    (LandmarkIndex.RIGHT_WRIST, LandmarkIndex.RIGHT_INDEX),
    (LandmarkIndex.RIGHT_INDEX, LandmarkIndex.RIGHT_THUMB),
    # Left Leg
    (LandmarkIndex.LEFT_HIP, LandmarkIndex.LEFT_KNEE),
    (LandmarkIndex.LEFT_KNEE, LandmarkIndex.LEFT_ANKLE),
    (LandmarkIndex.LEFT_ANKLE, LandmarkIndex.LEFT_HEEL),
    (LandmarkIndex.LEFT_HEEL, LandmarkIndex.LEFT_FOOT_INDEX),
    (LandmarkIndex.LEFT_ANKLE, LandmarkIndex.LEFT_FOOT_INDEX),
    # Right Leg
    (LandmarkIndex.RIGHT_HIP, LandmarkIndex.RIGHT_KNEE),
    (LandmarkIndex.RIGHT_KNEE, LandmarkIndex.RIGHT_ANKLE),
    (LandmarkIndex.RIGHT_ANKLE, LandmarkIndex.RIGHT_HEEL),
    (LandmarkIndex.RIGHT_HEEL, LandmarkIndex.RIGHT_FOOT_INDEX),
    (LandmarkIndex.RIGHT_ANKLE, LandmarkIndex.RIGHT_FOOT_INDEX),
    # Head & Neck
    (LandmarkIndex.NOSE, LandmarkIndex.LEFT_EYE),
    (LandmarkIndex.NOSE, LandmarkIndex.RIGHT_EYE),
    (LandmarkIndex.LEFT_EYE, LandmarkIndex.LEFT_EAR),
    (LandmarkIndex.RIGHT_EYE, LandmarkIndex.RIGHT_EAR),
]


@dataclass
class Landmark2D:
    """2D landmark representation with both normalized and pixel coordinates."""
    x: float  # Normalized [0, 1]
    y: float  # Normalized [0, 1]
    z: float  # Normalized depth proxy
    px: float  # Pixel X coordinate
    py: float  # Pixel Y coordinate
    visibility: float = 1.0

    @property
    def pixel(self) -> np.ndarray:
        return np.array([self.px, self.py], dtype=np.float32)

    @property
    def normalized(self) -> np.ndarray:
        return np.array([self.x, self.y, self.z], dtype=np.float32)


@dataclass
class Landmark3D:
    """3D metric world landmark (in meters, origin at mid-hip)."""
    x: float  # X in meters (right positive)
    y: float  # Y in meters (down positive)
    z: float  # Z in meters (forward positive)
    visibility: float = 1.0

    @property
    def point(self) -> np.ndarray:
        return np.array([self.x, self.y, self.z], dtype=np.float32)


@dataclass
class IntermediatePoints:
    """
    Biomechanical intermediate reference points computed from key landmarks:
    - mid_shoulder: midpoint between Left and Right Shoulder
    - mid_hip: midpoint between Left and Right Hip (anatomical L5/S1 proxy)
    - cervical_base: C7 vertebra proxy (calculated along spine axis towards neck/head)
    - thoracic_midpoint: T6/T8 proxy (halfway between cervical base and mid-hip)
    - mid_knee: midpoint between Left and Right Knee
    - mid_ankle: midpoint between Left and Right Ankle
    """
    mid_shoulder_2d: np.ndarray  # (px, py)
    mid_shoulder_3d: np.ndarray  # (x, y, z) in meters
    mid_hip_2d: np.ndarray  # (px, py)
    mid_hip_3d: np.ndarray  # (x, y, z) in meters
    cervical_base_2d: np.ndarray  # (px, py)
    cervical_base_3d: np.ndarray  # (x, y, z) in meters
    thoracic_midpoint_2d: np.ndarray  # (px, py)
    thoracic_midpoint_3d: np.ndarray  # (x, y, z) in meters
    mid_knee_2d: np.ndarray
    mid_knee_3d: np.ndarray
    mid_ankle_2d: np.ndarray
    mid_ankle_3d: np.ndarray


@dataclass
class PoseLandmarksResult:
    """Encapsulates full pose estimation results for a single frame."""
    detected: bool
    image_shape: Tuple[int, int]  # (height, width)
    landmarks_2d: List[Landmark2D] = field(default_factory=list)
    landmarks_3d: List[Landmark3D] = field(default_factory=list)
    landmarks_2d_pixels: np.ndarray = field(default_factory=lambda: np.zeros((33, 2), dtype=np.float32))
    landmarks_2d_normalized: np.ndarray = field(default_factory=lambda: np.zeros((33, 3), dtype=np.float32))
    landmarks_3d_meters: np.ndarray = field(default_factory=lambda: np.zeros((33, 3), dtype=np.float32))
    visibilities: np.ndarray = field(default_factory=lambda: np.zeros(33, dtype=np.float32))
    intermediate: Optional[IntermediatePoints] = None

    def get_2d(self, idx: Union[int, LandmarkIndex]) -> np.ndarray:
        """Returns 2D pixel coordinates [px, py] for a landmark index."""
        i = int(idx)
        return self.landmarks_2d_pixels[i]

    def get_3d(self, idx: Union[int, LandmarkIndex]) -> np.ndarray:
        """Returns 3D metric coordinates [x, y, z] in meters for a landmark index."""
        i = int(idx)
        return self.landmarks_3d_meters[i]

    def get_visibility(self, idx: Union[int, LandmarkIndex]) -> float:
        """Returns visibility confidence score [0.0, 1.0] for a landmark index."""
        i = int(idx)
        return float(self.visibilities[i])


class PoseDetector:
    """
    Robust MediaPipe Pose wrapper for occupational biomechanics.
    Supports high-accuracy video and static image extraction, produces
    both 2D pixel matrices and 3D world coordinates in meters, and automatically
    derives intermediate biomechanical joints.
    """

    def __init__(
        self,
        static_image_mode: bool = False,
        model_complexity: int = 2,
        smooth_landmarks: bool = True,
        enable_segmentation: bool = False,
        min_detection_confidence: float = 0.5,
        min_tracking_confidence: float = 0.5,
    ) -> None:
        """
        Initializes the MediaPipe Pose estimator.

        Args:
            static_image_mode: If True, treats each frame independently (slower, avoids drift).
            model_complexity: 0=Lite, 1=Full, 2=Heavy (highest landmark fidelity). Default: 2.
            smooth_landmarks: If True, filters pose landmarks across frames.
            enable_segmentation: If True, generates body segmentation mask.
            min_detection_confidence: Minimum detection confidence threshold [0.0, 1.0].
            min_tracking_confidence: Minimum tracking confidence threshold [0.0, 1.0].
        """
        self.static_image_mode = static_image_mode
        self.model_complexity = model_complexity
        self.smooth_landmarks = smooth_landmarks
        self.enable_segmentation = enable_segmentation
        self.min_detection_confidence = min_detection_confidence
        self.min_tracking_confidence = min_tracking_confidence

        self._mp_pose = mp.solutions.pose
        self._pose = self._mp_pose.Pose(
            static_image_mode=self.static_image_mode,
            model_complexity=self.model_complexity,
            smooth_landmarks=self.smooth_landmarks,
            enable_segmentation=self.enable_segmentation,
            min_detection_confidence=self.min_detection_confidence,
            min_tracking_confidence=self.min_tracking_confidence,
        )

    def process_frame(self, image_bgr: np.ndarray) -> PoseLandmarksResult:
        """
        Processes a BGR image frame and extracts 2D, 3D landmarks and intermediate points.

        Args:
            image_bgr: Input image in OpenCV BGR format (H, W, 3).

        Returns:
            PoseLandmarksResult containing structured landmarks and biomechanical points.
        """
        if image_bgr is None or image_bgr.size == 0:
            return PoseLandmarksResult(detected=False, image_shape=(0, 0))

        height, width = image_bgr.shape[:2]
        image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        results = self._pose.process(image_rgb)

        if not results.pose_landmarks:
            return PoseLandmarksResult(detected=False, image_shape=(height, width))

        # 1. Parse 2D landmarks (normalized & pixel coords)
        landmarks_2d: List[Landmark2D] = []
        pixels_arr = np.zeros((33, 2), dtype=np.float32)
        norm_arr = np.zeros((33, 3), dtype=np.float32)
        vis_arr = np.zeros(33, dtype=np.float32)

        for i, lm in enumerate(results.pose_landmarks.landmark):
            px = float(lm.x * width)
            py = float(lm.y * height)
            vis = float(lm.visibility) if hasattr(lm, "visibility") else 1.0

            landmarks_2d.append(Landmark2D(
                x=float(lm.x),
                y=float(lm.y),
                z=float(lm.z),
                px=px,
                py=py,
                visibility=vis,
            ))
            pixels_arr[i] = [px, py]
            norm_arr[i] = [lm.x, lm.y, lm.z]
            vis_arr[i] = vis

        # 2. Parse 3D metric world landmarks (in meters)
        landmarks_3d: List[Landmark3D] = []
        world_arr = np.zeros((33, 3), dtype=np.float32)

        if results.pose_world_landmarks:
            for i, lm in enumerate(results.pose_world_landmarks.landmark):
                vis = float(lm.visibility) if hasattr(lm, "visibility") else 1.0
                landmarks_3d.append(Landmark3D(
                    x=float(lm.x),
                    y=float(lm.y),
                    z=float(lm.z),
                    visibility=vis,
                ))
                world_arr[i] = [lm.x, lm.y, lm.z]
        else:
            # Fallback estimation if world landmarks are unavailable
            for i in range(33):
                landmarks_3d.append(Landmark3D(
                    x=norm_arr[i, 0] - norm_arr[LandmarkIndex.LEFT_HIP, 0],
                    y=norm_arr[i, 1] - norm_arr[LandmarkIndex.LEFT_HIP, 1],
                    z=norm_arr[i, 2],
                    visibility=vis_arr[i],
                ))
                world_arr[i] = [landmarks_3d[i].x, landmarks_3d[i].y, landmarks_3d[i].z]

        # 3. Compute Biomechanical Intermediate Reference Points
        intermediate = self._compute_intermediate_points(pixels_arr, world_arr)

        return PoseLandmarksResult(
            detected=True,
            image_shape=(height, width),
            landmarks_2d=landmarks_2d,
            landmarks_3d=landmarks_3d,
            landmarks_2d_pixels=pixels_arr,
            landmarks_2d_normalized=norm_arr,
            landmarks_3d_meters=world_arr,
            visibilities=vis_arr,
            intermediate=intermediate,
        )

    @staticmethod
    def _compute_intermediate_points(
        pixels: np.ndarray,
        world: np.ndarray,
    ) -> IntermediatePoints:
        """
        Derives intermediate biomechanical reference points in 2D and 3D:
        - Mid-Shoulder = (Left_Shoulder + Right_Shoulder) / 2
        - Mid-Hip = (Left_Hip + Right_Hip) / 2 (L5/S1 joint proxy)
        - Cervical Base: C7 proxy along spine axis towards neck
        - Thoracic Midpoint: T6/T8 proxy between cervical base and mid-hip
        - Mid-Knee = (Left_Knee + Right_Knee) / 2
        - Mid-Ankle = (Left_Ankle + Right_Ankle) / 2
        """
        l_sh = LandmarkIndex.LEFT_SHOULDER
        r_sh = LandmarkIndex.RIGHT_SHOULDER
        l_hip = LandmarkIndex.LEFT_HIP
        r_hip = LandmarkIndex.RIGHT_HIP
        l_knee = LandmarkIndex.LEFT_KNEE
        r_knee = LandmarkIndex.RIGHT_KNEE
        l_ankle = LandmarkIndex.LEFT_ANKLE
        r_ankle = LandmarkIndex.RIGHT_ANKLE
        nose = LandmarkIndex.NOSE

        # 2D Calculations
        mid_sh_2d = 0.5 * (pixels[l_sh] + pixels[r_sh])
        mid_hip_2d = 0.5 * (pixels[l_hip] + pixels[r_hip])
        mid_knee_2d = 0.5 * (pixels[l_knee] + pixels[r_knee])
        mid_ankle_2d = 0.5 * (pixels[l_ankle] + pixels[r_ankle])

        # Head proxy for cervical calculation
        head_2d = pixels[nose]
        neck_vector_2d = head_2d - mid_sh_2d
        # Cervical base C7 sits just at/above the shoulder line toward the neck base (approx 15% along neck axis)
        cervical_base_2d = mid_sh_2d + 0.15 * neck_vector_2d
        # Thoracic midpoint is halfway between cervical base and L5/S1 (mid-hip)
        thoracic_mid_2d = 0.5 * (cervical_base_2d + mid_hip_2d)

        # 3D Metric Calculations
        mid_sh_3d = 0.5 * (world[l_sh] + world[r_sh])
        mid_hip_3d = 0.5 * (world[l_hip] + world[r_hip])
        mid_knee_3d = 0.5 * (world[l_knee] + world[r_knee])
        mid_ankle_3d = 0.5 * (world[l_ankle] + world[r_ankle])

        head_3d = world[nose]
        neck_vector_3d = head_3d - mid_sh_3d
        cervical_base_3d = mid_sh_3d + 0.15 * neck_vector_3d
        thoracic_mid_3d = 0.5 * (cervical_base_3d + mid_hip_3d)

        return IntermediatePoints(
            mid_shoulder_2d=mid_sh_2d,
            mid_shoulder_3d=mid_sh_3d,
            mid_hip_2d=mid_hip_2d,
            mid_hip_3d=mid_hip_3d,
            cervical_base_2d=cervical_base_2d,
            cervical_base_3d=cervical_base_3d,
            thoracic_midpoint_2d=thoracic_mid_2d,
            thoracic_midpoint_3d=thoracic_mid_3d,
            mid_knee_2d=mid_knee_2d,
            mid_knee_3d=mid_knee_3d,
            mid_ankle_2d=mid_ankle_2d,
            mid_ankle_3d=mid_ankle_3d,
        )

    def draw_landmarks(
        self,
        image_bgr: np.ndarray,
        result: PoseLandmarksResult,
        draw_skeleton: bool = True,
        draw_intermediate: bool = True,
        min_visibility: float = 0.4,
    ) -> np.ndarray:
        """
        Renders 2D landmarks, skeleton connections, and intermediate points on an image.

        Args:
            image_bgr: The target image to draw on (will create a copy).
            result: The PoseLandmarksResult to visualize.
            draw_skeleton: Whether to draw standard limb connections.
            draw_intermediate: Whether to draw spine/intermediate reference joints.
            min_visibility: Landmark visibility threshold for rendering.

        Returns:
            Rendered image copy.
        """
        output = image_bgr.copy()
        if not result.detected:
            return output

        # Draw standard skeleton connections
        if draw_skeleton:
            for pt1_idx, pt2_idx in POSE_CONNECTIONS:
                if (result.visibilities[pt1_idx] >= min_visibility and
                        result.visibilities[pt2_idx] >= min_visibility):
                    p1 = tuple(result.landmarks_2d_pixels[pt1_idx].astype(int))
                    p2 = tuple(result.landmarks_2d_pixels[pt2_idx].astype(int))
                    cv2.line(output, p1, p2, (0, 220, 255), 2, cv2.LINE_AA)

        # Draw keypoints
        for i in range(33):
            if result.visibilities[i] >= min_visibility:
                pt = tuple(result.landmarks_2d_pixels[i].astype(int))
                cv2.circle(output, pt, 4, (0, 165, 255), -1, cv2.LINE_AA)
                cv2.circle(output, pt, 5, (255, 255, 255), 1, cv2.LINE_AA)

        # Draw intermediate biomechanical points
        if draw_intermediate and result.intermediate is not None:
            inter = result.intermediate
            inter_points = [
                ("C7 (Cervical)", inter.cervical_base_2d, (0, 255, 255)),
                ("T6/T8 (Thoracic)", inter.thoracic_midpoint_2d, (255, 100, 0)),
                ("L5/S1 (Mid-Hip)", inter.mid_hip_2d, (0, 0, 255)),
                ("Mid-Shoulder", inter.mid_shoulder_2d, (0, 200, 200)),
            ]
            for label, pt_2d, color in inter_points:
                pt = tuple(pt_2d.astype(int))
                cv2.circle(output, pt, 6, color, -1, cv2.LINE_AA)
                cv2.circle(output, pt, 8, (255, 255, 255), 2, cv2.LINE_AA)

        return output

    def close(self) -> None:
        """Releases MediaPipe Pose resources."""
        if self._pose:
            self._pose.close()

    def __enter__(self) -> PoseDetector:
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
