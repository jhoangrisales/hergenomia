"""
Biomechanics & Computer Vision - Kinematics Module
==================================================
Provides mathematically rigorous 2D and 3D angular kinematics:
- 3-point interior joint angles (dot and cross products with numerical clamping).
- Trunk inclination relative to vertical gravity axis.
- Knee flexion & extension (interior & anatomical flexion conventions).
- Cervical / Neck flexion (relative to vertical or relative to trunk axis).
- Elbow, shoulder, and wrist joint kinematics.
- Reach height and horizontal moment arm distances in metric coordinates.
- Dominant side profile determination based on landmark visibility.
"""

from __future__ import annotations

from typing import Dict, Optional, Tuple, Union

import numpy as np


def calculate_angle_3pt(
    a: Union[np.ndarray, list, tuple],
    b: Union[np.ndarray, list, tuple],
    c: Union[np.ndarray, list, tuple],
    clamp: bool = True,
) -> float:
    """
    Calculates the interior angle at vertex B formed by segments BA and BC in degrees.
    Supports both 2D and 3D Cartesian coordinates.

    Args:
        a: Coordinates of point A [x, y] or [x, y, z].
        b: Coordinates of vertex point B [x, y] or [x, y, z].
        c: Coordinates of point C [x, y] or [x, y, z].
        clamp: If True, clamps cosine to [-1.0, 1.0] to prevent floating-point arccos errors.

    Returns:
        Interior angle at vertex B in degrees, range [0.0, 180.0].
    """
    arr_a = np.asarray(a, dtype=np.float64)
    arr_b = np.asarray(b, dtype=np.float64)
    arr_c = np.asarray(c, dtype=np.float64)

    ba = arr_a - arr_b
    bc = arr_c - arr_b

    norm_ba = np.linalg.norm(ba)
    norm_bc = np.linalg.norm(bc)

    if norm_ba < 1e-7 or norm_bc < 1e-7:
        return 0.0

    cosine_angle = np.dot(ba, bc) / (norm_ba * norm_bc)

    if clamp:
        cosine_angle = np.clip(cosine_angle, -1.0, 1.0)

    angle_rad = np.arccos(cosine_angle)
    return float(np.degrees(angle_rad))


def calculate_trunk_inclination(
    mid_hip: Union[np.ndarray, list, tuple],
    mid_shoulder: Union[np.ndarray, list, tuple],
    vertical_axis: Optional[Union[np.ndarray, list, tuple]] = None,
) -> float:
    """
    Calculates torso inclination relative to the upward vertical axis (gravity).
    In standard camera/image coordinates (2D), the upward vector is [0, -1].
    In MediaPipe 3D metric world coordinates, Y points downwards, so upward vertical is [0, -1, 0].

    When the worker stands perfectly straight: 0 degrees.
    When bent horizontally forward: 90 degrees.
    When bent past horizontal: > 90 degrees.

    Args:
        mid_hip: Midpoint between hips [x, y] or [x, y, z].
        mid_shoulder: Midpoint between shoulders [x, y] or [x, y, z].
        vertical_axis: Optional explicit upright vertical vector. If None, auto-detected.

    Returns:
        Trunk inclination angle in degrees relative to vertical upright axis [0.0, 180.0].
    """
    hip = np.asarray(mid_hip, dtype=np.float64)
    shoulder = np.asarray(mid_shoulder, dtype=np.float64)

    torso_vec = shoulder - hip
    norm_torso = np.linalg.norm(torso_vec)

    if norm_torso < 1e-7:
        return 0.0

    dim = len(hip)
    if vertical_axis is not None:
        v_axis = np.asarray(vertical_axis, dtype=np.float64)
    else:
        # Default upward vertical axis (image/mediapipe coordinates: Y points down)
        if dim == 2:
            v_axis = np.array([0.0, -1.0], dtype=np.float64)
        else:
            v_axis = np.array([0.0, -1.0, 0.0], dtype=np.float64)

    norm_v = np.linalg.norm(v_axis)
    if norm_v < 1e-7:
        return 0.0

    cosine_angle = np.dot(torso_vec, v_axis) / (norm_torso * norm_v)
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)

    return float(np.degrees(np.arccos(cosine_angle)))


def calculate_knee_flexion(
    hip: Union[np.ndarray, list, tuple],
    knee: Union[np.ndarray, list, tuple],
    ankle: Union[np.ndarray, list, tuple],
    interior: bool = True,
) -> float:
    """
    Calculates knee flexion angle.

    Args:
        hip: Hip joint coordinates.
        knee: Knee joint coordinates (vertex).
        ankle: Ankle joint coordinates.
        interior: If True, returns interior joint angle (180 deg = straight leg, 90 deg = bent).
                  If False, returns anatomical flexion angle (0 deg = straight leg, 90 deg = bent).

    Returns:
        Knee angle in degrees.
    """
    interior_angle = calculate_angle_3pt(hip, knee, ankle)
    if interior:
        return interior_angle
    return float(np.clip(180.0 - interior_angle, 0.0, 180.0))


def calculate_neck_flexion(
    mid_shoulder: Union[np.ndarray, list, tuple],
    ear_or_nose: Union[np.ndarray, list, tuple],
    trunk_vector: Optional[Union[np.ndarray, list, tuple]] = None,
) -> float:
    """
    Calculates cervical tilt / neck flexion.

    Args:
        mid_shoulder: Midpoint of shoulders or C7 cervical base.
        ear_or_nose: Head landmark (nose, mid-ear, or ear on dominant side).
        trunk_vector: Optional torso direction vector (mid_shoulder - mid_hip).
                      If provided, calculates neck angle relative to trunk axis.
                      If None, calculates neck angle relative to vertical axis.

    Returns:
        Neck flexion angle in degrees.
    """
    shoulder = np.asarray(mid_shoulder, dtype=np.float64)
    head = np.asarray(ear_or_nose, dtype=np.float64)
    neck_vec = head - shoulder

    norm_neck = np.linalg.norm(neck_vec)
    if norm_neck < 1e-7:
        return 0.0

    if trunk_vector is not None:
        ref_vec = np.asarray(trunk_vector, dtype=np.float64)
    else:
        # Default upward vertical
        if len(shoulder) == 2:
            ref_vec = np.array([0.0, -1.0], dtype=np.float64)
        else:
            ref_vec = np.array([0.0, -1.0, 0.0], dtype=np.float64)

    norm_ref = np.linalg.norm(ref_vec)
    if norm_ref < 1e-7:
        return 0.0

    cosine_angle = np.dot(neck_vec, ref_vec) / (norm_neck * norm_ref)
    cosine_angle = np.clip(cosine_angle, -1.0, 1.0)

    return float(np.degrees(np.arccos(cosine_angle)))


def calculate_elbow_flexion(
    shoulder: Union[np.ndarray, list, tuple],
    elbow: Union[np.ndarray, list, tuple],
    wrist: Union[np.ndarray, list, tuple],
    interior: bool = True,
) -> float:
    """
    Calculates elbow interior angle or flexion angle.

    Args:
        shoulder: Shoulder joint coordinates.
        elbow: Elbow joint coordinates (vertex).
        wrist: Wrist joint coordinates.
        interior: If True, interior angle (180 deg = extended, 90 deg = right angle).
                  If False, anatomical flexion (0 deg = straight arm, 90 deg = bent).

    Returns:
        Angle in degrees.
    """
    interior_angle = calculate_angle_3pt(shoulder, elbow, wrist)
    if interior:
        return interior_angle
    return float(np.clip(180.0 - interior_angle, 0.0, 180.0))


def calculate_shoulder_flexion(
    hip: Union[np.ndarray, list, tuple],
    shoulder: Union[np.ndarray, list, tuple],
    elbow: Union[np.ndarray, list, tuple],
) -> float:
    """
    Calculates shoulder flexion/elevation angle (angle between trunk axis and upper arm).

    Args:
        hip: Hip joint coordinates.
        shoulder: Shoulder joint coordinates (vertex).
        elbow: Elbow joint coordinates.

    Returns:
        Shoulder angle in degrees (0 deg = arm along torso, 90 deg = arm raised horizontally).
    """
    return calculate_angle_3pt(hip, shoulder, elbow)


def calculate_hip_flexion(
    shoulder: Union[np.ndarray, list, tuple],
    hip: Union[np.ndarray, list, tuple],
    knee: Union[np.ndarray, list, tuple],
    interior: bool = True,
) -> float:
    """
    Calculates hip joint flexion angle between trunk (shoulder-hip) and thigh (hip-knee).

    Args:
        shoulder: Shoulder joint coordinates.
        hip: Hip joint coordinates (vertex).
        knee: Knee joint coordinates.
        interior: If True, returns interior angle (180 deg = straight standing, 90 deg = seated/bent).
                  If False, returns anatomical flexion angle (0 deg = standing, 90 deg = flexed).

    Returns:
        Hip angle in degrees.
    """
    interior_angle = calculate_angle_3pt(shoulder, hip, knee)
    if interior:
        return interior_angle
    return float(np.clip(180.0 - interior_angle, 0.0, 180.0))


def classify_worker_pose(
    trunk_angle: float,
    avg_knee_angle: float,
    avg_hip_angle: float,
    max_shoulder_elevation: float,
    avg_elbow_angle: float,
) -> Dict[str, str]:
    """
    Biomechanical multi-pose classifier based on OSHA and ISO 11228-1 ergonomics criteria.
    Accurately identifies full-body operational poses:
    - Squat Lift (Safe knee flexion + upright spine)
    - Stoop Lift (Dangerous spinal flexion with locked knees)
    - Overhead Reach (Shoulder elevation exceeding safe thresholds)
    - Deep Squat (Knee hyperflexion patellar risk)
    - Standing Upright (Neutral biomechanical alignment)
    - Awkward Arm Reach (Excessive horizontal lever arm)
    - Seated Workstation Pose
    """
    # 1. Overhead Reach Check
    if max_shoulder_elevation > 80.0:
        return {
            "pose_name": "Alcance Aereo (Overhead Reach)",
            "pose_key": "overhead_reach",
            "safety_verdict": "RIESGO DE PINZAMIENTO SUBACROMIAL",
            "risk_tag": "high-risk",
            "recommendation": "Use plataforma o reduzca altura del estante. Mantenga codos bajo el nivel de hombros.",
            "target_guidance": "Eleve la superficie de trabajo o baje el objeto para evitar elevacion > 60°.",
        }

    # 2. Deep Squat / Hyperflexion
    if avg_knee_angle < 75.0:
        return {
            "pose_name": "Sentadilla Hiperflexionada (Deep Squat)",
            "pose_key": "deep_squat",
            "safety_verdict": "SOBRECARGA PATELAR Y MENISCAL",
            "risk_tag": "warning",
            "recommendation": "Limite la flexion de rodilla a 90°-100°. No baje mas alla del plano horizontal femoral.",
            "target_guidance": "Mantenga los talones apoyados y las rodillas alineadas con las puntas de los pies.",
        }

    # 3. Stoop Lift (Dangerous pure lumbar flexion)
    if trunk_angle >= 35.0 and avg_knee_angle >= 140.0:
        return {
            "pose_name": "Levantamiento Tipo Stoop (Flexion Lumbar Peligrosa)",
            "pose_key": "stoop_lift",
            "safety_verdict": "RIESGO CRITICO L5/S1 (HERNIA DISCAL)",
            "risk_tag": "critical",
            "recommendation": "PELIGRO: Flexione las piernas. Acerque la carga al cuerpo y mantenga la columna recta.",
            "target_guidance": "Doble rodillas a ~90°, pecho erguido, use la fuerza de cuadriceps y gluteos.",
        }

    # 4. Squat Lift (Optimal ergonomic lift)
    if trunk_angle < 35.0 and 80.0 <= avg_knee_angle <= 135.0:
        return {
            "pose_name": "Levantamiento Tipo Sentadilla (Squat Lift Optimo)",
            "pose_key": "squat_lift",
            "safety_verdict": "POSTURA ERGONOMICA SEGURA (OSHA)",
            "risk_tag": "safe",
            "recommendation": "Excelente distribucion de carga. Mantenga la carga pegada al tronco durante el ascenso.",
            "target_guidance": "Preserve las curvaturas naturales de la columna y exhale durante el esfuerzo.",
        }

    # 5. Moderate Stoop / Trunk Forward Tilt
    if trunk_angle >= 20.0 and avg_knee_angle > 130.0:
        return {
            "pose_name": "Inclinacion Anterior de Tronco",
            "pose_key": "trunk_inclination",
            "safety_verdict": "FATIGA DE ERECTORES ESPINALES",
            "risk_tag": "warning",
            "recommendation": "Incline el tronco menos de 20°. Flexione caderas y rodillas para descender el centro de masa.",
            "target_guidance": "Ajuste la altura del plano de trabajo para mantener tronco neutro.",
        }

    # 6. Extended Reach (Arms outstretched)
    if max_shoulder_elevation > 40.0 and avg_elbow_angle > 140.0:
        return {
            "pose_name": "Alcance Distal Forzado (Brazo de Palanca Largo)",
            "pose_key": "extended_reach",
            "safety_verdict": "SOBRECARGA POR DISTANCIA HORIZONTAL",
            "risk_tag": "warning",
            "recommendation": "Acerque el objeto al abdomen. Cada 10 cm de separacion duplican el torque en L5/S1.",
            "target_guidance": "Aproxime los pies al origen de la carga antes de iniciar la elevacion.",
        }

    # 7. Seated / Desk Posture
    if 75.0 <= avg_hip_angle <= 110.0 and 75.0 <= avg_knee_angle <= 110.0:
        return {
            "pose_name": "Postura Sedente de Escritorio",
            "pose_key": "seated_posture",
            "safety_verdict": "POSTURA SEDENTE ESTABLE",
            "risk_tag": "safe",
            "recommendation": "Aplique regla 90-90-90 (codos, cadera, rodillas). Apoye pies en suelo y zona lumbar firme.",
            "target_guidance": "Realice pausas activas cada 45 minutos para aliviar presion discal.",
        }

    # 8. Standard Upright Standing
    return {
        "pose_name": "Bipedestacion Neutral Erguida",
        "pose_key": "standing_neutral",
        "safety_verdict": "ALINEACION BIOMECANICA SEGURA",
        "risk_tag": "safe",
        "recommendation": "Postura de bajo estres musculoesqueletico. Alterne apoyo de pies si permanece de pie prolongadamente.",
        "target_guidance": "Mantenga hombros relajados y peso distribuido simetricamente.",
    }



def calculate_wrist_angle(
    elbow: Union[np.ndarray, list, tuple],
    wrist: Union[np.ndarray, list, tuple],
    hand_tip: Union[np.ndarray, list, tuple],
    interior: bool = True,
) -> float:
    """
    Calculates wrist deviation / flexion angle.

    Args:
        elbow: Elbow joint coordinates.
        wrist: Wrist joint coordinates (vertex).
        hand_tip: Index finger or pinky coordinates.
        interior: If True, interior angle (~180 deg = neutral straight wrist).
                  If False, deviation from straight (~0 deg = neutral).

    Returns:
        Angle in degrees.
    """
    interior_angle = calculate_angle_3pt(elbow, wrist, hand_tip)
    if interior:
        return interior_angle
    return float(abs(180.0 - interior_angle))


def calculate_reach_height(
    mid_hip: Union[np.ndarray, list, tuple],
    wrist: Union[np.ndarray, list, tuple],
    world_landmarks: Optional[np.ndarray] = None,
    image_scale_m_per_px: Optional[float] = None,
    ankle: Optional[Union[np.ndarray, list, tuple]] = None,
) -> Tuple[float, float]:
    """
    Calculates the vertical reach and forward horizontal distance of the wrist in meters.

    Args:
        mid_hip: Mid-hip coordinates [x, y] or [x, y, z].
        wrist: Wrist coordinates [x, y] or [x, y, z].
        world_landmarks: Optional (33, 3) 3D world landmark matrix in meters.
        image_scale_m_per_px: Optional pixel-to-meter conversion factor for 2D.
        ankle: Optional ankle coordinates to measure vertical reach from floor level.

    Returns:
        Tuple of (vertical_reach_m, forward_distance_m):
            - vertical_reach_m: Vertical height of wrist relative to floor/ankle (or hip if ankle unavailable).
            - forward_distance_m: Horizontal distance from hip/feet to wrist in meters.
    """
    hip = np.asarray(mid_hip, dtype=np.float64)
    wr = np.asarray(wrist, dtype=np.float64)

    # 1. If 3D metric world coordinates are provided
    if len(hip) == 3 and len(wr) == 3:
        # In MediaPipe world coordinates:
        # Y is pointing DOWN, X is LATERAL (right), Z is FORWARD (depth)
        # Vertical reach relative to hip (upwards positive)
        dy = -(wr[1] - hip[1])

        # If ankle is provided in 3D, calculate vertical reach from floor
        if ankle is not None and len(ankle) == 3:
            ank = np.asarray(ankle, dtype=np.float64)
            vertical_reach_m = float(-(wr[1] - ank[1]))
        else:
            # Baseline human hip height ~0.90 m from floor
            vertical_reach_m = float(0.90 + dy)

        # Forward horizontal distance (combination of X lateral and Z depth)
        dx = wr[0] - hip[0]
        dz = wr[2] - hip[2]
        forward_distance_m = float(np.sqrt(dx * dx + dz * dz))

        return vertical_reach_m, forward_distance_m

    # 2. 2D Coordinates with scale factor
    if image_scale_m_per_px is None:
        # Default fallback scale assuming standard human torso length = 0.55m
        image_scale_m_per_px = 0.002

    # In 2D image coordinates: Y points down
    dy_px = -(wr[1] - hip[1])  # upward positive
    dx_px = abs(wr[0] - hip[0])

    if ankle is not None:
        ank = np.asarray(ankle, dtype=np.float64)
        vertical_reach_m = float(-(wr[1] - ank[1]) * image_scale_m_per_px)
    else:
        vertical_reach_m = float(0.90 + dy_px * image_scale_m_per_px)

    forward_distance_m = float(dx_px * image_scale_m_per_px)

    return vertical_reach_m, forward_distance_m


def determine_side_profile(
    landmarks_2d_pixels: np.ndarray,
    visibilities: np.ndarray,
    min_confidence: float = 0.5,
) -> str:
    """
    Automatically detects worker sagittal side profile ('left', 'right', or 'frontal')
    based on landmark confidence and lateral spread.

    Left side keypoints: Shoulder(11), Hip(23), Knee(25), Ankle(27), Wrist(15)
    Right side keypoints: Shoulder(12), Hip(24), Knee(26), Ankle(28), Wrist(16)

    Args:
        landmarks_2d_pixels: (33, 2) pixel coordinates.
        visibilities: (33,) visibility scores.
        min_confidence: Threshold for keypoint validity.

    Returns:
        'left', 'right', or 'frontal'.
    """
    left_indices = [11, 23, 25, 27, 15]
    right_indices = [12, 24, 26, 28, 16]

    left_scores = visibilities[left_indices]
    right_scores = visibilities[right_indices]

    left_mean = float(np.mean(left_scores))
    right_mean = float(np.mean(right_scores))

    # Check horizontal separation between shoulders and hips
    l_sh = landmarks_2d_pixels[11]
    r_sh = landmarks_2d_pixels[12]
    shoulder_width_px = np.linalg.norm(l_sh - r_sh)

    # Torso height proxy
    l_hip = landmarks_2d_pixels[23]
    torso_height_px = np.linalg.norm(l_sh - l_hip)

    # If worker is facing camera directly, shoulder width is large relative to torso height
    aspect = shoulder_width_px / max(torso_height_px, 1.0)
    if aspect > 0.45 and left_mean > min_confidence and right_mean > min_confidence:
        return "frontal"

    if left_mean >= right_mean:
        return "left"
    return "right"


def compute_body_dimensions(landmarks_3d_meters: np.ndarray) -> Dict[str, float]:
    """
    Estimates subject segment lengths (in meters) from 3D metric landmarks.

    Args:
        landmarks_3d_meters: (33, 3) array of world coordinates in meters.

    Returns:
        Dictionary containing segment lengths in meters:
        - torso_length_m
        - thigh_length_m
        - shank_length_m
        - upper_arm_length_m
        - forearm_length_m
        - estimated_height_m
    """
    pts = landmarks_3d_meters
    mid_shoulder = 0.5 * (pts[11] + pts[12])
    mid_hip = 0.5 * (pts[23] + pts[24])
    mid_knee = 0.5 * (pts[25] + pts[26])
    mid_ankle = 0.5 * (pts[27] + pts[28])

    torso_len = float(np.linalg.norm(mid_shoulder - mid_hip))
    thigh_len = float(np.linalg.norm(mid_hip - mid_knee))
    shank_len = float(np.linalg.norm(mid_knee - mid_ankle))

    # Upper arm and forearm (averaged across left and right)
    l_up_arm = np.linalg.norm(pts[11] - pts[13])
    r_up_arm = np.linalg.norm(pts[12] - pts[14])
    up_arm_len = float(0.5 * (l_up_arm + r_up_arm))

    l_forearm = np.linalg.norm(pts[13] - pts[15])
    r_forearm = np.linalg.norm(pts[14] - pts[16])
    forearm_len = float(0.5 * (l_forearm + r_forearm))

    # Estimated total standing height (torso + thigh + shank + head proxy)
    head_len = float(np.linalg.norm(pts[0] - mid_shoulder))
    estimated_height = float(torso_len + thigh_len + shank_len + head_len + 0.08)

    return {
        "torso_length_m": round(torso_len, 4),
        "thigh_length_m": round(thigh_len, 4),
        "shank_length_m": round(shank_len, 4),
        "upper_arm_length_m": round(up_arm_len, 4),
        "forearm_length_m": round(forearm_len, 4),
        "estimated_height_m": round(estimated_height, 4),
    }
