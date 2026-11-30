"""
Ergonomics OSHA AR HUD - Angle Arcs & Volumetric Wedges
Renders smooth anti-aliased joint angle arcs, degree labels with dark pill backings,
and translucent angular back-angle wedges matching the reference AR HUD visualizer.
"""

from typing import Tuple, Optional, Union
import math
import numpy as np
import cv2

from visualizer.drawing_utils import (
    COLOR_CYAN,
    COLOR_WHITE,
    COLOR_DARK_BG,
    draw_translucent_rounded_rect,
    draw_pill_label,
)


def compute_angle_2d(vertex: Tuple[float, float], pt1: Tuple[float, float], pt2: Tuple[float, float]) -> float:
    """
    Computes interior angle at vertex in degrees between pt1 and pt2.
    """
    v = np.array(vertex, dtype=np.float64)
    v1 = np.array(pt1, dtype=np.float64) - v
    v2 = np.array(pt2, dtype=np.float64) - v

    norm1 = np.linalg.norm(v1)
    norm2 = np.linalg.norm(v2)
    if norm1 < 1e-6 or norm2 < 1e-6:
        return 0.0

    cosine = np.dot(v1, v2) / (norm1 * norm2)
    cosine = np.clip(cosine, -1.0, 1.0)
    return float(np.degrees(np.arccos(cosine)))


def draw_angle_arc(
    frame: np.ndarray,
    vertex: Tuple[Union[int, float], Union[int, float]],
    pt1: Tuple[Union[int, float], Union[int, float]],
    pt2: Tuple[Union[int, float], Union[int, float]],
    angle_deg: Optional[float] = None,
    label: str = "Angle",
    color: Tuple[int, int, int] = COLOR_CYAN,
    radius: int = 45,
    filled_wedge: bool = True,
    wedge_alpha: float = 0.25,
    show_label: bool = True,
    thickness: int = 2,
    show_concentric: bool = True,
) -> np.ndarray:
    """
    Renders a high-tech AR angle arc at a joint vertex between pt1 and pt2:
    - Smooth anti-aliased arc curve
    - Optional translucent filled wedge with alpha blending
    - Concentric secondary gauge curve
    - Antialiased angle text inside a dark pill box for high-contrast readability
    """
    vx, vy = float(vertex[0]), float(vertex[1])
    p1x, p1y = float(pt1[0]), float(pt1[1])
    p2x, p2y = float(pt2[0]), float(pt2[1])

    v1 = np.array([p1x - vx, p1y - vy], dtype=np.float64)
    v2 = np.array([p2x - vx, p2y - vy], dtype=np.float64)

    norm1 = np.linalg.norm(v1)
    norm2 = np.linalg.norm(v2)
    if norm1 < 2.0 or norm2 < 2.0:
        return frame

    # Angles in degrees relative to positive X-axis
    ang1 = math.degrees(math.atan2(v1[1], v1[0])) % 360.0
    ang2 = math.degrees(math.atan2(v2[1], v2[0])) % 360.0

    # Calculate shortest interior angular sweep
    diff = (ang2 - ang1) % 360.0
    if diff <= 180.0:
        sweep = diff
    else:
        sweep = diff - 360.0

    interior_angle = abs(sweep)
    if angle_deg is None:
        angle_deg = interior_angle

    # Arc point sampling (smooth curve)
    steps = max(16, int(interior_angle / 3.0))
    t_vals = np.linspace(0.0, 1.0, steps)
    thetas = np.radians(ang1 + t_vals * sweep)

    arc_x = vx + radius * np.cos(thetas)
    arc_y = vy + radius * np.sin(thetas)
    arc_pts = np.column_stack([arc_x, arc_y]).astype(np.int32)

    h_img, w_img = frame.shape[:2]

    # 1. Translucent filled wedge
    if filled_wedge and interior_angle > 2.0:
        poly_pts = np.vstack([[int(round(vx)), int(round(vy))], arc_pts])
        min_x = max(0, int(np.min(poly_pts[:, 0])))
        max_x = min(w_img, int(np.max(poly_pts[:, 0])) + 1)
        min_y = max(0, int(np.min(poly_pts[:, 1])))
        max_y = min(h_img, int(np.max(poly_pts[:, 1])) + 1)

        if max_x > min_x and max_y > min_y:
            roi = frame[min_y:max_y, min_x:max_x]
            overlay_roi = roi.copy()
            poly_local = poly_pts - np.array([min_x, min_y])
            cv2.fillPoly(overlay_roi, [poly_local], color)
            cv2.addWeighted(overlay_roi, wedge_alpha, roi, 1.0 - wedge_alpha, 0, roi)
            frame[min_y:max_y, min_x:max_x] = roi

    # 2. Main arc curve
    cv2.polylines(frame, [arc_pts], isClosed=False, color=color, thickness=thickness, lineType=cv2.LINE_AA)

    # 3. Radial tick lines from vertex to arc extremities
    v_int = (int(round(vx)), int(round(vy)))
    p_start = (int(round(arc_pts[0][0])), int(round(arc_pts[0][1])))
    p_end = (int(round(arc_pts[-1][0])), int(round(arc_pts[-1][1])))
    cv2.line(frame, v_int, p_start, color, 1, cv2.LINE_AA)
    cv2.line(frame, v_int, p_end, color, 1, cv2.LINE_AA)

    # 4. Secondary concentric faint arc (Futuristic HUD detail)
    if show_concentric and radius >= 30:
        r_outer = radius + 6
        arc_outer_x = vx + r_outer * np.cos(thetas)
        arc_outer_y = vy + r_outer * np.sin(thetas)
        arc_outer_pts = np.column_stack([arc_outer_x, arc_outer_y]).astype(np.int32)
        # Draw dotted / thin secondary arc
        cv2.polylines(frame, [arc_outer_pts], isClosed=False, color=color, thickness=1, lineType=cv2.LINE_AA)

    # 5. Crisp antialiased label with pill backing
    if show_label:
        mid_theta = math.radians(ang1 + 0.5 * sweep)
        label_dist = radius + 22
        lbl_x = int(round(vx + label_dist * math.cos(mid_theta)))
        lbl_y = int(round(vy + label_dist * math.sin(mid_theta)))

        angle_str = f"{int(round(angle_deg))}°"
        display_text = f"{label}: {angle_str}" if label else angle_str

        draw_pill_label(
            frame,
            text=display_text,
            position=(lbl_x, lbl_y),
            bg_color=COLOR_DARK_BG,
            text_color=COLOR_WHITE,
            border_color=color,
            alpha=0.85,
            font_scale=0.45,
            font_thickness=1,
            is_center=True,
        )

    return frame


def draw_back_wedge(
    frame: np.ndarray,
    hip: Tuple[Union[int, float], Union[int, float]],
    shoulder: Tuple[Union[int, float], Union[int, float]],
    angle_deg: float,
    color: Tuple[int, int, int] = (0, 255, 200),
    alpha: float = 0.35,
    label: str = "Back Angle",
) -> np.ndarray:
    """
    Recreates the iconic translucent polygon wedge shown in reference Image 2 ('Back Angle: 125°'):
    - Volumetric translucent glass polygon covering the back posture plane
    - Neon boundary glow contour
    - Angular inclination arc at the pelvis / hip
    - High-contrast HUD pill label displaying 'Back Angle: {angle_deg}°'
    """
    h_pt = np.array([float(hip[0]), float(hip[1])], dtype=np.float64)
    s_pt = np.array([float(shoulder[0]), float(shoulder[1])], dtype=np.float64)

    torso_vec = s_pt - h_pt
    torso_len = np.linalg.norm(torso_vec)
    if torso_len < 10.0:
        return frame

    u_torso = torso_vec / torso_len

    # Normal perpendicular to torso vector pointing backwards
    # In image coords (y down), if worker bends left (u_torso[0] < 0), back is to right (+X).
    normal = np.array([-u_torso[1], u_torso[0]], dtype=np.float64)
    if u_torso[0] < -0.05 and normal[0] < 0:
        normal = -normal
    elif u_torso[0] > 0.05 and normal[0] > 0:
        normal = -normal

    # Wedge geometry dimensions
    depth = max(55.0, torso_len * 0.58)
    top_ext = torso_len * 0.22
    bot_ext = torso_len * 0.06

    # 4-point polygon forming the back wedge plane
    p0 = h_pt - bot_ext * u_torso
    p1 = s_pt + top_ext * u_torso
    p2 = s_pt + top_ext * u_torso + depth * normal
    p3 = h_pt + (depth * 0.75) * normal

    wedge_pts = np.array([p0, p1, p2, p3], dtype=np.int32)
    h_img, w_img = frame.shape[:2]

    min_x = max(0, int(np.min(wedge_pts[:, 0])))
    max_x = min(w_img, int(np.max(wedge_pts[:, 0])) + 1)
    min_y = max(0, int(np.min(wedge_pts[:, 1])))
    max_y = min(h_img, int(np.max(wedge_pts[:, 1])) + 1)

    # 1. Alpha-blended translucent filled polygon
    if max_x > min_x and max_y > min_y:
        roi = frame[min_y:max_y, min_x:max_x]
        overlay_roi = roi.copy()
        local_pts = wedge_pts - np.array([min_x, min_y])
        cv2.fillPoly(overlay_roi, [local_pts], color)
        cv2.addWeighted(overlay_roi, alpha, roi, 1.0 - alpha, 0, roi)
        frame[min_y:max_y, min_x:max_x] = roi

    # 2. Glowing outer boundary stroke
    cv2.polylines(frame, [wedge_pts], isClosed=True, color=color, thickness=2, lineType=cv2.LINE_AA)

    # 3. Angle arc at hip relative to vertical axis (OSHA trunk inclination reference)
    v_up = np.array([0.0, -1.0]) * 55.0
    pt_vert = (int(round(h_pt[0] + v_up[0])), int(round(h_pt[1] + v_up[1])))
    pt_torso = (int(round(h_pt[0] + u_torso[0] * 55.0)), int(round(h_pt[1] + u_torso[1] * 55.0)))

    draw_angle_arc(
        frame,
        vertex=(int(round(h_pt[0])), int(round(h_pt[1]))),
        pt1=pt_vert,
        pt2=pt_torso,
        angle_deg=angle_deg,
        label="",
        color=color,
        radius=40,
        filled_wedge=False,
        show_label=False,
        thickness=2,
    )

    # 4. Text label pill positioned gracefully along the wedge upper flank
    mid_back = 0.5 * (p1 + p2)
    lbl_pos = (int(round(mid_back[0])), int(round(mid_back[1])))
    text_content = f"{label}: {int(round(angle_deg))}°"

    draw_pill_label(
        frame,
        text=text_content,
        position=lbl_pos,
        bg_color=COLOR_DARK_BG,
        text_color=COLOR_WHITE,
        border_color=color,
        alpha=0.88,
        font_scale=0.5,
        font_thickness=1,
        padding=(10, 5),
        is_center=True,
    )

    return frame
