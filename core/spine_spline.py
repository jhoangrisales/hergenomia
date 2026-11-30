"""
Biomechanics & Computer Vision - Spine Spline & Curvature Module
================================================================
Generates continuous spine splines (Cervical -> Thoracic -> Lumbar -> Sacrum)
with local differential geometric curvature analysis. Computes localized spinal
strain indices and generates continuous chromatic gradient mappings
(Cyan -> Green -> Yellow -> Magenta/Red) for biomechanical visualization.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List, Optional, Tuple, Union

import cv2
import numpy as np
from scipy.interpolate import CubicSpline


@dataclass
class SpinePoint:
    """A single interpolated point along the spinal curve."""
    point: np.ndarray  # (2,) or (3,) coordinate
    tangent: np.ndarray  # Normalized tangent vector
    curvature: float  # Differential geometric curvature kappa (1/m or 1/px)
    strain_index: float  # Normalized biomechanical strain [0.0, 1.0]
    color_bgr: Tuple[int, int, int]  # BGR color tuple for OpenCV rendering
    color_rgb: Tuple[int, int, int]  # RGB color tuple


@dataclass
class SpineSplineResult:
    """Full spinal spline computation results across dense points."""
    points: np.ndarray  # (N, D) array of points along the curve
    curvatures: np.ndarray  # (N,) array of local curvature values
    strain_indices: np.ndarray  # (N,) array of normalized strain in [0, 1]
    colors_bgr: List[Tuple[int, int, int]]  # List of BGR color tuples
    colors_rgb: List[Tuple[int, int, int]]  # List of RGB color tuples
    max_curvature: float
    mean_curvature: float
    lumbar_strain: float  # Specific strain in L1-S1 region
    control_points: np.ndarray  # Input key biomechanical anchors


def curvature_to_gradient_color(
    strain_index: float,
) -> Tuple[Tuple[int, int, int], Tuple[int, int, int]]:
    """
    Maps a normalized strain index in [0.0, 1.0] to a chromatic heat gradient:
    - 0.0 - 0.25: Low Strain   -> Pure Cyan (RGB: 0, 255, 255 | BGR: 255, 255, 0)
    - 0.25 - 0.50: Normal       -> Bright Green (RGB: 0, 255, 100 | BGR: 100, 255, 0)
    - 0.50 - 0.75: Warning      -> Yellow/Orange (RGB: 255, 200, 0 | BGR: 0, 200, 255)
    - 0.75 - 1.00: High Strain -> Magenta to Bright Red (RGB: 255, 0, 80 | BGR: 80, 0, 255)

    Returns:
        ((B, G, R), (R, G, B))
    """
    s = float(np.clip(strain_index, 0.0, 1.0))

    if s < 0.25:
        # Interpolate Cyan (0, 255, 255) to Green (0, 255, 100)
        t = s / 0.25
        r = 0
        g = 255
        b = int(255 * (1.0 - t) + 100 * t)
    elif s < 0.50:
        # Interpolate Green (0, 255, 100) to Yellow (255, 220, 0)
        t = (s - 0.25) / 0.25
        r = int(255 * t)
        g = int(255 * (1.0 - t) + 220 * t)
        b = int(100 * (1.0 - t))
    elif s < 0.75:
        # Interpolate Yellow (255, 220, 0) to Orange/Magenta (255, 50, 100)
        t = (s - 0.50) / 0.25
        r = 255
        g = int(220 * (1.0 - t) + 50 * t)
        b = int(100 * t)
    else:
        # Interpolate Orange/Magenta (255, 50, 100) to Pure Red (255, 0, 0)
        t = (s - 0.75) / 0.25
        r = 255
        g = int(50 * (1.0 - t))
        b = int(100 * (1.0 - t))

    r = int(np.clip(r, 0, 255))
    g = int(np.clip(g, 0, 255))
    b = int(np.clip(b, 0, 255))

    return (b, g, r), (r, g, b)


def compute_spine_spline(
    cervical_base: Union[np.ndarray, list, tuple],
    thoracic_midpoint: Union[np.ndarray, list, tuple],
    lumbar_l5s1: Union[np.ndarray, list, tuple],
    pelvis_sacrum: Optional[Union[np.ndarray, list, tuple]] = None,
    num_points: int = 60,
    curvature_scaling_factor: Optional[float] = None,
) -> SpineSplineResult:
    """
    Computes a continuous parametric cubic spline along the human vertebral column,
    evaluating dense positions, 1st and 2nd derivatives, local differential curvature,
    and chromatic strain colors.

    Vertebral Anchor Chain:
    - Cervical Base (C7)
    - Upper Thoracic (T3/T4 proxy)
    - Thoracic Midpoint (T7/T8)
    - Lumbar Spine (L5/S1)
    - Sacrum/Pelvis Base

    Args:
        cervical_base: C7 vertebra coordinate (2D or 3D).
        thoracic_midpoint: Mid-thoracic coordinate (2D or 3D).
        lumbar_l5s1: L5/S1 joint / mid-hip coordinate (2D or 3D).
        pelvis_sacrum: Optional sacrum/pelvis anchor coordinate. If None, projected downwards.
        num_points: Number of dense spline evaluation points. Default: 60.
        curvature_scaling_factor: Calibration factor to normalize curvature to [0, 1].

    Returns:
        SpineSplineResult containing dense points, curvature vector, and gradient colors.
    """
    c7 = np.asarray(cervical_base, dtype=np.float64)
    t_mid = np.asarray(thoracic_midpoint, dtype=np.float64)
    l5s1 = np.asarray(lumbar_l5s1, dtype=np.float64)

    dim = len(c7)

    # If pelvis/sacrum is not provided, project ~15% downwards along the spine axis
    if pelvis_sacrum is None:
        spine_axis = l5s1 - c7
        sacrum = l5s1 + 0.15 * spine_axis
    else:
        sacrum = np.asarray(pelvis_sacrum, dtype=np.float64)

    # Synthesize intermediate anatomical control points for natural S-curve lordosis/kyphosis
    # C7 -> T4 -> T8 -> L2 -> L5/S1 -> Sacrum
    t_upper = 0.5 * (c7 + t_mid)
    l_upper = 0.5 * (t_mid + l5s1)

    ctrl_pts = np.vstack([c7, t_upper, t_mid, l_upper, l5s1, sacrum])  # (6, dim)
    num_ctrl = len(ctrl_pts)

    # Compute chord lengths for monotonic parameterization
    diffs = np.diff(ctrl_pts, axis=0)
    segment_lengths = np.linalg.norm(diffs, axis=1)
    total_length = float(np.sum(segment_lengths))

    if total_length < 1e-6:
        # Degenerate case: all points coincide
        pts = np.tile(c7, (num_points, 1))
        curvs = np.zeros(num_points, dtype=np.float64)
        strains = np.zeros(num_points, dtype=np.float64)
        bgr_colors = [(255, 255, 0)] * num_points
        rgb_colors = [(0, 255, 255)] * num_points
        return SpineSplineResult(
            points=pts,
            curvatures=curvs,
            strain_indices=strains,
            colors_bgr=bgr_colors,
            colors_rgb=rgb_colors,
            max_curvature=0.0,
            mean_curvature=0.0,
            lumbar_strain=0.0,
            control_points=ctrl_pts,
        )

    # Cumulative parameter t along curve [0.0, 1.0]
    t_ctrl = np.zeros(num_ctrl, dtype=np.float64)
    t_ctrl[1:] = np.cumsum(segment_lengths) / total_length

    # Ensure strictly increasing parameter
    for i in range(1, num_ctrl):
        if t_ctrl[i] <= t_ctrl[i - 1]:
            t_ctrl[i] = t_ctrl[i - 1] + 1e-4

    # Build cubic spline for each dimension independently
    splines = [CubicSpline(t_ctrl, ctrl_pts[:, d], bc_type="natural") for d in range(dim)]

    # Dense sampling parameter t
    t_dense = np.linspace(0.0, 1.0, num_points)

    # Evaluate positions, 1st derivatives (tangents), and 2nd derivatives
    dense_pts = np.column_stack([splines[d](t_dense) for d in range(dim)])
    d1 = np.column_stack([splines[d](t_dense, 1) for d in range(dim)])
    d2 = np.column_stack([splines[d](t_dense, 2) for d in range(dim)])

    # Calculate differential geometric curvature kappa along the curve
    curvatures = np.zeros(num_points, dtype=np.float64)

    if dim == 2:
        # kappa = |x' y'' - y' x''| / (x'^2 + y'^2)^(3/2)
        dx = d1[:, 0]
        dy = d1[:, 1]
        ddx = d2[:, 0]
        ddy = d2[:, 1]

        numerator = np.abs(dx * ddy - dy * ddx)
        denominator = np.power(dx * dx + dy * dy, 1.5)
        safe_mask = denominator > 1e-7
        curvatures[safe_mask] = numerator[safe_mask] / denominator[safe_mask]
    else:
        # kappa = ||d1 x d2|| / ||d1||^3
        cross_prod = np.cross(d1, d2)
        numerator = np.linalg.norm(cross_prod, axis=1)
        denominator = np.power(np.linalg.norm(d1, axis=1), 3.0)
        safe_mask = denominator > 1e-7
        curvatures[safe_mask] = numerator[safe_mask] / denominator[safe_mask]

    # Convert curvature to biomechanical strain index in [0.0, 1.0]
    # For pixel coordinates vs metric coordinates, auto-calibrate scale
    if curvature_scaling_factor is None:
        # Normalize relative to curve length: typical strain ~ total_length * kappa
        ref_scale = 1.0 / max(total_length, 1.0)
        # Bending produces noticeable curvature; nominal straight spine curvature is small
        scale = max(float(np.percentile(curvatures, 95)), ref_scale) * 1.5
        scale = max(scale, 1e-5)
    else:
        scale = curvature_scaling_factor

    strain_indices = np.clip(curvatures / scale, 0.0, 1.0)

    # Color mapping for each dense point
    colors_bgr: List[Tuple[int, int, int]] = []
    colors_rgb: List[Tuple[int, int, int]] = []

    for s in strain_indices:
        bgr, rgb = curvature_to_gradient_color(float(s))
        colors_bgr.append(bgr)
        colors_rgb.append(rgb)

    # Compute lumbar region specific strain (around 65% to 85% of spine length)
    lumbar_idx_start = int(0.60 * num_points)
    lumbar_idx_end = int(0.90 * num_points)
    lumbar_strain = float(np.mean(strain_indices[lumbar_idx_start:lumbar_idx_end]))

    return SpineSplineResult(
        points=dense_pts,
        curvatures=curvatures,
        strain_indices=strain_indices,
        colors_bgr=colors_bgr,
        colors_rgb=colors_rgb,
        max_curvature=float(np.max(curvatures)),
        mean_curvature=float(np.mean(curvatures)),
        lumbar_strain=lumbar_strain,
        control_points=ctrl_pts,
    )


def render_spine_spline(
    image_bgr: np.ndarray,
    spline_result: SpineSplineResult,
    thickness: int = 3,
    draw_anchors: bool = True,
) -> np.ndarray:
    """
    Renders the continuous spine spline onto an OpenCV image using
    a smooth chromatic strain gradient.

    Args:
        image_bgr: Target image (will create a copy).
        spline_result: The calculated SpineSplineResult.
        thickness: Line thickness in pixels.
        draw_anchors: If True, draws circles at the vertebrae anchor points.

    Returns:
        Rendered image copy.
    """
    output = image_bgr.copy()
    pts = spline_result.points
    num_pts = len(pts)

    if num_pts < 2:
        return output

    # Draw continuous segments with local gradient color
    for i in range(num_pts - 1):
        pt1 = tuple(pts[i][:2].astype(int))
        pt2 = tuple(pts[i + 1][:2].astype(int))
        color = spline_result.colors_bgr[i]
        cv2.line(output, pt1, pt2, color, thickness, cv2.LINE_AA)

    # Optionally draw anchor joints
    if draw_anchors:
        for ctrl_pt in spline_result.control_points:
            pt = tuple(ctrl_pt[:2].astype(int))
            cv2.circle(output, pt, thickness + 2, (255, 255, 255), -1, cv2.LINE_AA)
            cv2.circle(output, pt, thickness + 1, (0, 0, 0), 1, cv2.LINE_AA)

    return output
