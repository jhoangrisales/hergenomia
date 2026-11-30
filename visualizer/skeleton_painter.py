"""
Ergonomics OSHA AR HUD - Neon Skeleton Painter & Spine Curvature Engine
Renders multi-colored glowing bones, concentric neon joint nodes, cyber finger rays,
and dense stress-gradient spinal curvature matching the reference AR visualizer.
"""

from typing import List, Tuple, Dict, Optional, Union
import math
import numpy as np
import cv2

from visualizer.drawing_utils import (
    COLOR_SAFE,
    COLOR_WARNING,
    COLOR_HIGH_RISK,
    COLOR_CRITICAL,
    COLOR_CYAN,
    COLOR_MAGENTA,
    COLOR_WHITE,
    COLOR_DARK_BG,
    draw_concentric_joint,
    get_spine_gradient_color,
    draw_pill_label,
)

# Standard COCO-17 Keypoint Names
COCO_NAMES = [
    "nose", "left_eye", "right_eye", "left_ear", "right_ear",
    "left_shoulder", "right_shoulder",
    "left_elbow", "right_elbow",
    "left_wrist", "right_wrist",
    "left_hip", "right_hip",
    "left_knee", "right_knee",
    "left_ankle", "right_ankle",
]

# Articulated Hand Bone Segments (21 MediaPipe Landmarks, 24 Bones)
HAND_BONES: List[Tuple[int, int]] = [
    # Thumb (1-4)
    (0, 1), (1, 2), (2, 3), (3, 4),
    # Index finger (5-8)
    (0, 5), (5, 6), (6, 7), (7, 8),
    # Middle finger (9-12)
    (0, 9), (9, 10), (10, 11), (11, 12),
    # Ring finger (13-16)
    (0, 13), (13, 14), (14, 15), (15, 16),
    # Pinky finger (17-20)
    (0, 17), (17, 18), (18, 19), (19, 20),
    # Transverse Metacarpal Palm Arch (knuckle bridge)
    (1, 5), (5, 9), (9, 13), (13, 17),
]


def synthesize_hand_21(
    wrist: Union[np.ndarray, Tuple[float, float]],
    elbow: Union[np.ndarray, Tuple[float, float]],
    is_left: bool = True,
    scale: float = 1.0,
) -> np.ndarray:
    """
    Synthesizes a realistic 21-landmark articulated hand (matching MediaPipe Hand topology)
    anchored to the wrist and oriented along the forearm direction vector.
    Calculates natural anatomical joint spacing, finger curls, and knuckle arch.
    """
    w = np.array(wrist[:2], dtype=np.float32)
    e = np.array(elbow[:2], dtype=np.float32)
    arm_vec = w - e
    arm_len = float(np.linalg.norm(arm_vec))

    if arm_len < 5.0:
        arm_len = 45.0
        u = np.array([0.0, 1.0], dtype=np.float32)
    else:
        u = arm_vec / arm_len

    # Normal vector perpendicular to forearm
    n = np.array([-u[1], u[0]], dtype=np.float32)
    thumb_side = n if is_left else -n

    hand_len = min(68.0, max(28.0, arm_len * 0.42)) * scale
    palm_width = hand_len * 0.46

    kpts = np.zeros((21, 2), dtype=np.float32)
    kpts[0] = w  # Landmark 0: Wrist

    # Finger configurations: (lateral_offset, length_mult, angle_offset_deg)
    finger_configs = [
        # Thumb: indices 1, 2, 3, 4
        (0.62, 0.68, 36.0),
        # Index: 5, 6, 7, 8
        (0.30, 0.90, 12.0),
        # Middle: 9, 10, 11, 12
        (0.00, 1.00, 0.0),
        # Ring: 13, 14, 15, 16
        (-0.28, 0.92, -10.0),
        # Pinky: 17, 18, 19, 20
        (-0.55, 0.74, -22.0),
    ]

    for f_idx, (lat_off, len_mult, ang_deg) in enumerate(finger_configs):
        base_idx = 1 + f_idx * 4
        # MCP joint position (knuckle base)
        mcp_pos = w + u * (hand_len * 0.40) + thumb_side * (lat_off * palm_width)
        kpts[base_idx] = mcp_pos

        # Phalanges: PIP, DIP, TIP with ergonomic curling
        seg_len = (hand_len * 0.60 * len_mult) / 3.0
        p_curr = mcp_pos.copy()
        for s in range(1, 4):
            curl_deg = (ang_deg * 0.75 + s * 4.5) if is_left else (-ang_deg * 0.75 - s * 4.5)
            curl_rad = math.radians(curl_deg)
            cos_c, sin_c = math.cos(curl_rad), math.sin(curl_rad)
            seg_dir = u * cos_c + thumb_side * sin_c
            seg_norm = np.linalg.norm(seg_dir)
            if seg_norm > 1e-4:
                seg_dir = seg_dir / seg_norm
            p_curr = p_curr + seg_dir * seg_len
            kpts[base_idx + s] = p_curr

    return kpts


def draw_articulated_hand(
    frame: np.ndarray,
    hand_kpts_21: np.ndarray,
    hand_color: Tuple[int, int, int] = (0, 220, 255),
    node_scale: float = 1.0,
) -> None:
    """
    Renders a complete 21-landmark articulated hand skeleton with:
    - Glowing multi-joint bone tubes (thumb, index, middle, ring, pinky, and palm arch)
    - Concentric glowing neon joint nodes at every knuckle and joint:
      * Wrist (0)
      * MCP Knuckles (1, 5, 9, 13, 17)
      * PIP Knuckles (2, 6, 10, 14, 18)
      * DIP Knuckles (3, 7, 11, 15, 19)
      * Fingertips (4, 8, 12, 16, 20)
    """
    if hand_kpts_21 is None or len(hand_kpts_21) < 21:
        return

    h_img, w_img = frame.shape[:2]

    # Convert coordinates and filter valid points
    pts = []
    for i in range(21):
        x, y = float(hand_kpts_21[i, 0]), float(hand_kpts_21[i, 1])
        if np.isnan(x) or np.isnan(y) or x <= 0 or y <= 0 or x >= w_img or y >= h_img:
            pts.append(None)
        else:
            pts.append((int(round(x)), int(round(y))))

    # 1. Render Hand Bone Segments (Dual-layer glow: outer colored halo + specular core)
    bone_thick_outer = max(2, int(round(3 * node_scale)))
    for idx_a, idx_b in HAND_BONES:
        pt_a = pts[idx_a]
        pt_b = pts[idx_b]
        if pt_a is not None and pt_b is not None:
            # Outer glow tube
            cv2.line(frame, pt_a, pt_b, hand_color, bone_thick_outer, cv2.LINE_AA)
            # Inner bright specular line
            cv2.line(frame, pt_a, pt_b, COLOR_WHITE, 1, cv2.LINE_AA)

    # 2. Render Knuckle & Joint Nodes (Concentric neon glow with hierarchical sizing)
    mcp_indices = {1, 5, 9, 13, 17}
    pip_indices = {2, 6, 10, 14, 18}
    dip_indices = {3, 7, 11, 15, 19}
    tip_indices = {4, 8, 12, 16, 20}

    for i in range(21):
        pt = pts[i]
        if pt is None:
            continue

        if i == 0:
            # Wrist joint
            draw_concentric_joint(
                frame,
                center=pt,
                outer_radius=max(4, int(round(6 * node_scale))),
                inner_radius=max(2, int(round(2 * node_scale))),
                outer_color=hand_color,
                inner_color=COLOR_WHITE,
                glow=True,
            )
        elif i in mcp_indices:
            # MCP knuckle (base knuckle)
            draw_concentric_joint(
                frame,
                center=pt,
                outer_radius=max(3, int(round(5 * node_scale))),
                inner_radius=max(1, int(round(2 * node_scale))),
                outer_color=hand_color,
                inner_color=COLOR_WHITE,
                glow=True,
            )
        elif i in pip_indices:
            # PIP knuckle (middle knuckle)
            draw_concentric_joint(
                frame,
                center=pt,
                outer_radius=max(3, int(round(4 * node_scale))),
                inner_radius=max(1, int(round(1 * node_scale))),
                outer_color=hand_color,
                inner_color=COLOR_WHITE,
                glow=True,
            )
        elif i in dip_indices:
            # DIP knuckle (distal knuckle)
            draw_concentric_joint(
                frame,
                center=pt,
                outer_radius=max(2, int(round(3 * node_scale))),
                inner_radius=1,
                outer_color=hand_color,
                inner_color=COLOR_WHITE,
                glow=False,
            )
        elif i in tip_indices:
            # Fingertip node (specular glow dot)
            r_outer = max(2, int(round(3 * node_scale)))
            cv2.circle(frame, pt, r_outer, hand_color, -1, cv2.LINE_AA)
            cv2.circle(frame, pt, 1, COLOR_WHITE, -1, cv2.LINE_AA)


def _parse_keypoints(
    landmarks_2d: Union[np.ndarray, List, Dict],
    visibility: Optional[Union[np.ndarray, List]] = None,
    conf_thresh: float = 0.25,
) -> Tuple[np.ndarray, np.ndarray, Dict[str, np.ndarray]]:
    """
    Normalizes arbitrary keypoint formats into:
    - pts: np.ndarray (17, 2)
    - vis: np.ndarray (17,) bool
    - extra_points: dict of any additional keypoints (e.g. hands, feet)
    """
    pts = np.zeros((17, 2), dtype=np.float32)
    vis = np.zeros(17, dtype=bool)
    extra_points = {}

    if isinstance(landmarks_2d, dict):
        for i, name in enumerate(COCO_NAMES):
            if name in landmarks_2d:
                coord = landmarks_2d[name]
                pts[i] = [float(coord[0]), float(coord[1])]
                vis[i] = True if (len(coord) < 3 or coord[2] >= conf_thresh) else False
            elif i in landmarks_2d:
                coord = landmarks_2d[i]
                pts[i] = [float(coord[0]), float(coord[1])]
                vis[i] = True if (len(coord) < 3 or coord[2] >= conf_thresh) else False

        # Gather any extra landmarks (hands/feet)
        for k, v in landmarks_2d.items():
            if k not in COCO_NAMES and k not in range(17):
                extra_points[k] = np.array(v[:2], dtype=np.float32)

    elif isinstance(landmarks_2d, (np.ndarray, list)):
        arr = np.array(landmarks_2d, dtype=np.float32)
        n_pts = min(17, len(arr))
        for i in range(n_pts):
            pts[i] = arr[i, :2]
            if arr.shape[1] >= 3:
                vis[i] = bool(arr[i, 2] >= conf_thresh and (pts[i, 0] > 0 or pts[i, 1] > 0))
            else:
                vis[i] = bool(pts[i, 0] > 0 or pts[i, 1] > 0)

        if len(arr) > 17:
            for extra_idx in range(17, len(arr)):
                extra_points[extra_idx] = arr[extra_idx, :2]

    # Override visibility if explicitly provided
    if visibility is not None:
        vis_arr = np.array(visibility)
        for i in range(min(17, len(vis_arr))):
            vis[i] = bool(vis_arr[i] > conf_thresh)

    return pts, vis, extra_points


def draw_skeleton(
    frame: np.ndarray,
    landmarks_2d: Union[np.ndarray, List, Dict],
    visibility: Optional[Union[np.ndarray, List]] = None,
    risk_color: Tuple[int, int, int] = COLOR_SAFE,
    draw_hands: bool = True,
    draw_face: bool = False,
    node_scale: float = 1.0,
    detected_hands: Optional[Dict[str, np.ndarray]] = None,
) -> np.ndarray:
    """
    Renders high-fidelity AR skeleton matching reference visualizers:
    - Multi-colored cyber bones (cyan legs, magenta/orange arms, dynamic risk-colored spine)
    - Glowing concentric circular joint nodes from cervical/shoulders down (no intrusive facial dots)
    - Fully articulated 21-landmark hand skeletons with all knuckle joints and bones
    """
    pts, vis, extra_pts = _parse_keypoints(landmarks_2d, visibility)

    # Bone Definitions: (idx_a, idx_b, default_color, thickness)
    bones = [
        # Spine & Torso (dynamic risk color)
        (5, 6, risk_color, 4),    # Shoulders
        (11, 12, risk_color, 4),  # Hips
        (5, 11, risk_color, 5),   # Left Torso / Spine
        (6, 12, risk_color, 5),   # Right Torso / Spine

        # Left Arm (Electric Magenta / Neon Violet)
        (5, 7, (255, 0, 210), 4),
        (7, 9, (255, 50, 230), 4),

        # Right Arm (Vivid Neon Orange)
        (6, 8, (0, 150, 255), 4),
        (8, 10, (0, 185, 255), 4),

        # Left Leg (Cyber Cyan)
        (11, 13, COLOR_CYAN, 5),
        (13, 15, (255, 240, 50), 4),

        # Right Leg (Neon Aqua / Greenish Cyan)
        (12, 14, (255, 200, 30), 5),
        (14, 16, COLOR_CYAN, 4),
    ]

    # Facial contour / Head (only rendered if explicitly requested)
    if draw_face:
        bones.extend([
            (0, 1, (240, 240, 240), 2),
            (0, 2, (240, 240, 240), 2),
            (1, 3, (240, 240, 240), 2),
            (2, 4, (240, 240, 240), 2),
        ])

    # 1. Render Bone Tubes (Dual-layer glow: outer colored halo + bright inner core)
    for idx_a, idx_b, bone_color, thick in bones:
        if vis[idx_a] and vis[idx_b]:
            pt_a = (int(round(pts[idx_a, 0])), int(round(pts[idx_a, 1])))
            pt_b = (int(round(pts[idx_b, 0])), int(round(pts[idx_b, 1])))

            # Outer glow tube
            cv2.line(frame, pt_a, pt_b, bone_color, thick + 3, cv2.LINE_AA)
            # Inner bright specular line
            cv2.line(frame, pt_a, pt_b, COLOR_WHITE, max(1, thick - 2), cv2.LINE_AA)

    # 1b. Clean ergonomic cervical vertebra column (from mid-shoulder up to neck base / C7)
    if vis[5] and vis[6]:
        sh_mid = (pts[5] + pts[6]) / 2.0
        if vis[0]:
            # Vector pointing towards head direction, stopping cleanly at cervical/neck base
            head_dir = pts[0] - sh_mid
            neck_top = sh_mid + head_dir * 0.38
        else:
            neck_top = np.array([sh_mid[0], sh_mid[1] - 32.0], dtype=np.float32)

        pt_sh = (int(round(sh_mid[0])), int(round(sh_mid[1])))
        pt_neck = (int(round(neck_top[0])), int(round(neck_top[1])))

        # Draw cervical neck link
        cv2.line(frame, pt_sh, pt_neck, risk_color, 6, cv2.LINE_AA)
        cv2.line(frame, pt_sh, pt_neck, COLOR_WHITE, 2, cv2.LINE_AA)

        # Draw cervical base joint (C7 vertebra anchor at base of neck)
        draw_concentric_joint(
            frame,
            center=pt_neck,
            outer_radius=int(round(6 * node_scale)),
            inner_radius=int(round(3 * node_scale)),
            outer_color=(0, 255, 200),
            inner_color=COLOR_WHITE,
            glow=True,
        )

    # 2. Render Articulated Hand Skeletons (All 21 joints, knuckles, and bones)
    if draw_hands:
        hand_configs = [
            ("left", 7, 9, (255, 0, 210), True),    # Left arm: elbow (7), wrist (9)
            ("right", 8, 10, (0, 185, 255), False), # Right arm: elbow (8), wrist (10)
        ]
        for hand_side, elbow_idx, wrist_idx, hand_color, is_left in hand_configs:
            hand_kpts = None
            # Check if live detected hand landmarks were provided
            if detected_hands and hand_side in detected_hands and detected_hands[hand_side] is not None:
                cand = np.array(detected_hands[hand_side], dtype=np.float32)
                if cand.ndim == 2 and cand.shape[0] == 21:
                    hand_kpts = cand

            # Fallback to high-fidelity anatomical synthesis anchored to wrist and elbow
            if hand_kpts is None and vis[wrist_idx] and vis[elbow_idx]:
                hand_kpts = synthesize_hand_21(
                    wrist=pts[wrist_idx],
                    elbow=pts[elbow_idx],
                    is_left=is_left,
                    scale=node_scale,
                )

            if hand_kpts is not None:
                draw_articulated_hand(
                    frame=frame,
                    hand_kpts_21=hand_kpts,
                    hand_color=hand_color,
                    node_scale=node_scale,
                )

    # 3. Render Concentric Joint Nodes
    # Specific joint color thematic mapping
    joint_colors = {
        0: COLOR_CYAN,
        1: (240, 240, 240), 2: (240, 240, 240),
        3: (255, 0, 200), 4: (255, 0, 200),
        5: (255, 0, 200), 6: (0, 185, 255),  # Shoulders
        7: (255, 50, 220), 8: (0, 185, 255),  # Elbows
        9: (255, 0, 200), 10: (0, 200, 255), # Wrists
        11: risk_color, 12: risk_color,       # Hips (L5/S1 anchor)
        13: COLOR_CYAN, 14: COLOR_CYAN,       # Knees
        15: (255, 0, 200), 16: (255, 0, 200),# Ankles
    }

    outer_r = int(round(7 * node_scale))
    inner_r = int(round(3 * node_scale))

    # Omit facial points (0..4: nose, eyes, ears) by default as requested: from head/neck down
    start_joint_idx = 0 if draw_face else 5
    for i in range(start_joint_idx, 17):
        if vis[i]:
            j_color = joint_colors.get(i, COLOR_CYAN)
            center = (int(round(pts[i, 0])), int(round(pts[i, 1])))
            draw_concentric_joint(
                frame,
                center=center,
                outer_radius=outer_r,
                inner_radius=inner_r,
                outer_color=j_color,
                inner_color=COLOR_WHITE,
                glow=True,
            )

    return frame


def draw_spine_curve(
    frame: np.ndarray,
    spine_points_with_stress: Union[List, np.ndarray, Dict],
    accent_label: Optional[str] = "Thoracic Curve",
    show_accent_curve: bool = True,
) -> np.ndarray:
    """
    Renders dense spinal curvature with stress-gradient vertebrae dots:
    - Cyan -> Lime -> Orange -> Crimson gradient along the spine curve
    - Specular glowing vertebrae nodes
    - Smooth curved accent spine line (as seen in Image 1 and 3)
    """
    pts_list: List[Tuple[float, float, float]] = []

    # Handle dictionary input: hip, shoulder, [optional stress / trunk_angle]
    if isinstance(spine_points_with_stress, dict):
        hip = np.array(spine_points_with_stress.get("hip", (100, 250)), dtype=float)
        shoulder = np.array(spine_points_with_stress.get("shoulder", (80, 120)), dtype=float)
        base_stress = float(spine_points_with_stress.get("stress", 0.65))

        # Interpolate a physiological S-curve / thoracic arc between hip and shoulder
        num_vertebrae = 24
        vec = shoulder - hip
        length = np.linalg.norm(vec)
        if length > 5.0:
            u_vec = vec / length
            n_vec = np.array([-u_vec[1], u_vec[0]])
            if u_vec[0] < -0.05 and n_vec[0] < 0:
                n_vec = -n_vec
            elif u_vec[0] > 0.05 and n_vec[0] > 0:
                n_vec = -n_vec

            for i in range(num_vertebrae):
                t = i / (num_vertebrae - 1)
                # Parabolic deflection for spine curvature
                deflection = math.sin(t * math.pi) * (length * 0.16)
                pos = hip + t * vec + deflection * n_vec
                # Stress gradient: higher stress near lumbar L5/S1 (t ~ 0.1-0.3)
                lumbar_factor = math.exp(-((t - 0.25) ** 2) / 0.08)
                stress_val = min(1.0, base_stress * (0.6 + 0.5 * lumbar_factor))
                pts_list.append((float(pos[0]), float(pos[1]), stress_val))

    elif isinstance(spine_points_with_stress, (list, np.ndarray)):
        arr = np.array(spine_points_with_stress, dtype=float)
        if arr.ndim == 2:
            n_pts = len(arr)
            for i in range(n_pts):
                x = float(arr[i, 0])
                y = float(arr[i, 1])
                if arr.shape[1] >= 3:
                    s = float(arr[i, 2])
                else:
                    # Default stress gradient from neck to lumbar
                    s = min(1.0, 0.2 + 0.8 * (1.0 - i / max(1, n_pts - 1)))
                pts_list.append((x, y, s))

    if not pts_list:
        return frame

    # 1. Draw Dense Gradient Vertebrae Nodes
    curve_coords = []
    for x, y, stress in pts_list:
        cx, cy = int(round(x)), int(round(y))
        curve_coords.append((cx, cy))
        color = get_spine_gradient_color(stress)

        # Concentric glowing vertebrae dot
        cv2.circle(frame, (cx, cy), 5, color, -1, cv2.LINE_AA)
        cv2.circle(frame, (cx, cy), 2, COLOR_WHITE, -1, cv2.LINE_AA)

    # 2. Draw Smooth Accent Spline Line along Spine
    if show_accent_curve and len(curve_coords) >= 4:
        pts_poly = np.array(curve_coords, dtype=np.int32)
        # Smooth line connecting vertebrae
        cv2.polylines(frame, [pts_poly], isClosed=False, color=(0, 245, 255), thickness=1, lineType=cv2.LINE_AA)

        # Arched upper curvature guide (yellow/lime arc above spine as in Image 1 & 3)
        mid_idx = len(curve_coords) // 2
        mid_pt = curve_coords[mid_idx]

        if accent_label:
            lbl_pos = (mid_pt[0], max(20, mid_pt[1] - 25))
            draw_pill_label(
                frame,
                text=accent_label,
                position=lbl_pos,
                bg_color=COLOR_DARK_BG,
                text_color=COLOR_WHITE,
                border_color=(0, 240, 255),
                alpha=0.85,
                font_scale=0.42,
                font_thickness=1,
                padding=(8, 4),
                is_center=True,
            )

    return frame
