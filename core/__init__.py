"""
Biomechanics & MediaPipe Core Engine Package
===========================================
High-fidelity biomechanical assessment, computer vision pose estimation,
spine spline analysis, ergonomic scoring (REBA, NIOSH, L5/S1 torque),
ghost avatar synthesis, and real-time temporal signal filtering.
"""

from core.pose_detector import (
    IntermediatePoints,
    Landmark2D,
    Landmark3D,
    LandmarkIndex,
    POSE_CONNECTIONS,
    PoseDetector,
    PoseLandmarksResult,
)

from core.kinematics import (
    calculate_angle_3pt,
    calculate_elbow_flexion,
    calculate_knee_flexion,
    calculate_neck_flexion,
    calculate_reach_height,
    calculate_shoulder_flexion,
    calculate_trunk_inclination,
    calculate_wrist_angle,
    compute_body_dimensions,
    determine_side_profile,
)

from core.spine_spline import (
    compute_spine_spline,
    curvature_to_gradient_color,
    render_spine_spline,
    SpinePoint,
    SpineSplineResult,
)

from core.ergonomics_engine import (
    calculate_l5s1_torque,
    calculate_niosh_rwl,
    ErgonomicAssessmentResult,
    ErgonomicsEngine,
    evaluate_reba,
    NioshAssessment,
    RebaAssessment,
    REBA_TABLE_A,
    REBA_TABLE_B,
    REBA_TABLE_C,
    RiskLevel,
    TorqueAssessment,
)

from core.ghost_avatar import (
    GhostAvatarResult,
    GhostAvatarSynthesizer,
)

from core.signal_filter import (
    LandmarkTemporalFilter,
    OneEuroFilter,
    SavitzkyGolayFilter,
)

from core.posture_explainer import (
    PostureDiagnosis,
    explain_posture,
    stamp_audit_watermark,
)

__all__ = [
    # Pose Detector
    "LandmarkIndex",
    "POSE_CONNECTIONS",
    "Landmark2D",
    "Landmark3D",
    "IntermediatePoints",
    "PoseLandmarksResult",
    "PoseDetector",
    # Kinematics
    "calculate_angle_3pt",
    "calculate_trunk_inclination",
    "calculate_knee_flexion",
    "calculate_neck_flexion",
    "calculate_elbow_flexion",
    "calculate_shoulder_flexion",
    "calculate_wrist_angle",
    "calculate_reach_height",
    "determine_side_profile",
    "compute_body_dimensions",
    # Spine Spline
    "SpinePoint",
    "SpineSplineResult",
    "curvature_to_gradient_color",
    "compute_spine_spline",
    "render_spine_spline",
    # Ergonomics Engine
    "RiskLevel",
    "REBA_TABLE_A",
    "REBA_TABLE_B",
    "REBA_TABLE_C",
    "RebaAssessment",
    "NioshAssessment",
    "TorqueAssessment",
    "ErgonomicAssessmentResult",
    "evaluate_reba",
    "calculate_niosh_rwl",
    "calculate_l5s1_torque",
    "ErgonomicsEngine",
    # Ghost Avatar
    "GhostAvatarResult",
    "GhostAvatarSynthesizer",
    # Signal Filter
    "OneEuroFilter",
    "SavitzkyGolayFilter",
    "LandmarkTemporalFilter",
    # Posture Explainer & Auto-Snapshots
    "PostureDiagnosis",
    "explain_posture",
    "stamp_audit_watermark",
]
