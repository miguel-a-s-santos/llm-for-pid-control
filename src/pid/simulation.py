"""Fixed-step closed-loop and open-loop simulation.

The plant's rational part is discretised with a zero-order hold (exact for
piecewise-constant inputs) and the dead time is implemented as an input
buffer of ``round(delay/dt)`` samples, so no Padé approximation is used in
the time domain.

Loop order at each sample ``k``::

    y[k]   = C x[k]                      (plant output)
    ym[k]  = y[k] + noise[k]             (measurement)
    u[k]   = PID(r[k], ym[k])            (controller)
    x[k+1] = Ad x[k] + Bd (u[k-d] + w[k]) (plant with delay d and load w)
"""

from __future__ import annotations

from dataclasses import dataclass, field

import control
import numpy as np
from scipy.signal import cont2discrete

from .controller import DEFAULT_FILTER_N, PIDController, PIDGains
from .plant import Plant


@dataclass
class SimulationConfig:
    """Options for a closed-loop test.

    Attributes:
        t_final: Simulation horizon (s). ``None`` uses ``plant.horizon``.
        dt: Integration / sample step (s).
        setpoint: Amplitude of the reference step applied at ``setpoint_time``.
        setpoint_time: Time of the reference step.
        disturbance_amplitude: Amplitude of a step load disturbance added at
            the plant input.
        disturbance_time: Time of the load disturbance step.
        noise_std: Standard deviation of white measurement noise.
        seed: RNG seed for the noise (reproducibility).
        u_min, u_max: Actuator limits (``None`` = unconstrained).
        filter_n: Derivative filter coefficient of the PID.
        derivative_on_measurement: See :class:`PIDController`. Defaults to
            True (industrial practice, avoids the derivative kick on setpoint
            steps). Set to False to match ``C(s)G(s)/(1+C(s)G(s))`` exactly.
    """

    t_final: float | None = None
    dt: float = 0.01
    setpoint: float = 1.0
    setpoint_time: float = 0.0
    disturbance_amplitude: float = 0.0
    disturbance_time: float = 0.0
    noise_std: float = 0.0
    seed: int | None = 0
    u_min: float | None = None
    u_max: float | None = None
    filter_n: float = DEFAULT_FILTER_N
    derivative_on_measurement: bool = True


@dataclass
class SimulationResult:
    t: np.ndarray
    r: np.ndarray
    y: np.ndarray
    u: np.ndarray
    plant: Plant
    gains: PIDGains | None
    config: SimulationConfig | None = None
    extra: dict = field(default_factory=dict)

    @property
    def e(self) -> np.ndarray:
        return self.r - self.y


class _DiscretePlant:
    """ZOH-discretised rational plant with an input delay buffer."""

    def __init__(self, plant: Plant, dt: float) -> None:
        ss = control.tf2ss(plant.rational_tf())
        a, b, c, d = (np.asarray(m, dtype=float) for m in (ss.A, ss.B, ss.C, ss.D))
        if np.any(d != 0):
            raise ValueError("plant must be strictly proper")
        ad, bd, cd, _, _ = cont2discrete((a, b, c, d), dt, method="zoh")
        self.ad, self.bd, self.cd = ad, bd.ravel(), cd.ravel()
        self.x = np.zeros(ad.shape[0])
        self.delay_samples = int(round(plant.delay / dt))
        self._buffer = np.zeros(self.delay_samples)
        self._idx = 0

    def output(self) -> float:
        return float(self.cd @ self.x)

    def step(self, u: float, w: float = 0.0) -> None:
        if self.delay_samples:
            u_delayed = self._buffer[self._idx]
            self._buffer[self._idx] = u
            self._idx = (self._idx + 1) % self.delay_samples
        else:
            u_delayed = u
        self.x = self.ad @ self.x + self.bd * (u_delayed + w)


def _time_vector(t_final: float, dt: float) -> np.ndarray:
    n = int(round(t_final / dt)) + 1
    return np.arange(n) * dt


def simulate_closed_loop(
    plant: Plant, gains: PIDGains, config: SimulationConfig | None = None
) -> SimulationResult:
    """Simulate the unity-feedback loop ``PID -> plant`` for a step test."""
    cfg = config or SimulationConfig()
    t_final = cfg.t_final if cfg.t_final is not None else plant.horizon
    t = _time_vector(t_final, cfg.dt)
    n = t.size

    r = np.where(t >= cfg.setpoint_time, cfg.setpoint, 0.0)
    w = np.where(t >= cfg.disturbance_time, cfg.disturbance_amplitude, 0.0)
    rng = np.random.default_rng(cfg.seed)
    noise = rng.normal(0.0, cfg.noise_std, n) if cfg.noise_std > 0 else np.zeros(n)

    dplant = _DiscretePlant(plant, cfg.dt)
    pid = PIDController(
        gains,
        cfg.dt,
        filter_n=cfg.filter_n,
        u_min=cfg.u_min,
        u_max=cfg.u_max,
        derivative_on_measurement=cfg.derivative_on_measurement,
    )

    y = np.empty(n)
    u = np.empty(n)
    with np.errstate(over="ignore", invalid="ignore"):
        for k in range(n):
            y[k] = dplant.output()
            u[k] = pid.update(r[k], y[k] + noise[k])
            dplant.step(u[k], w[k])
            if not np.isfinite(y[k]) or abs(y[k]) > 1e8:
                # Diverged: pad the remainder so arrays keep their length.
                y[k:] = np.nan
                u[k:] = np.nan
                break

    return SimulationResult(t=t, r=r, y=y, u=u, plant=plant, gains=gains, config=cfg)


def simulate_open_loop_step(
    plant: Plant, t_final: float | None = None, dt: float = 0.01, amplitude: float = 1.0
) -> SimulationResult:
    """Open-loop step response (process reaction curve)."""
    t_final = t_final if t_final is not None else plant.horizon
    t = _time_vector(t_final, dt)
    dplant = _DiscretePlant(plant, dt)
    y = np.empty(t.size)
    u = np.full(t.size, amplitude)
    for k in range(t.size):
        y[k] = dplant.output()
        dplant.step(amplitude)
    return SimulationResult(t=t, r=u.copy(), y=y, u=u, plant=plant, gains=None)
