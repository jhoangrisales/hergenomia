"""
OSHA Ergonomics AR HUD & Visualizer Engine
Aesthetic computer vision rendering package for biomechanical analysis and AR overlays.
"""

from visualizer.drawing_utils import (
    COLOR_SAFE,
    COLOR_WARNING,
    COLOR_HIGH_RISK,
    COLOR_CRITICAL,
    COLOR_CYAN,
    COLOR_MAGENTA,
    COLOR_GHOST,
    COLOR_WHITE,
    COLOR_DARK_BG,
    COLOR_GRID,
    get_risk_color,
    interpolate_color,
    get_spine_gradient_color,
    draw_rounded_rect,
    draw_translucent_rounded_rect,
    draw_pill_label,
    draw_concentric_joint,
    put_text_clean,
    get_text_size_clean,
)

from visualizer.angle_arcs import (
    draw_angle_arc,
    draw_back_wedge,
    compute_angle_2d,
)

from visualizer.skeleton_painter import (
    draw_skeleton,
    draw_spine_curve,
    draw_articulated_hand,
    synthesize_hand_21,
    HAND_BONES,
    COCO_NAMES,
)

from visualizer.hud_renderer import (
    draw_viewfinder_brackets,
    draw_metric_card,
    draw_ghost_avatar,
    generate_ideal_posture,
    draw_risk_badge,
)

__all__ = [
    # Colors
    "COLOR_SAFE",
    "COLOR_WARNING",
    "COLOR_HIGH_RISK",
    "COLOR_CRITICAL",
    "COLOR_CYAN",
    "COLOR_MAGENTA",
    "COLOR_GHOST",
    "COLOR_WHITE",
    "COLOR_DARK_BG",
    "COLOR_GRID",
    "get_risk_color",
    "interpolate_color",
    "get_spine_gradient_color",

    # Drawing Utilities
    "draw_rounded_rect",
    "draw_translucent_rounded_rect",
    "draw_pill_label",
    "draw_concentric_joint",
    "put_text_clean",
    "get_text_size_clean",

    # Angle Arcs & Wedges
    "draw_angle_arc",
    "draw_back_wedge",
    "compute_angle_2d",

    # Skeleton, Spine & Articulated Hands
    "draw_skeleton",
    "draw_spine_curve",
    "draw_articulated_hand",
    "synthesize_hand_21",
    "HAND_BONES",
    "COCO_NAMES",

    # HUD & AR Overlays
    "draw_viewfinder_brackets",
    "draw_metric_card",
    "draw_ghost_avatar",
    "generate_ideal_posture",
    "draw_risk_badge",
]
