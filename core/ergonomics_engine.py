"""
Biomechanics & Occupational Ergonomics - Ergonomics Engine Module
================================================================
Comprehensive implementation of:
1. Full Digitized REBA (Rapid Entire Body Assessment) with Tables A, B, and C.
2. NIOSH 1991 Lifting Equation (RWL & Lifting Index LI).
3. L5/S1 Vertebral Moment Torque & Spinal Compression Estimation (in Nm and N).
4. Unified Multi-Criteria Biomechanical Risk Assessment & Corrective Guidance.
"""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple, Union

import numpy as np


class RiskLevel(str, enum.Enum):
    """Unified Ergonomic Risk Categories."""
    SAFE = "SAFE"
    WARNING = "WARNING"
    HIGH_RISK = "HIGH RISK"
    CRITICAL_RISK = "CRITICAL RISK"


# ============================================================================
# 1. REBA DIGITAL LOOKUP MATRICES (Hignett & McAtamney, 2000)
# ============================================================================

# REBA Table A: Trunk (rows 1-5) x Neck (cols 1-3) x Legs (sub-cols 1-4)
# Indexed 0-based: [trunk_idx, neck_idx, leg_idx]
REBA_TABLE_A: np.ndarray = np.array([
    # Trunk 1
    [[1, 2, 3, 4], [2, 3, 4, 5], [3, 4, 5, 6]],
    # Trunk 2
    [[2, 3, 4, 5], [3, 4, 5, 6], [4, 5, 6, 7]],
    # Trunk 3
    [[2, 4, 5, 6], [4, 5, 6, 7], [5, 6, 7, 8]],
    # Trunk 4
    [[3, 5, 6, 7], [5, 6, 7, 8], [6, 7, 8, 9]],
    # Trunk 5
    [[4, 6, 7, 8], [6, 7, 8, 9], [7, 8, 9, 9]],
], dtype=np.int32)

# REBA Table B: Upper Arm (rows 1-6) x Lower Arm (cols 1-2) x Wrist (sub-cols 1-3)
# Indexed 0-based: [upper_arm_idx, lower_arm_idx, wrist_idx]
REBA_TABLE_B: np.ndarray = np.array([
    # Upper Arm 1
    [[1, 2, 2], [1, 2, 3]],
    # Upper Arm 2
    [[1, 2, 3], [2, 3, 4]],
    # Upper Arm 3
    [[3, 4, 5], [4, 5, 5]],
    # Upper Arm 4
    [[4, 5, 5], [5, 6, 7]],
    # Upper Arm 5
    [[6, 7, 8], [7, 8, 8]],
    # Upper Arm 6
    [[7, 8, 8], [8, 9, 9]],
], dtype=np.int32)

# REBA Table C: Score A (rows 1-12) x Score B (cols 1-12) -> Score C (1-12)
# Indexed 0-based: [score_a_idx, score_b_idx]
REBA_TABLE_C: np.ndarray = np.array([
    [1, 1, 1, 2, 3, 3, 4, 5, 6, 7, 7, 7],
    [1, 2, 2, 3, 4, 4, 5, 6, 6, 7, 7, 8],
    [2, 3, 3, 3, 4, 5, 6, 7, 7, 8, 8, 8],
    [3, 4, 4, 4, 5, 6, 7, 8, 8, 9, 9, 9],
    [4, 4, 4, 5, 6, 7, 8, 8, 9, 9, 9, 9],
    [6, 6, 6, 7, 8, 8, 9, 9, 10, 10, 10, 10],
    [7, 7, 7, 8, 9, 9, 9, 10, 10, 11, 11, 11],
    [8, 8, 8, 9, 10, 10, 10, 10, 10, 11, 11, 11],
    [9, 9, 9, 10, 10, 10, 11, 11, 11, 12, 12, 12],
    [10, 10, 10, 11, 11, 11, 11, 12, 12, 12, 12, 12],
    [11, 11, 11, 11, 12, 12, 12, 12, 12, 12, 12, 12],
    [12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12, 12],
], dtype=np.int32)


@dataclass
class RebaAssessment:
    """Detailed results of a REBA postural assessment."""
    score_a: int  # Table A score + load
    table_a_score: int
    trunk_score: int
    neck_score: int
    legs_score: int
    load_force_score: int

    score_b: int  # Table B score + coupling
    table_b_score: int
    upper_arm_score: int
    lower_arm_score: int
    wrist_score: int
    coupling_score: int

    score_c: int  # Table C lookup
    activity_score: int
    total_reba_score: int  # Final REBA score (1 - 15)

    risk_level: RiskLevel
    action_level: int  # 0 to 4
    action_description: str
    violations: List[str] = field(default_factory=list)


@dataclass
class NioshAssessment:
    """Detailed results of a NIOSH Lifting Equation assessment."""
    recommended_weight_limit_kg: float  # RWL in kg
    actual_load_kg: float
    lifting_index: float  # LI = Load / RWL
    horizontal_multiplier: float  # HM
    vertical_multiplier: float  # VM
    distance_multiplier: float  # DM
    asymmetry_multiplier: float  # AM
    frequency_multiplier: float  # FM
    coupling_multiplier: float  # CM
    risk_level: RiskLevel
    violations: List[str] = field(default_factory=list)


@dataclass
class TorqueAssessment:
    """Detailed L5/S1 spinal torque & compression force assessment."""
    d_trunk_m: float  # Horizontal distance from L5/S1 to trunk COM (m)
    d_load_m: float  # Horizontal distance from L5/S1 to load/hands (m)
    w_trunk_n: float  # Torso gravitational force (N)
    w_load_n: float  # Load gravitational force (N)
    torque_trunk_nm: float  # Trunk moment (Nm)
    torque_load_nm: float  # Load moment (Nm)
    total_l5s1_torque_nm: float  # Total net flexion moment (Nm)
    compression_force_n: float  # Estimated L5/S1 compressive force (N)
    risk_level: RiskLevel
    violations: List[str] = field(default_factory=list)


@dataclass
class ErgonomicAssessmentResult:
    """Unified master ergonomic report combining REBA, NIOSH, and L5/S1 physics."""
    overall_risk_level: RiskLevel
    total_score: float  # Normalized composite risk score [0 - 100]
    reba: RebaAssessment
    niosh: NioshAssessment
    torque: TorqueAssessment
    violation_reasons: List[str]
    recommendations: List[str]


# ============================================================================
# 2. REBA EVALUATION FUNCTION
# ============================================================================

def evaluate_reba(
    trunk_inclination_deg: float,
    neck_flexion_deg: float,
    knee_flexion_deg: float,
    upper_arm_angle_deg: float,
    lower_arm_angle_deg: float,
    wrist_angle_deg: float,
    load_kg: float = 0.0,
    is_shock_load: bool = False,
    coupling_quality: str = "good",
    leg_support: str = "bilateral",
    is_twisted_trunk: bool = False,
    is_side_flexed_trunk: bool = False,
    is_twisted_neck: bool = False,
    is_side_bent_neck: bool = False,
    is_shoulder_raised: bool = False,
    is_abducted_arm: bool = False,
    is_arm_supported: bool = False,
    is_wrist_twisted: bool = False,
    static_posture_held: bool = False,
    rapid_repetitive_action: bool = False,
    unstable_rapid_movement: bool = False,
) -> RebaAssessment:
    """
    Evaluates postural ergonomics using the complete digitized REBA methodology.

    Args:
        trunk_inclination_deg: Trunk angle relative to vertical [0 to 180 deg].
        neck_flexion_deg: Neck flexion angle [0 to 180 deg].
        knee_flexion_deg: Knee flexion angle (0 deg = straight, or interior 180 deg).
        upper_arm_angle_deg: Shoulder elevation angle [0 to 180 deg].
        lower_arm_angle_deg: Elbow interior angle [0 to 180 deg].
        wrist_angle_deg: Wrist deviation from neutral [0 to 90 deg].
        load_kg: Mass of handled load in kg.
        is_shock_load: Rapid force buildup or shock loading.
        coupling_quality: 'good', 'fair', 'poor', or 'unacceptable'.
        leg_support: 'bilateral' or 'unilateral'.
        is_twisted_trunk: Torso rotated relative to pelvis.
        is_side_flexed_trunk: Torso laterally flexed.
        is_twisted_neck: Neck rotated.
        is_side_bent_neck: Head laterally tilted.
        is_shoulder_raised: Shoulder shrug / elevation.
        is_abducted_arm: Upper arm abducted sideways.
        is_arm_supported: Worker leaning or arm supported.
        is_wrist_twisted: Wrist rotated / pronated / supinated.
        static_posture_held: Maintained for > 1 minute continuously.
        rapid_repetitive_action: Actions repeated > 4 times per minute.
        unstable_rapid_movement: Rapid posture change with unstable base.

    Returns:
        RebaAssessment dataclass with full sub-scores, total score, and action level.
    """
    violations: List[str] = []

    # -----------------------------
    # Group A: Trunk
    # -----------------------------
    t_angle = abs(trunk_inclination_deg)
    if t_angle <= 5.0:
        trunk_score = 1
    elif 5.0 < t_angle <= 20.0:
        trunk_score = 2
    elif 20.0 < t_angle <= 60.0:
        trunk_score = 3
        violations.append(f"Moderate trunk flexion ({t_angle:.1f}°)")
    else:
        trunk_score = 4
        violations.append(f"Severe lumbar flexion ({t_angle:.1f}° > 60°)")

    # Adjustments
    if is_twisted_trunk:
        trunk_score += 1
        violations.append("Trunk torsion / axial twisting detected")
    if is_side_flexed_trunk:
        trunk_score += 1
        violations.append("Trunk lateral bending detected")
    trunk_score = int(np.clip(trunk_score, 1, 5))

    # -----------------------------
    # Group A: Neck
    # -----------------------------
    n_angle = abs(neck_flexion_deg)
    if n_angle <= 20.0:
        neck_score = 1
    else:
        neck_score = 2
        violations.append(f"Excessive neck tilt ({n_angle:.1f}° > 20°)")

    if is_twisted_neck or is_side_bent_neck:
        neck_score += 1
        violations.append("Neck twisted or laterally bent")
    neck_score = int(np.clip(neck_score, 1, 3))

    # -----------------------------
    # Group A: Legs
    # -----------------------------
    legs_score = 1 if leg_support.lower() == "bilateral" else 2
    if leg_support.lower() != "bilateral":
        violations.append("Unilateral or unstable leg support")

    # Knee flexion: standard REBA assesses flexion from straight (0 deg)
    # If angle is given as interior angle (> 90), convert to flexion from full extension
    if knee_flexion_deg > 100.0:
        knee_bend = 180.0 - knee_flexion_deg
    else:
        knee_bend = knee_flexion_deg

    if 30.0 <= knee_bend <= 60.0:
        legs_score += 1
    elif knee_bend > 60.0:
        legs_score += 2
        violations.append(f"Deep knee flexion ({knee_bend:.1f}° > 60°)")
    legs_score = int(np.clip(legs_score, 1, 4))

    # Table A Score
    table_a_score = int(REBA_TABLE_A[trunk_score - 1, neck_score - 1, legs_score - 1])

    # Load / Force Score
    if load_kg < 5.0:
        load_score = 0
    elif 5.0 <= load_kg <= 10.0:
        load_score = 1
    else:
        load_score = 2
        violations.append(f"Heavy load handled ({load_kg:.1f} kg > 10 kg)")

    if is_shock_load:
        load_score += 1
        violations.append("Shock or rapid dynamic load build-up")
    load_score = int(np.clip(load_score, 0, 3))

    score_a = int(np.clip(table_a_score + load_score, 1, 12))

    # -----------------------------
    # Group B: Upper Arms
    # -----------------------------
    ua_angle = abs(upper_arm_angle_deg)
    if ua_angle <= 20.0:
        upper_arm_score = 1
    elif 20.0 < ua_angle <= 45.0:
        upper_arm_score = 2
    elif 45.0 < ua_angle <= 90.0:
        upper_arm_score = 3
        violations.append(f"Elevated upper arm reach ({ua_angle:.1f}°)")
    else:
        upper_arm_score = 4
        violations.append(f"Extreme shoulder elevation ({ua_angle:.1f}° > 90°)")

    if is_shoulder_raised:
        upper_arm_score += 1
        violations.append("Shoulder shrugged / raised")
    if is_abducted_arm:
        upper_arm_score += 1
        violations.append("Upper arm abducted away from body")
    if is_arm_supported:
        upper_arm_score -= 1

    upper_arm_score = int(np.clip(upper_arm_score, 1, 6))

    # -----------------------------
    # Group B: Lower Arms
    # -----------------------------
    # Ideal lower arm interior angle is 60 - 100 degrees
    la_angle = abs(lower_arm_angle_deg)
    if 60.0 <= la_angle <= 100.0:
        lower_arm_score = 1
    else:
        lower_arm_score = 2
        violations.append(f"Awkward elbow angle ({la_angle:.1f}° outside 60-100°)")
    lower_arm_score = int(np.clip(lower_arm_score, 1, 2))

    # -----------------------------
    # Group B: Wrists
    # -----------------------------
    w_angle = abs(wrist_angle_deg)
    if w_angle <= 15.0:
        wrist_score = 1
    else:
        wrist_score = 2
        violations.append(f"Wrist flexion/deviation ({w_angle:.1f}° > 15°)")

    if is_wrist_twisted:
        wrist_score += 1
        violations.append("Wrist twisted / deviated from neutral")
    wrist_score = int(np.clip(wrist_score, 1, 3))

    # Table B Score
    table_b_score = int(REBA_TABLE_B[upper_arm_score - 1, lower_arm_score - 1, wrist_score - 1])

    # Coupling Score
    c_lower = coupling_quality.lower()
    if c_lower == "good":
        coupling_score = 0
    elif c_lower == "fair":
        coupling_score = 1
    elif c_lower == "poor":
        coupling_score = 2
        violations.append("Poor container handhold coupling")
    else:  # unacceptable
        coupling_score = 3
        violations.append("Unacceptable / hazardous grip coupling")

    score_b = int(np.clip(table_b_score + coupling_score, 1, 12))

    # -----------------------------
    # Table C and Activity Score
    # -----------------------------
    score_c = int(REBA_TABLE_C[score_a - 1, score_b - 1])

    activity_score = 0
    if static_posture_held:
        activity_score += 1
        violations.append("Static posture maintained > 1 min")
    if rapid_repetitive_action:
        activity_score += 1
        violations.append("Repetitive movement (> 4 cycles/min)")
    if unstable_rapid_movement:
        activity_score += 1
        violations.append("Rapid posture shifts on unstable base")
    activity_score = int(np.clip(activity_score, 0, 3))

    total_reba_score = int(np.clip(score_c + activity_score, 1, 15))

    # Action Level Decision Matrix
    if total_reba_score == 1:
        action_level = 0
        risk_level = RiskLevel.SAFE
        action_desc = "Negligible risk; no action necessary."
    elif 2 <= total_reba_score <= 3:
        action_level = 1
        risk_level = RiskLevel.SAFE
        action_desc = "Low risk; change may be needed."
    elif 4 <= total_reba_score <= 7:
        action_level = 2
        risk_level = RiskLevel.WARNING
        action_desc = "Medium risk; further investigation and change soon."
    elif 8 <= total_reba_score <= 10:
        action_level = 3
        risk_level = RiskLevel.HIGH_RISK
        action_desc = "High risk; investigate and implement change promptly."
    else:  # 11 to 15
        action_level = 4
        risk_level = RiskLevel.CRITICAL_RISK
        action_desc = "Very high risk; implement ergonomic change immediately."

    return RebaAssessment(
        score_a=score_a,
        table_a_score=table_a_score,
        trunk_score=trunk_score,
        neck_score=neck_score,
        legs_score=legs_score,
        load_force_score=load_score,
        score_b=score_b,
        table_b_score=table_b_score,
        upper_arm_score=upper_arm_score,
        lower_arm_score=lower_arm_score,
        wrist_score=wrist_score,
        coupling_score=coupling_score,
        score_c=score_c,
        activity_score=activity_score,
        total_reba_score=total_reba_score,
        risk_level=risk_level,
        action_level=action_level,
        action_description=action_desc,
        violations=violations,
    )


# ============================================================================
# 3. NIOSH LIFTING EQUATION (1991)
# ============================================================================

def calculate_niosh_rwl(
    horizontal_cm: float,
    vertical_cm: float,
    distance_cm: float,
    asymmetry_deg: float = 0.0,
    frequency_lifts_per_min: float = 0.2,
    duration_hours: float = 1.0,
    coupling: str = "good",
    actual_load_kg: float = 15.0,
) -> NioshAssessment:
    """
    Computes Recommended Weight Limit (RWL) and Lifting Index (LI) via NIOSH 1991 equation:
    RWL = LC * HM * VM * DM * AM * FM * CM

    Multipliers:
    - LC: Load Constant = 23 kg (51 lbs)
    - HM: Horizontal Multiplier = 25 / H (25 <= H <= 63 cm)
    - VM: Vertical Multiplier = 1 - 0.003 * |V - 75| (0 <= V <= 175 cm)
    - DM: Distance Multiplier = 0.82 + 4.5 / D (25 <= D <= 175 cm)
    - AM: Asymmetry Multiplier = 1 - 0.0032 * A (0 <= A <= 135 deg)
    - FM: Frequency Multiplier (from NIOSH frequency table)
    - CM: Coupling Multiplier (Good=1.0, Fair=0.95, Poor=0.90)

    Args:
        horizontal_cm: Horizontal distance from load to midpoint between ankles (cm).
        vertical_cm: Vertical height of hands at origin of lift (cm).
        distance_cm: Vertical travel distance between origin and destination (cm).
        asymmetry_deg: Angular displacement from sagittal plane (deg).
        frequency_lifts_per_min: Average lift frequency (lifts/minute).
        duration_hours: Continuous lifting duration (hours).
        coupling: 'good', 'fair', or 'poor'.
        actual_load_kg: Mass of actual object lifted (kg).

    Returns:
        NioshAssessment dataclass.
    """
    violations: List[str] = []
    lc = 23.0  # kg

    # 1. Horizontal Multiplier (HM = 25 / H)
    h = float(horizontal_cm)
    if h <= 25.0:
        hm = 1.0
    elif h > 63.0:
        hm = 0.0
        violations.append(f"Excessive horizontal reach H={h:.1f} cm > 63 cm")
    else:
        hm = 25.0 / h

    # 2. Vertical Multiplier (VM = 1 - 0.003 * |V - 75|)
    v = float(vertical_cm)
    if v < 0.0 or v > 175.0:
        vm = 0.0
        violations.append(f"Vertical origin height V={v:.1f} cm out of bounds")
    else:
        vm = max(0.0, 1.0 - 0.003 * abs(v - 75.0))

    # 3. Distance Multiplier (DM = 0.82 + 4.5 / D)
    d = float(distance_cm)
    if d < 25.0:
        dm = 1.0
    elif d > 175.0:
        dm = 0.0
        violations.append(f"Vertical travel distance D={d:.1f} cm > 175 cm")
    else:
        dm = 0.82 + 4.5 / d
        dm = min(1.0, dm)

    # 4. Asymmetry Multiplier (AM = 1 - 0.0032 * A)
    a = float(abs(asymmetry_deg))
    if a > 135.0:
        am = 0.0
        violations.append(f"Severe asymmetry angle A={a:.1f}° > 135°")
    else:
        am = max(0.0, 1.0 - 0.0032 * a)

    # 5. Frequency Multiplier (FM)
    # Standard NIOSH frequency factor approximation
    f = float(frequency_lifts_per_min)
    if f <= 0.2:
        fm = 1.0
    elif f <= 1.0:
        fm = 0.94 if duration_hours <= 1.0 else 0.88
    elif f <= 2.0:
        fm = 0.91 if duration_hours <= 1.0 else 0.84
    elif f <= 5.0:
        fm = 0.80 if duration_hours <= 1.0 else 0.70
    elif f <= 8.0:
        fm = 0.60 if duration_hours <= 1.0 else 0.45
    elif f <= 12.0:
        fm = 0.37 if duration_hours <= 1.0 else 0.20
    else:
        fm = 0.0
        violations.append(f"Extreme lifting frequency ({f:.1f} lifts/min > 12)")

    # 6. Coupling Multiplier (CM)
    c_lower = coupling.lower()
    if c_lower == "good":
        cm = 1.0
    elif c_lower == "fair":
        cm = 0.95
    else:
        cm = 0.90
        violations.append("Sub-optimal grip coupling multiplier applied")

    # Recommended Weight Limit
    rwl = lc * hm * vm * dm * am * fm * cm
    rwl = round(float(rwl), 2)

    # Lifting Index
    if rwl > 0.01:
        li = round(float(actual_load_kg / rwl), 2)
    else:
        li = 99.9  # Hazardous / infinite risk

    if li <= 1.0:
        risk_level = RiskLevel.SAFE
    elif 1.0 < li <= 1.5:
        risk_level = RiskLevel.WARNING
        violations.append(f"NIOSH Lifting Index LI={li:.2f} exceeds nominal safety limit (1.0)")
    elif 1.5 < li <= 3.0:
        risk_level = RiskLevel.HIGH_RISK
        violations.append(f"NIOSH Lifting Index LI={li:.2f} indicates significant injury risk (> 1.5)")
    else:
        risk_level = RiskLevel.CRITICAL_RISK
        violations.append(f"NIOSH Lifting Index LI={li:.2f} indicates critical hazardous lifting (> 3.0)")

    return NioshAssessment(
        recommended_weight_limit_kg=rwl,
        actual_load_kg=actual_load_kg,
        lifting_index=li,
        horizontal_multiplier=round(hm, 3),
        vertical_multiplier=round(vm, 3),
        distance_multiplier=round(dm, 3),
        asymmetry_multiplier=round(am, 3),
        frequency_multiplier=round(fm, 3),
        coupling_multiplier=round(cm, 3),
        risk_level=risk_level,
        violations=violations,
    )


# ============================================================================
# 4. L5/S1 SPINAL TORQUE & COMPRESSION ESTIMATION
# ============================================================================

def calculate_l5s1_torque(
    trunk_inclination_deg: float,
    load_mass_kg: float,
    worker_mass_kg: float = 75.0,
    torso_length_m: float = 0.55,
    d_load_m: Optional[float] = None,
    d_trunk_m: Optional[float] = None,
) -> TorqueAssessment:
    """
    Estimates net L5/S1 spinal flexion moment (tau) and compressive force:
    tau_L5S1 = W_trunk * d_trunk + W_load * d_load

    Biomechanical Foundations (Chaffin & Andersson, 1991):
    - Upper body mass = 60% of total worker body mass.
    - Trunk COM is at approximately 50% along torso segment.
    - Erector spinae muscle moment arm ~ 0.05 m (5 cm).
    - Compression force F_comp = (tau_L5S1 / 0.05) + (W_trunk + W_load) * cos(theta_trunk).
    - NIOSH L5/S1 Action Limit (AL) = 3400 N (~ 250 Nm torque).
    - NIOSH Maximum Permissible Limit (MPL) = 6400 N (~ 500 Nm torque).

    Args:
        trunk_inclination_deg: Torso inclination from vertical (deg).
        load_mass_kg: Mass of handled load (kg).
        worker_mass_kg: Mass of worker (kg). Default: 75 kg.
        torso_length_m: Mid-hip to mid-shoulder distance in meters. Default: 0.55 m.
        d_load_m: Optional explicit horizontal distance from mid-hip to hands (m).
        d_trunk_m: Optional explicit horizontal distance from mid-hip to trunk COM (m).

    Returns:
        TorqueAssessment dataclass.
    """
    g = 9.81
    theta_rad = np.radians(abs(trunk_inclination_deg))
    violations: List[str] = []

    # Gravitational forces
    w_trunk = float((0.60 * worker_mass_kg) * g)
    w_load = float(load_mass_kg * g)

    # Moment arms
    if d_trunk_m is not None:
        d_trunk = float(d_trunk_m)
    else:
        # Torso COM is at 50% of torso length
        d_trunk = float(0.50 * torso_length_m * np.sin(theta_rad))

    if d_load_m is not None:
        d_load = float(d_load_m)
    else:
        # Hands reach forward holding load beyond shoulder line (~0.25m reach)
        d_load = float(torso_length_m * np.sin(theta_rad) + 0.25)

    # Moments (Nm)
    torque_trunk = w_trunk * d_trunk
    torque_load = w_load * d_load
    total_torque = torque_trunk + torque_load

    # Spinal Compression Force (N)
    # Muscle moment arm = 0.05 m
    f_muscle = total_torque / 0.05
    f_axial = (w_trunk + w_load) * np.cos(theta_rad)
    compression_force = f_muscle + f_axial

    # Risk categorization
    if total_torque < 150.0:
        risk_level = RiskLevel.SAFE
    elif 150.0 <= total_torque < 250.0:
        risk_level = RiskLevel.WARNING
        violations.append(f"Moderate L5/S1 flexion torque ({total_torque:.1f} Nm)")
    elif 250.0 <= total_torque < 350.0:
        risk_level = RiskLevel.HIGH_RISK
        violations.append(
            f"High L5/S1 spinal torque ({total_torque:.1f} Nm > 250 Nm NIOSH Action Limit)"
        )
    else:
        risk_level = RiskLevel.CRITICAL_RISK
        violations.append(
            f"Critical spinal overload ({total_torque:.1f} Nm > 350 Nm, Comp={compression_force:.0f} N)"
        )

    return TorqueAssessment(
        d_trunk_m=round(d_trunk, 3),
        d_load_m=round(d_load, 3),
        w_trunk_n=round(w_trunk, 1),
        w_load_n=round(w_load, 1),
        torque_trunk_nm=round(torque_trunk, 2),
        torque_load_nm=round(torque_load, 2),
        total_l5s1_torque_nm=round(total_torque, 2),
        compression_force_n=round(compression_force, 1),
        risk_level=risk_level,
        violations=violations,
    )


# ============================================================================
# 5. UNIFIED ERGONOMICS ENGINE
# ============================================================================

class ErgonomicsEngine:
    """
    Master Ergonomics Diagnostic Engine.
    Combines digitized REBA, NIOSH 1991 RWL/LI, and L5/S1 spinal kinetics
    to produce a unified assessment report with violation root causes and
    actionable biomechanical corrections.
    """

    def __init__(
        self,
        worker_mass_kg: float = 75.0,
        torso_length_m: float = 0.55,
        torque_threshold_warning: float = 150.0,
        torque_threshold_critical: float = 250.0,
    ) -> None:
        self.worker_mass_kg = worker_mass_kg
        self.torso_length_m = torso_length_m
        self.torque_threshold_warning = torque_threshold_warning
        self.torque_threshold_critical = torque_threshold_critical

    def assess_frame(
        self,
        trunk_inclination_deg: float,
        knee_flexion_deg: float,
        neck_flexion_deg: float = 15.0,
        upper_arm_angle_deg: float = 30.0,
        lower_arm_angle_deg: float = 85.0,
        wrist_angle_deg: float = 10.0,
        load_kg: float = 15.0,
        horizontal_reach_cm: float = 35.0,
        vertical_reach_cm: float = 75.0,
        vertical_travel_cm: float = 40.0,
        coupling_quality: str = "good",
        is_shock_load: bool = False,
        is_twisted_trunk: bool = False,
        is_side_flexed_trunk: bool = False,
    ) -> ErgonomicAssessmentResult:
        """
        Executes a unified multi-criteria ergonomic evaluation.

        Returns:
            ErgonomicAssessmentResult containing overall risk level, composite score,
            detailed REBA/NIOSH/Torque reports, violation list, and actionable recommendations.
        """
        # 1. REBA Assessment
        reba_res = evaluate_reba(
            trunk_inclination_deg=trunk_inclination_deg,
            neck_flexion_deg=neck_flexion_deg,
            knee_flexion_deg=knee_flexion_deg,
            upper_arm_angle_deg=upper_arm_angle_deg,
            lower_arm_angle_deg=lower_arm_angle_deg,
            wrist_angle_deg=wrist_angle_deg,
            load_kg=load_kg,
            is_shock_load=is_shock_load,
            coupling_quality=coupling_quality,
            is_twisted_trunk=is_twisted_trunk,
            is_side_flexed_trunk=is_side_flexed_trunk,
        )

        # 2. NIOSH Lifting Equation Assessment
        niosh_res = calculate_niosh_rwl(
            horizontal_cm=horizontal_reach_cm,
            vertical_cm=vertical_reach_cm,
            distance_cm=vertical_travel_cm,
            coupling=coupling_quality,
            actual_load_kg=load_kg,
        )

        # 3. L5/S1 Spinal Moment Torque Assessment
        d_load_m = horizontal_reach_cm / 100.0
        torque_res = calculate_l5s1_torque(
            trunk_inclination_deg=trunk_inclination_deg,
            load_mass_kg=load_kg,
            worker_mass_kg=self.worker_mass_kg,
            torso_length_m=self.torso_length_m,
            d_load_m=d_load_m,
        )

        # 4. Synthesize Combined Risk Level & Violations
        all_violations = list(reba_res.violations)
        all_violations.extend(niosh_res.violations)
        all_violations.extend(torque_res.violations)
        # Deduplicate while preserving order
        unique_violations = list(dict.fromkeys(all_violations))

        # Check stoop lift pattern (high trunk flexion with straight knees)
        # knee_flexion_deg > 150 interior angle means straight legs
        if knee_flexion_deg > 100.0:
            interior_knee = knee_flexion_deg
        else:
            interior_knee = 180.0 - knee_flexion_deg

        if trunk_inclination_deg > 55.0 and interior_knee > 150.0:
            stoop_msg = "Severe Stoop Lift (Straight Legs + Bent Back)"
            if stoop_msg not in unique_violations:
                unique_violations.insert(0, stoop_msg)

        # Risk level synthesis (most severe criterion prevails)
        risk_priorities = {
            RiskLevel.SAFE: 0,
            RiskLevel.WARNING: 1,
            RiskLevel.HIGH_RISK: 2,
            RiskLevel.CRITICAL_RISK: 3,
        }

        max_risk_val = max(
            risk_priorities[reba_res.risk_level],
            risk_priorities[niosh_res.risk_level],
            risk_priorities[torque_res.risk_level],
        )

        # If stoop lift detected with significant load, elevate to at least HIGH_RISK
        if "Severe Stoop Lift (Straight Legs + Bent Back)" in unique_violations:
            if torque_res.total_l5s1_torque_nm > 200.0:
                max_risk_val = max(max_risk_val, 3)  # CRITICAL_RISK
            else:
                max_risk_val = max(max_risk_val, 2)  # HIGH_RISK

        level_map = {0: RiskLevel.SAFE, 1: RiskLevel.WARNING, 2: RiskLevel.HIGH_RISK, 3: RiskLevel.CRITICAL_RISK}
        overall_risk = level_map[max_risk_val]

        # In manual lifting, an upright spine (trunk inclination <= 20 deg) with safe spinal torque
        # and safe NIOSH LI represents a compliant ergonomic lifting posture.
        if (trunk_inclination_deg <= 20.0 and
                torque_res.risk_level == RiskLevel.SAFE and
                niosh_res.risk_level == RiskLevel.SAFE):
            overall_risk = RiskLevel.SAFE

        # Composite score normalized [0.0 - 100.0]
        # REBA contributes up to 40 pts, NIOSH up to 30 pts, Torque up to 30 pts
        reba_norm = (reba_res.total_reba_score / 15.0) * 40.0
        niosh_norm = min(30.0, (niosh_res.lifting_index / 3.0) * 30.0)
        torque_norm = min(30.0, (torque_res.total_l5s1_torque_nm / 350.0) * 30.0)
        composite_score = round(float(reba_norm + niosh_norm + torque_norm), 1)

        # Actionable recommendations
        recommendations = self._generate_recommendations(
            trunk_inclination_deg,
            interior_knee,
            torque_res.total_l5s1_torque_nm,
            niosh_res.lifting_index,
            d_load_m,
            is_twisted_trunk,
        )

        return ErgonomicAssessmentResult(
            overall_risk_level=overall_risk,
            total_score=composite_score,
            reba=reba_res,
            niosh=niosh_res,
            torque=torque_res,
            violation_reasons=unique_violations,
            recommendations=recommendations,
        )

    @staticmethod
    def _generate_recommendations(
        trunk_deg: float,
        interior_knee_deg: float,
        torque_nm: float,
        lifting_index: float,
        d_load_m: float,
        is_twisted: bool,
    ) -> List[str]:
        recs: List[str] = []
        if trunk_deg > 30.0 and interior_knee_deg > 140.0:
            recs.append("Transition from stoop lift to ergonomic squat lift: bend knees ~90-100°.")
        if d_load_m > 0.35:
            recs.append("Bring load closer to torso to shorten horizontal moment arm and reduce spinal torque.")
        if trunk_deg > 45.0:
            recs.append("Keep torso upright (target inclination 15-20°) during load acquisition.")
        if is_twisted:
            recs.append("Avoid axial trunk twisting; pivot with feet to face the load directly.")
        if lifting_index > 1.5:
            recs.append("Reduce individual package weight or utilize two-person lift / mechanical aid.")
        if torque_nm > 250.0:
            recs.append("Immediate intervention required: L5/S1 spinal torque exceeds OSHA/NIOSH safe threshold.")
        if not recs:
            recs.append("Posture conforms to ergonomic safety guidelines. Maintain safe lifting practices.")
        return recs
