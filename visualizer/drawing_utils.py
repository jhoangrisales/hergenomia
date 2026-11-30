"""
Ergonomics OSHA AR HUD - Drawing Utilities
High-performance OpenCV primitives for AR HUD rendering, color gradients, and anti-aliased graphics.
"""

from typing import Tuple, Optional, Union
import math
import numpy as np
import cv2

# Standard Cyber / AR Color Palette (BGR format)
COLOR_SAFE = (80, 240, 60)         # Neon Green
COLOR_WARNING = (0, 220, 255)       # Amber Yellow
COLOR_HIGH_RISK = (0, 140, 255)     # Vivid Orange
COLOR_CRITICAL = (40, 40, 255)      # Crimson Red
COLOR_CYAN = (255, 220, 0)          # Cyber Cyan
COLOR_MAGENTA = (255, 0, 200)       # Electric Magenta
COLOR_GHOST = (120, 255, 0)         # Translucent Ideal Green
COLOR_WHITE = (255, 255, 255)       # Pure White
COLOR_DARK_BG = (16, 20, 28)        # Translucent Cyber Slate
COLOR_GRID = (80, 95, 110)          # Muted HUD Grid Grey


def get_risk_color(risk_level: Union[str, int, float]) -> Tuple[int, int, int]:
    """
    Maps an ergonomic risk level string or score to its corresponding BGR color.
    """
    if isinstance(risk_level, (int, float)):
        # REBA-style score: 1-3 Safe, 4-7 Warning, 8-10 High, 11+ Critical
        if risk_level <= 3:
            return COLOR_SAFE
        elif risk_level <= 7:
            return COLOR_WARNING
        elif risk_level <= 10:
            return COLOR_HIGH_RISK
        else:
            return COLOR_CRITICAL

    level = str(risk_level).strip().upper()
    if any(k in level for k in ["CRITICAL", "VERY HIGH", "DANGER"]):
        return COLOR_CRITICAL
    elif any(k in level for k in ["HIGH", "SEVERE"]):
        return COLOR_HIGH_RISK
    elif any(k in level for k in ["WARN", "MODERATE", "MEDIUM", "LOW/MODERATE"]):
        return COLOR_WARNING
    else:
        return COLOR_SAFE


def interpolate_color(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    """
    Linearly interpolates between two BGR colors. t in [0.0, 1.0].
    """
    t = max(0.0, min(1.0, float(t)))
    b = int(c1[0] + (c2[0] - c1[0]) * t)
    g = int(c1[1] + (c2[1] - c1[1]) * t)
    r = int(c1[2] + (c2[2] - c1[2]) * t)
    return (b, g, r)


def get_spine_gradient_color(stress: float) -> Tuple[int, int, int]:
    """
    Multi-stop gradient for spinal stress:
    0.0 -> Cyan (rest)
    0.33 -> Lime Green (nominal)
    0.66 -> Yellow/Orange (elevated torque)
    1.0 -> Crimson Red (injury threshold)
    """
    stress = max(0.0, min(1.0, float(stress)))
    if stress < 0.33:
        t = stress / 0.33
        return interpolate_color(COLOR_CYAN, COLOR_SAFE, t)
    elif stress < 0.66:
        t = (stress - 0.33) / 0.33
        return interpolate_color(COLOR_SAFE, COLOR_WARNING, t)
    else:
        t = (stress - 0.66) / 0.34
        return interpolate_color(COLOR_WARNING, COLOR_CRITICAL, t)


def get_text_size_clean(
    text: str,
    font_face: int = cv2.FONT_HERSHEY_SIMPLEX,
    font_scale: float = 0.45,
    font_thickness: int = 1,
) -> Tuple[Tuple[int, int], int]:
    """
    Computes text size accurately, handling the unicode degree symbol '°' cleanly.
    """
    if "°" not in text:
        return cv2.getTextSize(text, font_face, font_scale, font_thickness)

    parts = text.split("°")
    total_w = 0
    max_h = 0
    max_b = 0
    deg_r = max(2, int(round(2.0 * font_scale / 0.45)))
    deg_w = 2 * deg_r + 4

    for i, p in enumerate(parts):
        if p:
            (w, h), b = cv2.getTextSize(p, font_face, font_scale, font_thickness)
            total_w += w
            max_h = max(max_h, h)
            max_b = max(max_b, b)
        if i < len(parts) - 1:
            total_w += deg_w

    return (total_w, max_h), max_b


def put_text_clean(
    frame: np.ndarray,
    text: str,
    org: Tuple[int, int],
    font_face: int = cv2.FONT_HERSHEY_SIMPLEX,
    font_scale: float = 0.45,
    color: Tuple[int, int, int] = COLOR_WHITE,
    font_thickness: int = 1,
    line_type: int = cv2.LINE_AA,
) -> None:
    """
    Renders text with anti-aliasing and native degree symbol '°' support in OpenCV.
    """
    if "°" not in text:
        cv2.putText(frame, text, org, font_face, font_scale, color, font_thickness, line_type)
        return

    parts = text.split("°")
    cur_x, cur_y = int(org[0]), int(org[1])
    deg_r = max(2, int(round(2.0 * font_scale / 0.45)))
    deg_w = 2 * deg_r + 4

    for i, p in enumerate(parts):
        if p:
            (w, h), _ = cv2.getTextSize(p, font_face, font_scale, font_thickness)
            cv2.putText(frame, p, (cur_x, cur_y), font_face, font_scale, color, font_thickness, line_type)
            cur_x += w
        if i < len(parts) - 1:
            cy = cur_y - int(round(11 * font_scale / 0.45))
            cx = cur_x + deg_r + 1
            cv2.circle(frame, (cx, cy), deg_r, color, font_thickness, line_type)
            cur_x += deg_w


def draw_rounded_rect(
    img: np.ndarray,
    pt1: Tuple[int, int],
    pt2: Tuple[int, int],
    color: Tuple[int, int, int],
    thickness: int = -1,
    radius: int = 8,
    line_type: int = cv2.LINE_AA,
) -> None:
    """
    Draws a smooth rounded rectangle on an image.
    If thickness == -1, the shape is solid filled.
    """
    x1, y1 = int(min(pt1[0], pt2[0])), int(min(pt1[1], pt2[1]))
    x2, y2 = int(max(pt1[0], pt2[0])), int(max(pt1[1], pt2[1]))

    w = x2 - x1
    h = y2 - y1
    if w <= 0 or h <= 0:
        return

    r = min(radius, w // 2, h // 2)
    if r <= 1:
        cv2.rectangle(img, (x1, y1), (x2, y2), color, thickness, line_type)
        return

    if thickness == -1:
        # Filled rounded rectangle: 2 rectangles + 4 corner circles
        cv2.rectangle(img, (x1 + r, y1), (x2 - r, y2), color, -1)
        cv2.rectangle(img, (x1, y1 + r), (x2, y2 - r), color, -1)
        cv2.circle(img, (x1 + r, y1 + r), r, color, -1, line_type)
        cv2.circle(img, (x2 - r, y1 + r), r, color, -1, line_type)
        cv2.circle(img, (x1 + r, y2 - r), r, color, -1, line_type)
        cv2.circle(img, (x2 - r, y2 - r), r, color, -1, line_type)
    else:
        # Outlined rounded rectangle
        cv2.line(img, (x1 + r, y1), (x2 - r, y1), color, thickness, line_type)
        cv2.line(img, (x1 + r, y2), (x2 - r, y2), color, thickness, line_type)
        cv2.line(img, (x1, y1 + r), (x1, y2 - r), color, thickness, line_type)
        cv2.line(img, (x2, y1 + r), (x2, y2 - r), color, thickness, line_type)
        cv2.ellipse(img, (x1 + r, y1 + r), (r, r), 180, 0, 90, color, thickness, line_type)
        cv2.ellipse(img, (x2 - r, y1 + r), (r, r), 270, 0, 90, color, thickness, line_type)
        cv2.ellipse(img, (x2 - r, y2 - r), (r, r), 0, 0, 90, color, thickness, line_type)
        cv2.ellipse(img, (x1 + r, y2 - r), (r, r), 90, 0, 90, color, thickness, line_type)


def draw_translucent_rounded_rect(
    frame: np.ndarray,
    pt1: Tuple[int, int],
    pt2: Tuple[int, int],
    bg_color: Tuple[int, int, int] = COLOR_DARK_BG,
    alpha: float = 0.7,
    border_color: Optional[Tuple[int, int, int]] = None,
    border_thickness: int = 1,
    radius: int = 8,
) -> None:
    """
    Renders a fast alpha-blended rounded rectangle restricted to the ROI bounding box.
    """
    h_img, w_img = frame.shape[:2]
    x1 = max(0, min(pt1[0], pt2[0]))
    y1 = max(0, min(pt1[1], pt2[1]))
    x2 = min(w_img, max(pt1[0], pt2[0]))
    y2 = min(h_img, max(pt1[1], pt2[1]))

    if x2 <= x1 or y2 <= y1:
        return

    roi = frame[y1:y2, x1:x2]
    overlay_roi = roi.copy()

    # Draw filled rounded rect on overlay
    draw_rounded_rect(overlay_roi, (0, 0), (x2 - x1, y2 - y1), bg_color, thickness=-1, radius=radius)

    # Blend overlay with original ROI
    cv2.addWeighted(overlay_roi, alpha, roi, 1.0 - alpha, 0, roi)
    frame[y1:y2, x1:x2] = roi

    # Draw border on top if requested
    if border_color is not None and border_thickness > 0:
        draw_rounded_rect(
            frame,
            (x1, y1),
            (x2, y2),
            border_color,
            thickness=border_thickness,
            radius=radius,
        )


def draw_pill_label(
    frame: np.ndarray,
    text: str,
    position: Tuple[int, int],
    bg_color: Tuple[int, int, int] = COLOR_DARK_BG,
    text_color: Tuple[int, int, int] = COLOR_WHITE,
    border_color: Optional[Tuple[int, int, int]] = None,
    alpha: float = 0.85,
    font_scale: float = 0.45,
    font_thickness: int = 1,
    padding: Tuple[int, int] = (8, 5),
    is_center: bool = True,
    radius: int = 6,
) -> Tuple[int, int, int, int]:
    """
    Renders text inside a crisp semi-transparent rounded pill with an optional glowing border.
    Returns the bounding box (x1, y1, x2, y2).
    """
    font = cv2.FONT_HERSHEY_SIMPLEX
    (text_w, text_h), baseline = get_text_size_clean(text, font, font_scale, font_thickness)

    pad_x, pad_y = padding
    box_w = text_w + 2 * pad_x
    box_h = text_h + 2 * pad_y + baseline

    if is_center:
        cx, cy = position
        x1 = int(cx - box_w / 2)
        y1 = int(cy - box_h / 2)
    else:
        x1, y1 = position

    x2 = x1 + box_w
    y2 = y1 + box_h

    # Draw pill background
    draw_translucent_rounded_rect(
        frame,
        (x1, y1),
        (x2, y2),
        bg_color=bg_color,
        alpha=alpha,
        border_color=border_color,
        border_thickness=1 if border_color is not None else 0,
        radius=radius,
    )

    # Render antialiased text with clean degree support
    text_x = x1 + pad_x
    text_y = y1 + pad_y + text_h
    put_text_clean(frame, text, (text_x, text_y), font, font_scale, text_color, font_thickness, cv2.LINE_AA)

    return (x1, y1, x2, y2)


def draw_concentric_joint(
    frame: np.ndarray,
    center: Tuple[int, int],
    outer_radius: int = 7,
    inner_radius: int = 3,
    outer_color: Tuple[int, int, int] = COLOR_CYAN,
    inner_color: Tuple[int, int, int] = COLOR_WHITE,
    glow: bool = True,
    glow_alpha: float = 0.4,
) -> None:
    """
    Renders a high-tech glowing concentric joint node:
    - Soft outer halo
    - Solid colored neon ring
    - Bright specular white center core
    """
    cx, cy = int(center[0]), int(center[1])
    h, w = frame.shape[:2]
    if not (0 <= cx < w and 0 <= cy < h):
        return

    # 1. Subtle glow halo
    if glow:
        halo_r = outer_radius + 4
        x1 = max(0, cx - halo_r)
        y1 = max(0, cy - halo_r)
        x2 = min(w, cx + halo_r + 1)
        y2 = min(h, cy + halo_r + 1)
        if x2 > x1 and y2 > y1:
            roi = frame[y1:y2, x1:x2]
            overlay_roi = roi.copy()
            cv2.circle(overlay_roi, (cx - x1, cy - y1), halo_r, outer_color, -1, cv2.LINE_AA)
            cv2.addWeighted(overlay_roi, glow_alpha, roi, 1.0 - glow_alpha, 0, roi)
            frame[y1:y2, x1:x2] = roi

    # 2. Solid neon outer ring
    cv2.circle(frame, (cx, cy), outer_radius, outer_color, -1, cv2.LINE_AA)

    # 3. Inner bright white core
    if inner_radius > 0:
        cv2.circle(frame, (cx, cy), inner_radius, inner_color, -1, cv2.LINE_AA)
