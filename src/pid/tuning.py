"""Classical PID tuning rules used as the conventional baseline.

* Ziegler-Nichols closed-loop (ultimate sensitivity) method.
* Ziegler-Nichols open-loop (process reaction curve, tangent construction).
* Tyreus-Luyben closed-loop rule (a more conservative ultimate-gain rule,
  included as a second classical reference).

References: Ziegler & Nichols (1942); Åström & Hägglund, *Advanced PID
Control* (2006), ch. 6; Tyreus & Luyben (1992).
"""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass

import numpy as np
from scipy.optimize import brentq

from .controller import PIDGains
from .plant import Plant
from .simulation import simulate_open_loop_step


# ------------------------------------------------------- ultimate sensitivity
@dataclass(frozen=True)
class UltimateParameters:
    ku: float   # ultimate (critical) gain
    tu: float   # ultimate period (s)
    wu: float   # phase crossover frequency (rad/s)

    def as_dict(self) -> dict[str, float]:
        return asdict(self)


def ultimate_parameters(plant: Plant, w_min: float = 1e-4, w_max: float = 1e3) -> UltimateParameters:
    """Critical gain/period from the exact frequency response.

    Equivalent to the experiment of raising a P-controller gain until a
    sustained oscillation appears: ``Ku = 1/|G(j wu)|`` where ``wu`` is the
    lowest frequency at which ``arg G(j wu) = -180 deg``.
    """
    w = np.logspace(np.log10(w_min), np.log10(w_max), 20000)
    g = plant.frequency_response(w)
    im = g.imag
    idx = [
        i for i in np.flatnonzero(np.sign(im[:-1]) * np.sign(im[1:]) < 0)
        if g.real[i] < 0
    ]
    if not idx:
        raise ValueError(
            f"plant '{plant.name}' never reaches -180 deg of phase; "
            "the ultimate gain is infinite"
        )
    i = idx[0]
    wu = brentq(lambda x: float(plant.frequency_response(x).imag), w[i], w[i + 1])
    ku = 1.0 / float(abs(plant.frequency_response(wu)))
    return UltimateParameters(ku=ku, tu=2 * math.pi / wu, wu=wu)


def ziegler_nichols_closed_loop(ku: float, tu: float, kind: str = "PID") -> PIDGains:
    """ZN ultimate-sensitivity table (standard form converted to parallel)."""
    table = {
        "P": (0.5, None, 0.0),
        "PI": (0.45, 1 / 1.2, 0.0),
        "PID": (0.6, 0.5, 0.125),
    }
    a, ti_f, td_f = table[kind.upper()]
    kp = a * ku
    ti = ti_f * tu if ti_f else None
    return PIDGains.from_standard(kp, ti, td_f * tu)


def tyreus_luyben(ku: float, tu: float, kind: str = "PID") -> PIDGains:
    """Tyreus-Luyben rule: Kp = Ku/2.2, Ti = 2.2 Tu, Td = Tu/6.3."""
    if kind.upper() == "PI":
        return PIDGains.from_standard(ku / 3.2, 2.2 * tu)
    return PIDGains.from_standard(ku / 2.2, 2.2 * tu, tu / 6.3)


# ------------------------------------------------------- reaction curve (ZN)
@dataclass(frozen=True)
class ReactionCurve:
    """Parameters from the tangent construction on the open-loop step."""

    gain: float          # static gain K = dy/du
    dead_time: float     # apparent dead time L (tangent intercept)
    time_constant: float # apparent time constant T = K / R
    max_slope: float     # R, maximum slope normalised by the input step

    def as_dict(self) -> dict[str, float]:
        return asdict(self)


def reaction_curve_from_step(t: np.ndarray, y: np.ndarray, du: float = 1.0) -> ReactionCurve:
    """Tangent method on a process reaction curve (open-loop step data)."""
    t = np.asarray(t, dtype=float)
    y = np.asarray(y, dtype=float) / du
    dy = np.gradient(y, t)
    i = int(np.argmax(dy))
    slope = float(dy[i])
    if slope <= 0:
        raise ValueError("step response has no positive slope")
    # Tangent: y = y_i + R (t - t_i); intercept with y = 0.
    dead_time = float(t[i] - y[i] / slope)
    gain = float(np.mean(y[int(0.95 * y.size):]))
    return ReactionCurve(
        gain=gain,
        dead_time=max(dead_time, 0.0),
        time_constant=gain / slope,
        max_slope=slope,
    )


def identify_reaction_curve(plant: Plant, dt: float = 0.01, t_final: float | None = None) -> ReactionCurve:
    """Run the open-loop step 'experiment' on the plant and apply the tangent method."""
    horizon = t_final if t_final is not None else 3 * plant.horizon
    res = simulate_open_loop_step(plant, t_final=horizon, dt=dt)
    return reaction_curve_from_step(res.t, res.y)


def ziegler_nichols_open_loop(curve: ReactionCurve, kind: str = "PID") -> PIDGains:
    """ZN reaction-curve table with ``a = K L / T``."""
    L = curve.dead_time
    if L <= 0:
        raise ValueError("apparent dead time must be positive for the ZN open-loop rule")
    a = curve.gain * L / curve.time_constant
    table = {
        "P": (1.0, None, 0.0),
        "PI": (0.9, 3.0, 0.0),
        "PID": (1.2, 2.0, 0.5),
    }
    kp_f, ti_f, td_f = table[kind.upper()]
    kp = kp_f / a
    ti = ti_f * L if ti_f else None
    return PIDGains.from_standard(kp, ti, td_f * L)


# ------------------------------------------------------------ convenience
CLASSICAL_METHODS = ("ZN-CL", "ZN-OL", "TL")


def classical_tunings(plant: Plant) -> dict[str, dict]:
    """All classical baselines for a plant, with their intermediate data."""
    up = ultimate_parameters(plant)
    curve = identify_reaction_curve(plant)
    return {
        "ZN-CL": {"gains": ziegler_nichols_closed_loop(up.ku, up.tu), "source": up.as_dict()},
        "ZN-OL": {"gains": ziegler_nichols_open_loop(curve), "source": curve.as_dict()},
        "TL": {"gains": tyreus_luyben(up.ku, up.tu), "source": up.as_dict()},
    }


# ------------------------------------------------- numerical optimum (reference)
@dataclass
class OptimizationResult:
    gains: PIDGains
    objective: float
    evaluations: int
    meets_spec: bool


def optimize_gains(
    plant: Plant,
    spec,
    initial: PIDGains | list[PIDGains],
    dt: float = 0.02,
    max_evaluations: int = 300,
    iae_weight: float = 0.1,
) -> OptimizationResult:
    """Direct numerical search for PID gains (Nelder-Mead in log-gain space,
    one run per starting point in ``initial``).

    Minimises ``10 * spec.violation_score + iae_weight * IAE`` with unstable
    designs penalised. This is not a method a practitioner would run on a real
    plant (it needs hundreds of closed-loop experiments); it is used as the
    best-case reference against which the supervisors are compared.
    """
    from scipy.optimize import minimize

    from .evaluation import evaluate_gains
    from .stability import is_closed_loop_stable

    count = {"n": 0}

    def objective(x: np.ndarray) -> float:
        count["n"] += 1
        g = PIDGains(*np.exp(x))
        if not is_closed_loop_stable(plant, g):
            return 1e6
        m = evaluate_gains(plant, g, dt=dt).metrics
        v = spec.violation_score(m)
        if not math.isfinite(v):
            return 1e5
        return 10.0 * min(v, 1e3) + iae_weight * m["iae"]

    starts = initial if isinstance(initial, list) else [initial]
    best = None
    for g0 in starts:  # multi-start: the objective is non-smooth (ts jumps)
        x0 = np.log([max(g0.kp, 1e-3), max(g0.ki, 1e-3), max(g0.kd, 1e-3)])
        res = minimize(objective, x0, method="Nelder-Mead",
                       options={"maxfev": max_evaluations, "xatol": 1e-3, "fatol": 1e-4})
        if best is None or res.fun < best.fun:
            best = res
    res = best
    gains = PIDGains(*map(float, np.exp(res.x)))
    m = evaluate_gains(plant, gains).metrics
    return OptimizationResult(gains=gains, objective=float(res.fun), evaluations=count["n"],
                              meets_spec=not spec.violations(m))
