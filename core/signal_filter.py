"""
Biomechanics & Computer Vision - Signal Filtering & DSP Module
==============================================================
Real-time temporal signal filtering for human pose landmarks:
1. One-Euro Filter (Casiez et al., CHI 2012): Adaptive low-pass filtering
   that eliminates low-velocity jitter without introducing high-velocity phase lag.
   Supports scalar, 1D, and multi-dimensional matrices (N, D).
2. Savitzky-Golay Rolling Window Filter: Polynomial least-squares smoothing
   for both offline trajectory analysis and online buffered streams.
3. LandmarkTemporalFilter: High-level streaming filter managing 2D and 3D pose landmarks.
"""

from __future__ import annotations

import collections
import time
from typing import Deque, Optional, Tuple, Union

import numpy as np
from scipy.signal import savgol_filter


class OneEuroFilter:
    """
    Vectorized One-Euro filter for low-latency, adaptive jitter attenuation.
    Operates on scalar floats or NumPy arrays of arbitrary shape (e.g., (33, 2), (33, 3)).

    Reference:
        Casiez, G., Roussel, N., & Vogel, D. (2012).
        1€ Filter: A simple speed-based low-pass filter for noisy input in interactive systems.
        ACM CHI 2012, pp. 2527-2530.
    """

    def __init__(
        self,
        f_min: float = 1.0,
        beta: float = 0.007,
        d_cutoff: float = 1.0,
        default_fps: float = 30.0,
    ) -> None:
        """
        Initializes the One-Euro filter parameters.

        Args:
            f_min: Minimum cutoff frequency (Hz) at near-zero velocity.
                   Lower values eliminate more jitter when standing still.
            beta: Velocity adaptation coefficient.
                  Higher values reduce lag during rapid movements.
            d_cutoff: Fixed cutoff frequency (Hz) for the internal derivative filter.
            default_fps: Assumed sampling rate if timestamps are omitted.
        """
        if f_min <= 0:
            raise ValueError(f"f_min must be positive, got {f_min}")
        if d_cutoff <= 0:
            raise ValueError(f"d_cutoff must be positive, got {d_cutoff}")

        self.f_min = float(f_min)
        self.beta = float(beta)
        self.d_cutoff = float(d_cutoff)
        self.default_dt = 1.0 / max(default_fps, 1.0)

        self._x_prev: Optional[np.ndarray] = None
        self._dx_prev: Optional[np.ndarray] = None
        self._t_prev: Optional[float] = None

    def reset(self) -> None:
        """Resets the internal filter state."""
        self._x_prev = None
        self._dx_prev = None
        self._t_prev = None

    @staticmethod
    def _alpha(cutoff: Union[float, np.ndarray], dt: float) -> Union[float, np.ndarray]:
        """Calculates smoothing factor alpha for a given cutoff frequency."""
        tau = 1.0 / (2.0 * np.pi * cutoff)
        return 1.0 / (1.0 + tau / dt)

    def filter(
        self,
        x: Union[float, np.ndarray, list],
        timestamp: Optional[float] = None,
    ) -> np.ndarray:
        """
        Filters a new observation.

        Args:
            x: Input value (scalar float or NumPy array).
            timestamp: Time of observation in seconds. If None, uses default_dt.

        Returns:
            Smoothed NumPy array with identical shape to input.
        """
        arr_x = np.asarray(x, dtype=np.float64)

        if self._x_prev is None:
            # First observation: initialize state
            self._x_prev = arr_x.copy()
            self._dx_prev = np.zeros_like(arr_x)
            self._t_prev = timestamp if timestamp is not None else 0.0
            return arr_x.copy()

        # Compute sampling interval dt
        if timestamp is not None and self._t_prev is not None:
            dt = timestamp - self._t_prev
            if dt <= 1e-5:
                dt = self.default_dt
            self._t_prev = timestamp
        else:
            dt = self.default_dt

        # 1. Estimate raw derivative
        dx = (arr_x - self._x_prev) / dt

        # 2. Filter derivative with fixed d_cutoff
        alpha_d = self._alpha(self.d_cutoff, dt)
        dx_hat = alpha_d * dx + (1.0 - alpha_d) * self._dx_prev

        # 3. Compute adaptive cutoff frequency based on velocity magnitude
        cutoff = self.f_min + self.beta * np.abs(dx_hat)

        # 4. Filter signal with adaptive cutoff
        alpha = self._alpha(cutoff, dt)
        x_hat = alpha * arr_x + (1.0 - alpha) * self._x_prev

        # Update state
        self._x_prev = x_hat
        self._dx_prev = dx_hat

        return x_hat


class SavitzkyGolayFilter:
    """
    Savitzky-Golay polynomial filter for trajectory smoothing.
    Supports both offline batch smoothing and online sliding-window streaming.
    """

    def __init__(
        self,
        window_length: int = 9,
        polyorder: int = 2,
    ) -> None:
        """
        Args:
            window_length: Number of data points in smoothing window (must be odd).
            polyorder: Order of polynomial fit (must be less than window_length).
        """
        if window_length % 2 == 0:
            window_length += 1
        if polyorder >= window_length:
            polyorder = window_length - 1

        self.window_length = window_length
        self.polyorder = polyorder
        self._buffer: Deque[np.ndarray] = collections.deque(maxlen=self.window_length)

    def reset(self) -> None:
        """Clears the internal rolling window buffer."""
        self._buffer.clear()

    def filter_batch(self, signal: np.ndarray, axis: int = 0) -> np.ndarray:
        """
        Smooths a full multi-frame array offline along the specified axis.

        Args:
            signal: Array of shape (N_frames, ...)
            axis: Time axis to smooth along.

        Returns:
            Smoothed array with same shape.
        """
        n_frames = signal.shape[axis]
        if n_frames < self.window_length:
            return signal.copy()
        return savgol_filter(signal, self.window_length, self.polyorder, axis=axis)

    def update_streaming(self, x: Union[float, np.ndarray, list]) -> np.ndarray:
        """
        Pushes a new sample to the sliding window and returns the smoothed latest sample.

        Args:
            x: Input observation (scalar or array).

        Returns:
            Smoothed observation array.
        """
        arr_x = np.asarray(x, dtype=np.float64)
        self._buffer.append(arr_x.copy())

        if len(self._buffer) < self.window_length:
            # Not enough samples for full window yet; return moving average
            return np.mean(np.array(self._buffer), axis=0)

        # Buffer is full: apply savgol along time axis 0
        window_arr = np.array(self._buffer)  # (window_length, ...)
        smoothed_window = savgol_filter(window_arr, self.window_length, self.polyorder, axis=0)
        # Return the most recent smoothed point (last row)
        return smoothed_window[-1]


class LandmarkTemporalFilter:
    """
    Unified real-time temporal filter manager for MediaPipe Pose landmarks.
    Maintains independent low-latency One-Euro filters for:
    - 2D pixel coordinates: (33, 2)
    - 3D metric world coordinates: (33, 3)
    """

    def __init__(
        self,
        f_min_2d: float = 1.0,
        beta_2d: float = 0.005,
        f_min_3d: float = 0.8,
        beta_3d: float = 0.005,
        default_fps: float = 30.0,
    ) -> None:
        """
        Initializes temporal filters for 2D and 3D pose streams.
        """
        self.filter_2d = OneEuroFilter(f_min=f_min_2d, beta=beta_2d, default_fps=default_fps)
        self.filter_3d = OneEuroFilter(f_min=f_min_3d, beta=beta_3d, default_fps=default_fps)

    def reset(self) -> None:
        """Resets both 2D and 3D filter states."""
        self.filter_2d.reset()
        self.filter_3d.reset()

    def process(
        self,
        landmarks_2d_pixels: np.ndarray,
        landmarks_3d_meters: Optional[np.ndarray] = None,
        timestamp: Optional[float] = None,
    ) -> Tuple[np.ndarray, Optional[np.ndarray]]:
        """
        Filters a set of 2D and optional 3D pose landmark coordinates.

        Args:
            landmarks_2d_pixels: (33, 2) array of pixel locations.
            landmarks_3d_meters: Optional (33, 3) array of metric world coordinates.
            timestamp: Optional frame timestamp in seconds.

        Returns:
            Tuple of (smoothed_2d_pixels, smoothed_3d_meters).
        """
        smoothed_2d = self.filter_2d.filter(landmarks_2d_pixels, timestamp=timestamp)

        if landmarks_3d_meters is not None:
            smoothed_3d = self.filter_3d.filter(landmarks_3d_meters, timestamp=timestamp)
        else:
            smoothed_3d = None

        return smoothed_2d, smoothed_3d
