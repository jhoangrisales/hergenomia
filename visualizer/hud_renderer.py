"""
Ergonomics OSHA AR HUD - Viewfinder Brackets, Metric Cards, Ghost Avatar & Risk Badges
Implements cyber HUD aesthetics: corner brackets, translucent data cards,
the translucent green ideal posture 'Ghost Avatar', and dynamic OSHA risk badges.
"""

from typing import Dict, Tuple, Optional, Union, List, Any
import math
import numpy as np
import cv2

from visualizer.drawing_utils import (
    COLOR_SAFE,
    COLOR_WARNING,
    COLOR_HIGH_RISK,
    COLOR_CRITICAL,
    COLOR_CYAN,
    COLOR_WHITE,
    COLOR_GHOST,
    COLOR_DARK_BG,
    COLOR_GRID,
    get_risk_color,
    draw_translucent_rounded_rect,
    draw_rounded_rect,
    draw_pill_label,
    draw_concentric_joint,
    put_text_clean,
    get_text_size_clean,
)
from visualizer.skeleton_painter import _parse_keypoints


def draw_viewfinder_brackets(
    frame: np.ndarray,
    bbox: Optional[Tuple[int, int, int, int]] = None,
    color: Tuple[int, int, int] = COLOR_WHITE,
    thickness: int = 2,
    length: int = 35,
    margin: int = 25,
    show_telemetry: bool = True,
    title: Optional[str] = None,
) -> np.ndarray:
    """
    Renders high-tech viewfinder corner brackets `[ ]` at frame margins or around a target worker bbox:
    - 4 corner right-angle brackets with corner accent notches
    - Optional telemetry coordinates in bottom-left (e.g. '94308 / 523163')
    - Corner grid markers (e.g. 'R4', 'B5', '08')
    """
    h_img, w_img = frame.shape[:2]

    if bbox is None:
        x1, y1 = margin, margin
        x2, y2 = w_img - margin, h_img - margin
    else:
        x1, y1, x2, y2 = bbox

    # Clamp bounds within frame
    x1, y1 = max(4, int(x1)), max(4, int(y1))
    x2, y2 = min(w_img - 5, int(x2)), min(h_img - 5, int(y2))

    w = x2 - x1
    h = y2 - y1
    if w <= 10 or h <= 10:
        return frame

    arm_len = min(length, w // 3, h // 3)

    # 1. Top-Left Corner Bracket
    cv2.line(frame, (x1, y1), (x1 + arm_len, y1), color, thickness, cv2.LINE_AA)
    cv2.line(frame, (x1, y1), (x1, y1 + arm_len), color, thickness, cv2.LINE_AA)
    cv2.rectangle(frame, (x1, y1), (x1 + 3, y1 + 3), color, -1)

    # 2. Top-Right Corner Bracket
    cv2.line(frame, (x2, y1), (x2 - arm_len, y1), color, thickness, cv2.LINE_AA)
    cv2.line(frame, (x2, y1), (x2, y1 + arm_len), color, thickness, cv2.LINE_AA)
    cv2.rectangle(frame, (x2 - 3, y1), (x2, y1 + 3), color, -1)

    # 3. Bottom-Left Corner Bracket
    cv2.line(frame, (x1, y2), (x1 + arm_len, y2), color, thickness, cv2.LINE_AA)
    cv2.line(frame, (x1, y2), (x1, y2 - arm_len), color, thickness, cv2.LINE_AA)
    cv2.rectangle(frame, (x1, y2 - 3), (x1 + 3, y2), color, -1)

    # 4. Bottom-Right Corner Bracket
    cv2.line(frame, (x2, y2), (x2 - arm_len, y2), color, thickness, cv2.LINE_AA)
    cv2.line(frame, (x2, y2), (x2, y2 - arm_len), color, thickness, cv2.LINE_AA)
    cv2.rectangle(frame, (x2 - 3, y2 - 3), (x2, y2), color, -1)

    # Cyber Telemetry Annotations (matching Image 1 & Image 3)
    if show_telemetry:
        font = cv2.FONT_HERSHEY_SIMPLEX
        # Bottom-left telemetry numbers
        telemetry_x = x1 + 4
        telemetry_y = y2 + 14
        if telemetry_y + 12 < h_img:
            cv2.putText(frame, "94308", (telemetry_x, telemetry_y), font, 0.32, (180, 190, 200), 1, cv2.LINE_AA)
            cv2.putText(frame, "523163", (telemetry_x, telemetry_y + 12), font, 0.32, (180, 190, 200), 1, cv2.LINE_AA)

        # Top-left grid ID or Title
        if title:
            draw_pill_label(
                frame,
                text=title,
                position=(x1 + 8, y1 - 4),
                bg_color=COLOR_DARK_BG,
                text_color=COLOR_WHITE,
                border_color=color,
                alpha=0.85,
                font_scale=0.42,
                font_thickness=1,
                padding=(8, 4),
                is_center=False,
            )
        else:
            cv2.putText(frame, "R4", (x1 + 6, y1 + 18), font, 0.38, (200, 200, 200), 1, cv2.LINE_AA)
            cv2.putText(frame, "B5", (x2 - 24, y1 + 18), font, 0.38, (200, 200, 200), 1, cv2.LINE_AA)
            cv2.putText(frame, "08", (x2 - 24, y2 - 8), font, 0.38, (200, 200, 200), 1, cv2.LINE_AA)

    return frame


def draw_metric_card(
    frame: np.ndarray,
    x: int,
    y: int,
    title: str,
    value_dict: Dict[str, Any],
    status_color: Tuple[int, int, int] = COLOR_SAFE,
    bg_alpha: float = 0.65,
    width: int = 290,
) -> Tuple[int, int, int, int]:
    """
    Renders a sleek dark translucent HUD card displaying real-time ergonomic metrics:
    - Translucent glass slate background with soft rounded edges
    - Colored left vertical accent bar indicator
    - Header with title and status indicator
    - Clean aligned key-value telemetry rows
    - Mini status progress bar at footer
    Returns bounding box: (x, y, width, total_height).
    """
    row_height = 24
    header_height = 36
    padding = 14
    n_rows = len(value_dict)
    total_height = header_height + n_rows * row_height + padding + 10

    h_img, w_img = frame.shape[:2]
    # Bound check
    x1 = max(0, min(x, w_img - width - 5))
    y1 = max(0, min(y, h_img - total_height - 5))
    x2 = x1 + width
    y2 = y1 + total_height

    # 1. Translucent Dark Glass Surface
    draw_translucent_rounded_rect(
        frame,
        (x1, y1),
        (x2, y2),
        bg_color=COLOR_DARK_BG,
        alpha=bg_alpha,
        border_color=(60, 75, 90),
        border_thickness=1,
        radius=8,
    )

    # 2. Left Status Accent Bar
    cv2.line(frame, (x1 + 3, y1 + 8), (x1 + 3, y2 - 8), status_color, 4, cv2.LINE_AA)

    # 3. Header Title & Status Dot
    font = cv2.FONT_HERSHEY_SIMPLEX
    title_x = x1 + padding + 2
    title_y = y1 + 22
    put_text_clean(frame, title.upper(), (title_x, title_y), font, 0.45, COLOR_WHITE, 1, cv2.LINE_AA)

    # Header Status Dot
    status_dot_x = x2 - padding - 4
    status_dot_y = y1 + 18
    cv2.circle(frame, (status_dot_x, status_dot_y), 5, status_color, -1, cv2.LINE_AA)
    cv2.circle(frame, (status_dot_x, status_dot_y), 2, COLOR_WHITE, -1, cv2.LINE_AA)

    # Separator Line
    sep_y = y1 + header_height
    cv2.line(frame, (x1 + padding, sep_y), (x2 - padding, sep_y), (50, 60, 75), 1, cv2.LINE_AA)

    # 4. Telemetry Key-Value Rows
    curr_y = sep_y + 18
    for key, val in value_dict.items():
        # Key label (light cyan/grey)
        key_str = f"{key}:"
        put_text_clean(frame, key_str, (title_x, curr_y), font, 0.40, (175, 195, 210), 1, cv2.LINE_AA)

        # Value label (right aligned, bold white or status color)
        val_str = str(val)
        (val_w, _), _ = get_text_size_clean(val_str, font, 0.42, 1)
        val_x = x2 - padding - val_w - 4

        # Highlight critical/warning values
        val_color = COLOR_WHITE
        if any(w in val_str.upper() for w in ["CRITICAL", "HIGH", "DANGER"]):
            val_color = COLOR_CRITICAL
        elif any(w in val_str.upper() for w in ["WARN", "MODERATE"]):
            val_color = COLOR_WARNING
        elif any(w in val_str.upper() for w in ["SAFE", "LOW"]):
            val_color = COLOR_SAFE

        put_text_clean(frame, val_str, (val_x, curr_y), font, 0.42, val_color, 1, cv2.LINE_AA)
        curr_y += row_height

    # 5. Mini Bottom Footer Accent Bar
    bar_x1 = x1 + padding
    bar_x2 = x2 - padding
    bar_y = y2 - 8
    cv2.line(frame, (bar_x1, bar_y), (bar_x2, bar_y), (40, 50, 65), 2, cv2.LINE_AA)
    cv2.line(frame, (bar_x1, bar_y), (bar_x1 + int((bar_x2 - bar_x1) * 0.7), bar_y), status_color, 2, cv2.LINE_AA)

    return (x1, y1, width, total_height)


def generate_ideal_posture(
    worker_landmarks: Union[np.ndarray, List, Dict],
    offset_x: float = 120.0,
    knee_flexion_deg: float = 95.0,
) -> np.ndarray:
    """
    Synthesizes an anatomically correct ergonomic squat posture ('Ghost Avatar')
    derived from worker keypoints:
    - Retains ankle/feet placement (+ offset_x)
    - Lowers pelvis for optimal center-of-mass
    - Sets knee angle to ideal ergonomic squat (~90-100°)
    - Orients spine upright (15-20° inclination instead of dangerous 70° bending)
    - Positions arms comfortably forward toward load
    Returns (17, 2) array of ghost landmarks.
    """
    pts, vis, _ = _parse_keypoints(worker_landmarks)

    # Base reference from worker ankles
    if vis[15] and vis[16]:
        ankle_l = pts[15].copy()
        ankle_r = pts[16].copy()
    elif vis[15]:
        ankle_l = pts[15].copy()
        ankle_r = pts[15].copy() + np.array([25.0, 0.0])
    elif vis[16]:
        ankle_r = pts[16].copy()
        ankle_l = pts[16].copy() - np.array([25.0, 0.0])
    else:
        ankle_l = np.array([300.0, 500.0])
        ankle_r = np.array([330.0, 500.0])

    # Apply offset
    ankle_l[0] += offset_x
    ankle_r[0] += offset_x

    # Calculate worker scale from height estimate
    ref_y_top = pts[5, 1] if vis[5] else (pts[0, 1] if vis[0] else ankle_l[1] - 300)
    worker_height = max(180.0, ankle_l[1] - ref_y_top)

    shin_len = worker_height * 0.26
    thigh_len = worker_height * 0.27
    torso_len = worker_height * 0.30
    arm_len = worker_height * 0.28

    # Facing direction: detect from worker hip vs ankle
    is_facing_left = (pts[5, 0] < pts[11, 0]) if (vis[5] and vis[11]) else True
    dir_sign = -1.0 if is_facing_left else 1.0

    # Ideal Squat Kinematics:
    # Knees forward by ~0.5 shin_len, hips back and down
    knee_l = np.array([ankle_l[0] + dir_sign * shin_len * 0.45, ankle_l[1] - shin_len * 0.88])
    knee_r = np.array([ankle_r[0] + dir_sign * shin_len * 0.45, ankle_r[1] - shin_len * 0.88])

    # Pelvis pushed back, lower down
    hip_l = np.array([knee_l[0] - dir_sign * thigh_len * 0.82, knee_l[1] - thigh_len * 0.55])
    hip_r = np.array([knee_r[0] - dir_sign * thigh_len * 0.82, knee_r[1] - thigh_len * 0.55])

    # Spine upright (only ~18° forward lean)
    lean_rad = math.radians(18.0)
    shoulder_l = np.array([
        hip_l[0] + dir_sign * torso_len * math.sin(lean_rad),
        hip_l[1] - torso_len * math.cos(lean_rad)
    ])
    shoulder_r = np.array([
        hip_r[0] + dir_sign * torso_len * math.sin(lean_rad),
        hip_r[1] - torso_len * math.cos(lean_rad)
    ])

    # Arms extending forward & down toward load
    elbow_l = np.array([shoulder_l[0] + dir_sign * arm_len * 0.5, shoulder_l[1] + arm_len * 0.5])
    wrist_l = np.array([elbow_l[0] + dir_sign * arm_len * 0.5, elbow_l[1] + arm_len * 0.4])

    elbow_r = np.array([shoulder_r[0] + dir_sign * arm_len * 0.5, shoulder_r[1] + arm_len * 0.5])
    wrist_r = np.array([elbow_r[0] + dir_sign * arm_len * 0.5, elbow_r[1] + arm_len * 0.4])

    # Head & Neck
    neck = 0.5 * (shoulder_l + shoulder_r)
    nose = np.array([neck[0] + dir_sign * 25.0, neck[1] - 45.0])
    eye_l = nose + np.array([dir_sign * 5.0, -8.0])
    eye_r = nose + np.array([dir_sign * 5.0, -8.0])
    ear_l = nose + np.array([-dir_sign * 15.0, -6.0])
    ear_r = nose + np.array([-dir_sign * 15.0, -6.0])

    ghost_kpts = np.zeros((17, 2), dtype=np.float32)
    ghost_kpts[0] = nose
    ghost_kpts[1] = eye_l
    ghost_kpts[2] = eye_r
    ghost_kpts[3] = ear_l
    ghost_kpts[4] = ear_r
    ghost_kpts[5] = shoulder_l
    ghost_kpts[6] = shoulder_r
    ghost_kpts[7] = elbow_l
    ghost_kpts[8] = elbow_r
    ghost_kpts[9] = wrist_l
    ghost_kpts[10] = wrist_r
    ghost_kpts[11] = hip_l
    ghost_kpts[12] = hip_r
    ghost_kpts[13] = knee_l
    ghost_kpts[14] = knee_r
    ghost_kpts[15] = ankle_l
    ghost_kpts[16] = ankle_r

    return ghost_kpts


def draw_ghost_avatar(
    frame: np.ndarray,
    ghost_landmarks_2d: Union[np.ndarray, List, Dict],
    color: Tuple[int, int, int] = COLOR_GHOST,
    alpha: float = 0.45,
    glow: bool = True,
    draw_label: bool = True,
) -> np.ndarray:
    """
    Renders the 'Ghost Avatar' (ideal ergonomic posture reference skeleton):
    - Translucent glowing neon green wireframe matching reference Image 2
    - Glow halo along ideal bones
    - Spherical glowing green joint nodes
    - Blended smoothly onto frame with alpha transparency
    """
    pts, vis, _ = _parse_keypoints(ghost_landmarks_2d)

    # Bounding box of ghost skeleton for efficient ROI blending
    valid_pts = pts[vis]
    if len(valid_pts) < 4:
        return frame

    h_img, w_img = frame.shape[:2]
    min_x = max(0, int(np.min(valid_pts[:, 0])) - 25)
    max_x = min(w_img, int(np.max(valid_pts[:, 0])) + 25)
    min_y = max(0, int(np.min(valid_pts[:, 1])) - 35)
    max_y = min(h_img, int(np.max(valid_pts[:, 1])) + 25)

    if max_x <= min_x or max_y <= min_y:
        return frame

    # Ghost bones (torso, arms, legs from neck/shoulders down)
    bones = [
        (5, 6), (11, 12), (5, 11), (6, 12), # Torso
        (5, 7), (7, 9),                     # Left Arm
        (6, 8), (8, 10),                    # Right Arm
        (11, 13), (13, 15),                 # Left Leg
        (12, 14), (14, 16),                 # Right Leg
    ]

    # Create ROI overlay
    roi = frame[min_y:max_y, min_x:max_x]
    overlay_roi = roi.copy()
    offset = np.array([min_x, min_y], dtype=np.float32)

    # 1. Draw glowing bones on overlay
    for idx_a, idx_b in bones:
        if vis[idx_a] and vis[idx_b]:
            p_a = pts[idx_a] - offset
            p_b = pts[idx_b] - offset
            pt_a = (int(round(p_a[0])), int(round(p_a[1])))
            pt_b = (int(round(p_b[0])), int(round(p_b[1])))

            # Outer glow
            if glow:
                cv2.line(overlay_roi, pt_a, pt_b, color, 8, cv2.LINE_AA)
            # Inner bright bone
            cv2.line(overlay_roi, pt_a, pt_b, (180, 255, 120), 3, cv2.LINE_AA)

    # 1b. Ghost cervical neck column (from mid-shoulder to neck base)
    if vis[5] and vis[6]:
        sh_m = (pts[5] + pts[6]) / 2.0
        n_top = sh_m + (pts[0] - sh_m) * 0.38 if vis[0] else np.array([sh_m[0], sh_m[1] - 30.0], dtype=np.float32)
        p_sh = sh_m - offset
        p_nt = n_top - offset
        pt_sh = (int(round(p_sh[0])), int(round(p_sh[1])))
        pt_nt = (int(round(p_nt[0])), int(round(p_nt[1])))
        if glow:
            cv2.line(overlay_roi, pt_sh, pt_nt, color, 8, cv2.LINE_AA)
        cv2.line(overlay_roi, pt_sh, pt_nt, (180, 255, 120), 3, cv2.LINE_AA)

    # 2. Draw glowing spherical joint nodes on overlay (cervical/shoulders down, omitting face)
    for i in range(5, 17):
        if vis[i]:
            p = pts[i] - offset
            center = (int(round(p[0])), int(round(p[1])))
            cv2.circle(overlay_roi, center, 8, color, -1, cv2.LINE_AA)
            cv2.circle(overlay_roi, center, 4, (220, 255, 200), -1, cv2.LINE_AA)

    # 3. Blend overlay onto frame ROI
    cv2.addWeighted(overlay_roi, alpha, roi, 1.0 - alpha, 0, roi)
    frame[min_y:max_y, min_x:max_x] = roi

    # 4. Optional 'IDEAL POSTURE' watermark pill
    if draw_label and vis[0]:
        head_pt = (int(round(pts[0, 0])), max(15, int(round(pts[0, 1])) - 35))
        draw_pill_label(
            frame,
            text="IDEAL POSTURE (BENCHMARK)",
            position=head_pt,
            bg_color=COLOR_DARK_BG,
            text_color=color,
            border_color=color,
            alpha=0.82,
            font_scale=0.38,
            font_thickness=1,
            padding=(6, 3),
            is_center=True,
        )

    return frame


def draw_risk_badge(
    frame: np.ndarray,
    x: int,
    y: int,
    risk_level: str,
    violation_msg: str = "",
    width: Optional[int] = None,
) -> Tuple[int, int, int, int]:
    """
    Renders an OSHA compliance risk badge pill with dynamic color-coding:
    - SAFE: Neon green
    - WARNING / LOW/MODERATE: Amber yellow
    - HIGH RISK: Vivid orange
    - CRITICAL RISK: Crimson red
    - Displays primary risk classification + secondary violation alert flag
    Returns bounding box (x, y, w, h).
    """
    risk_color = get_risk_color(risk_level)
    level_str = str(risk_level).strip().upper()

    font = cv2.FONT_HERSHEY_SIMPLEX
    primary_text = f"ERGONOMIC RISK: {level_str}"
    (w_main, h_main), base_main = get_text_size_clean(primary_text, font, 0.48, 1)

    has_violation = bool(violation_msg and violation_msg.strip())
    w_sub = 0
    h_sub = 0
    sub_text = ""
    if has_violation:
        sub_text = f"FLAG: {violation_msg.strip()}"
        (w_sub, h_sub), _ = get_text_size_clean(sub_text, font, 0.38, 1)

    pad_x = 12
    pad_y = 8
    badge_w = max(w_main, w_sub) + 2 * pad_x + 18
    if width is not None:
        badge_w = max(badge_w, width)

    badge_h = h_main + 2 * pad_y + (h_sub + 6 if has_violation else 0)

    h_img, w_img = frame.shape[:2]
    x1 = max(0, min(x, w_img - badge_w - 5))
    y1 = max(0, min(y, h_img - badge_h - 5))
    x2 = x1 + badge_w
    y2 = y1 + badge_h

    # 1. Dark translucent pill surface
    draw_translucent_rounded_rect(
        frame,
        (x1, y1),
        (x2, y2),
        bg_color=COLOR_DARK_BG,
        alpha=0.85,
        border_color=risk_color,
        border_thickness=1,
        radius=6,
    )

    # 2. Left solid indicator tag
    tag_w = 6
    cv2.rectangle(frame, (x1 + 2, y1 + 4), (x1 + tag_w, y2 - 4), risk_color, -1)

    # 3. Primary Risk Text
    text_x = x1 + tag_w + 10
    text_y = y1 + pad_y + h_main - 2
    put_text_clean(frame, primary_text, (text_x, text_y), font, 0.48, risk_color, 1, cv2.LINE_AA)

    # 4. Secondary Violation Text
    if has_violation:
        sub_y = text_y + h_sub + 6
        put_text_clean(frame, sub_text, (text_x, sub_y), font, 0.38, (210, 215, 220), 1, cv2.LINE_AA)

    return (x1, y1, badge_w, badge_h)
