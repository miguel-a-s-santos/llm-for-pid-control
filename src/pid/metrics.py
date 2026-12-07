"""Time-domain and integral performance metrics for step tests.

All transient metrics are measured relative to the setpoint amplitude ``r``
(not to the final value), so that controllers that do not reach the
setpoint are penalised consistently:

* ``overshoot_pct``  Mp = max(0, (y_max - r)/|r|) * 100
* ``rise_time``      tr = time from 10 % to 90 % of r
* ``settling_time``  ts = last instant |y - r| > band*|r| (2 % band default);
  ``inf`` if the response never enters and stays in the band
* ``peak_time``      time of the maximum of y
* ``steady_state_error``  ess = r - mean(y over the final 5 % of the horizon)
* ``iae``, ``ise``, ``itae`` integral indices of e = r - y
* ``max_abs_u``, ``u_total_variation`` control effort indicators
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import numpy as np


@dataclass
class StepMetrics:
    overshoot_pct: float
    rise_time: float
    settling_time: float
    peak_time: float
    steady_state_error: float
    iae: float
    ise: float
    itae: float
    max_abs_u: float
    u_total_variation: float
    stable: bool

    def as_dict(self) -> dict[str, float | bool]:
        return asdict(self)


@dataclass
class DisturbanceMetrics:
    """Load-disturbance rejection indicators (regulator problem, r = 0)."""

    max_deviation: float
    recovery_time: float
    iae: float
    stable: bool

    def as_dict(self) -> dict[str, float | bool]:
        return asdict(self)


def _trapz(y: np.ndarray, t: np.ndarray) -> float:
    return float(np.trapezoid(y, t))


def _first_crossing(t: np.ndarray, y: np.ndarray, level: float) -> float:
    """Linearly interpolated first time ``y`` reaches ``level`` (y rising)."""
    idx = np.flatnonzero(y >= level)
    if idx.size == 0:
        return math.inf
    i = idx[0]
    if i == 0:
        return float(t[0])
    y0, y1 = y[i - 1], y[i]
    return float(t[i - 1] + (level - y0) * (t[i] - t[i - 1]) / (y1 - y0))


def _diverged(y: np.ndarray, scale: float) -> bool:
    """Heuristic instability flag for a finite-horizon response."""
    if not np.all(np.isfinite(y)):
        return True
    n = y.size
    tail = y[int(0.8 * n):]
    head = y[: int(0.8 * n)]
    # Oscillation amplitude growing at the end of the horizon.
    tail_amp = np.ptp(tail)
    mid_amp = np.ptp(y[int(0.6 * n): int(0.8 * n)]) if n > 10 else tail_amp
    growing = tail_amp > 1.5 * mid_amp and tail_amp > 0.5 * scale
    exploding = np.max(np.abs(y)) > 1e3 * max(scale, 1e-12)
    return bool(growing or exploding or (np.ptp(tail) > 2 * max(np.ptp(head), scale)))


def step_metrics(
    t: np.ndarray,
    y: np.ndarray,
    r: float | np.ndarray,
    u: np.ndarray | None = None,
    settling_band: float = 0.02,
    step_time: float = 0.0,
) -> StepMetrics:
    """Compute step-response metrics for a reference step of amplitude ``r``."""
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    r_amp = float(np.max(r)) if np.ndim(r) else float(r)
    if r_amp == 0:
        raise ValueError("setpoint amplitude must be non-zero")

    mask = t >= step_time
    t, y = t[mask] - step_time, y[mask]
    if u is not None:
        u = np.asarray(u, dtype=float)[mask]

    stable = not _diverged(y, abs(r_amp))
    if not np.all(np.isfinite(y)):
        nan = math.nan
        return StepMetrics(nan, nan, math.inf, nan, nan, math.inf, math.inf,
                           math.inf, math.inf, math.inf, False)

    yn = y / r_amp  # normalised response (handles negative steps)
    e = r_amp - y

    overshoot = max(0.0, (np.max(yn) - 1.0) * 100.0)
    t10 = _first_crossing(t, yn, 0.1)
    t90 = _first_crossing(t, yn, 0.9)
    rise = t90 - t10 if math.isfinite(t90) else math.inf

    outside = np.flatnonzero(np.abs(yn - 1.0) > settling_band)
    if outside.size == 0:
        settling = 0.0
    elif outside[-1] == yn.size - 1:
        settling = math.inf
    else:
        settling = float(t[outside[-1] + 1])

    tail = y[int(0.95 * y.size):]
    ess = float(r_amp - np.mean(tail))

    if u is not None:
        max_u = float(np.max(np.abs(u)))
        tv = float(np.sum(np.abs(np.diff(u))))
    else:
        max_u = tv = math.nan

    return StepMetrics(
        overshoot_pct=float(overshoot),
        rise_time=float(rise),
        settling_time=settling,
        peak_time=float(t[int(np.argmax(yn))]),
        steady_state_error=ess,
        iae=_trapz(np.abs(e), t),
        ise=_trapz(e**2, t),
        itae=_trapz(t * np.abs(e), t),
        max_abs_u=max_u,
        u_total_variation=tv,
        stable=stable,
    )


def disturbance_metrics(
    t: np.ndarray,
    y: np.ndarray,
    disturbance_amplitude: float,
    band: float = 0.02,
    disturbance_time: float = 0.0,
) -> DisturbanceMetrics:
    """Metrics for a step load disturbance with the setpoint held at zero.

    ``recovery_time`` is the last instant the output deviates by more than
    ``band * |d| * |static plant gain|``; since the static gain is not known
    here, the band is taken relative to the peak deviation instead.
    """
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float)
    mask = t >= disturbance_time
    t, y = t[mask] - disturbance_time, y[mask]
    if not np.all(np.isfinite(y)):
        return DisturbanceMetrics(math.inf, math.inf, math.inf, False)
    peak = float(np.max(np.abs(y)))
    stable = not _diverged(y, max(peak, abs(disturbance_amplitude)))
    outside = np.flatnonzero(np.abs(y) > band * max(peak, 1e-12))
    if outside.size == 0:
        recovery = 0.0
    elif outside[-1] == y.size - 1:
        recovery = math.inf
    else:
        recovery = float(t[outside[-1] + 1])
    return DisturbanceMetrics(
        max_deviation=peak,
        recovery_time=recovery,
        iae=_trapz(np.abs(y), t),
        stable=stable,
    )
