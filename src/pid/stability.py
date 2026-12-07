"""Closed-loop stability analysis for a PID + plant loop.

Two complementary checks are provided:

* :func:`closed_loop_poles` / :func:`is_closed_loop_stable` - exact pole
  location of the rational closed loop, with the dead time replaced by a
  high-order Padé approximation.
* :func:`stability_margins` - gain margin, phase margin and maximum
  sensitivity ``Ms`` computed from the *exact* frequency response of the
  loop ``L(jw) = C(jw) G(jw)`` (delay included without approximation).

These are the numerical guardrails that the LLM supervisor relies on to
reject unsafe proposals (Guo et al., 2024; Arif & Rahim, 2025).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import control
import numpy as np

from .controller import DEFAULT_FILTER_N, PIDGains, derivative_filter_time, pid_tf
from .plant import Plant


def pid_frequency_response(
    gains: PIDGains, w: np.ndarray, n: float = DEFAULT_FILTER_N
) -> np.ndarray:
    s = 1j * np.asarray(w, dtype=float)
    c = gains.kp + gains.ki / s
    if gains.kd:
        c = c + gains.kd * s / (derivative_filter_time(gains, n) * s + 1)
    return c


def closed_loop_poles(
    plant: Plant, gains: PIDGains, pade_order: int = 8, n: float = DEFAULT_FILTER_N
) -> np.ndarray:
    loop = pid_tf(gains, n) * plant.pade_tf(pade_order)
    cl = control.feedback(loop, 1)
    return np.asarray(cl.poles())


def is_closed_loop_stable(
    plant: Plant, gains: PIDGains, pade_order: int = 8, n: float = DEFAULT_FILTER_N,
    tol: float = 1e-9,
) -> bool:
    poles = closed_loop_poles(plant, gains, pade_order, n)
    return bool(np.all(poles.real < -tol))


@dataclass
class Margins:
    gain_margin: float          # absolute (not dB); inf if phase never hits -180
    gain_margin_db: float
    phase_margin_deg: float     # inf if |L| never crosses 1
    phase_crossover: float      # rad/s
    gain_crossover: float       # rad/s
    max_sensitivity: float      # Ms = max |1/(1+L)|
    stable: bool                # from closed-loop poles (Padé)

    def as_dict(self) -> dict[str, float | bool]:
        return asdict(self)


def _crossings(w: np.ndarray, f: np.ndarray) -> list[float]:
    """Linearly interpolated zero crossings of ``f`` on the grid ``w``."""
    out = []
    sign = np.sign(f)
    idx = np.flatnonzero(sign[:-1] * sign[1:] < 0)
    for i in idx:
        w0, w1, f0, f1 = w[i], w[i + 1], f[i], f[i + 1]
        out.append(float(w0 - f0 * (w1 - w0) / (f1 - f0)))
    return out


def stability_margins(
    plant: Plant,
    gains: PIDGains,
    n: float = DEFAULT_FILTER_N,
    w: np.ndarray | None = None,
    pade_order: int = 8,
) -> Margins:
    """Classical margins from the exact loop frequency response."""
    if w is None:
        w = np.logspace(-4, 3, 20000)
    loop = pid_frequency_response(gains, w, n) * plant.frequency_response(w)
    mag = np.abs(loop)

    # Phase crossover: L(jw) crosses the negative real axis
    # (Im L = 0 with Re L < 0). The lowest such frequency defines the GM.
    pc = [
        wc for wc in _crossings(w, loop.imag)
        if np.interp(wc, w, loop.real) < 0
    ]
    if pc:
        wpc = pc[0]
        mag_pc = float(np.interp(wpc, w, mag))
        gm = 1.0 / mag_pc if mag_pc > 0 else math.inf
    else:
        wpc, gm = math.nan, math.inf

    gc = _crossings(w, np.log(mag))
    if gc:
        wgc = gc[-1]  # last crossing is the relevant one for low-pass loops
        l_gc = np.interp(wgc, w, loop.real) + 1j * np.interp(wgc, w, loop.imag)
        ph_gc = float(np.angle(l_gc))
        pm = (math.degrees(ph_gc) + 360.0) % 360.0 - 180.0
    else:
        wgc, pm = math.nan, math.inf

    ms = float(np.max(np.abs(1.0 / (1.0 + loop))))
    stable = is_closed_loop_stable(plant, gains, pade_order, n)
    return Margins(
        gain_margin=gm,
        gain_margin_db=20 * math.log10(gm) if math.isfinite(gm) and gm > 0 else math.inf,
        phase_margin_deg=pm,
        phase_crossover=wpc,
        gain_crossover=wgc,
        max_sensitivity=ms,
        stable=stable,
    )
