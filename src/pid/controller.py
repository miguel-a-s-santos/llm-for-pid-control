"""Discrete-time PID controller (parallel form) and its continuous model.

Continuous-time law used for analysis::

    C(s) = Kp + Ki/s + Kd*s / (Tf*s + 1),   Tf = Kd / (N*Kp)

The derivative term is low-pass filtered with ``N`` (default 10), as is
standard practice (Åström & Hägglund, 2006). The discrete implementation
uses backward-Euler integration for both the integral and the filtered
derivative, with optional actuator saturation and conditional-integration
anti-windup.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

import control
import numpy as np

DEFAULT_FILTER_N = 10.0


@dataclass(frozen=True)
class PIDGains:
    """Parallel-form PID gains."""

    kp: float
    ki: float = 0.0
    kd: float = 0.0

    @classmethod
    def from_standard(cls, kp: float, ti: float | None, td: float = 0.0) -> "PIDGains":
        """Build from the standard (ISA) form ``Kp (1 + 1/(Ti s) + Td s)``."""
        ki = 0.0 if not ti else kp / ti
        return cls(kp=kp, ki=ki, kd=kp * td)

    def as_dict(self) -> dict[str, float]:
        return asdict(self)

    def __str__(self) -> str:
        return f"Kp={self.kp:.4g}, Ki={self.ki:.4g}, Kd={self.kd:.4g}"


def derivative_filter_time(gains: PIDGains, n: float = DEFAULT_FILTER_N) -> float:
    """Derivative filter time constant ``Tf = Td/N = Kd/(N Kp)``.

    Falls back to ``Kd/N`` when ``Kp <= 0`` so that the filter stays defined.
    """
    if gains.kd == 0:
        return 0.0
    if gains.kp > 0:
        return gains.kd / (n * gains.kp)
    return abs(gains.kd) / n


def pid_tf(gains: PIDGains, n: float = DEFAULT_FILTER_N) -> control.TransferFunction:
    """Continuous transfer function of the filtered PID controller."""
    s = control.tf("s")
    c = control.tf([gains.kp], [1])
    if gains.ki:
        c = c + gains.ki / s
    if gains.kd:
        tf_ = derivative_filter_time(gains, n)
        c = c + gains.kd * s / (tf_ * s + 1)
    return control.minreal(c, verbose=False) if gains.ki or gains.kd else c


class PIDController:
    """Stateful discrete PID controller.

    Args:
        gains: Parallel-form gains.
        dt: Sample time in seconds.
        filter_n: Derivative filter coefficient ``N``.
        u_min, u_max: Optional actuator limits. When the output saturates,
            the integrator is frozen if integrating would push further into
            saturation (conditional integration anti-windup).
        derivative_on_measurement: If True the derivative acts on ``-y``
            instead of ``e`` (avoids derivative kick on setpoint steps).
    """

    def __init__(
        self,
        gains: PIDGains,
        dt: float,
        filter_n: float = DEFAULT_FILTER_N,
        u_min: float | None = None,
        u_max: float | None = None,
        derivative_on_measurement: bool = False,
    ) -> None:
        if dt <= 0:
            raise ValueError("dt must be positive")
        if u_min is not None and u_max is not None and u_min >= u_max:
            raise ValueError("u_min must be smaller than u_max")
        self.gains = gains
        self.dt = dt
        self.filter_n = filter_n
        self.u_min = u_min
        self.u_max = u_max
        self.derivative_on_measurement = derivative_on_measurement
        self._tf = derivative_filter_time(gains, filter_n)
        self.reset()

    def reset(self) -> None:
        self.integral = 0.0
        self.derivative = 0.0
        self._prev_signal = 0.0  # previous e (or -y) for the derivative

    def _saturate(self, u: float) -> float:
        if self.u_max is not None and u > self.u_max:
            return self.u_max
        if self.u_min is not None and u < self.u_min:
            return self.u_min
        return u

    def update(self, setpoint: float, measurement: float) -> float:
        """Compute the control signal for the current sample."""
        g, dt = self.gains, self.dt
        e = setpoint - measurement

        # Filtered derivative, backward Euler: Tf*dD/dt + D = Kd * d(sig)/dt
        sig = -measurement if self.derivative_on_measurement else e
        if g.kd:
            self.derivative = (
                self._tf * self.derivative + g.kd * (sig - self._prev_signal)
            ) / (self._tf + dt)
        self._prev_signal = sig

        candidate_integral = self.integral + g.ki * e * dt
        u_unsat = g.kp * e + candidate_integral + self.derivative
        u = self._saturate(u_unsat)

        # Conditional integration: only accept the new integral state when it
        # does not drive the actuator deeper into saturation.
        saturated_high = u_unsat > u and e > 0
        saturated_low = u_unsat < u and e < 0
        if not (saturated_high or saturated_low):
            self.integral = candidate_integral
        else:
            u = self._saturate(g.kp * e + self.integral + self.derivative)
        return u


def clip_gains(
    gains: PIDGains, lower: PIDGains, upper: PIDGains
) -> tuple[PIDGains, bool]:
    """Clip each gain to ``[lower, upper]``; returns (clipped, was_clipped)."""
    raw = np.array([gains.kp, gains.ki, gains.kd])
    lo = np.array([lower.kp, lower.ki, lower.kd])
    hi = np.array([upper.kp, upper.ki, upper.kd])
    clipped = np.clip(raw, lo, hi)
    return PIDGains(*map(float, clipped)), bool(np.any(clipped != raw))
