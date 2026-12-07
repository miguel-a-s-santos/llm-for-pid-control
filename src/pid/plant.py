"""Linear benchmark plants with optional input dead time.

A plant is described by a rational transfer function ``num(s)/den(s)`` and a
pure time delay ``exp(-delay * s)``. The rational part is handled with the
Python Control Systems Library; the delay is kept exact wherever possible
(frequency response, time simulation) and replaced by a Padé approximation
only when a rational model is unavoidable (closed-loop pole computation).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import control
import numpy as np


@dataclass(frozen=True)
class Plant:
    """SISO linear plant ``G(s) = num(s)/den(s) * exp(-delay*s)``.

    Attributes:
        name: Short identifier used in tables and file names.
        num: Numerator coefficients in descending powers of ``s``.
        den: Denominator coefficients in descending powers of ``s``.
        delay: Input dead time in seconds (``>= 0``).
        description: Human-readable description of the process it represents.
        horizon: Suggested simulation horizon in seconds for step tests.
    """

    name: str
    num: tuple[float, ...]
    den: tuple[float, ...]
    delay: float = 0.0
    description: str = ""
    horizon: float = 50.0
    metadata: dict = field(default_factory=dict, compare=False)

    def __post_init__(self) -> None:
        if self.delay < 0:
            raise ValueError("delay must be non-negative")
        if len(self.num) >= len(self.den):
            raise ValueError("plant rational part must be strictly proper")

    # ------------------------------------------------------------------ models
    def rational_tf(self) -> control.TransferFunction:
        """Delay-free rational part of the plant."""
        return control.tf(list(self.num), list(self.den))

    def pade_tf(self, order: int = 6) -> control.TransferFunction:
        """Rational model with the delay replaced by a Padé approximation."""
        g = self.rational_tf()
        if self.delay == 0:
            return g
        num, den = control.pade(self.delay, order)
        return g * control.tf(num, den)

    def frequency_response(self, w: np.ndarray | float) -> np.ndarray:
        """Exact complex frequency response ``G(jw)`` including the delay."""
        w = np.asarray(w, dtype=float)
        s = 1j * w
        g = np.polyval(self.num, s) / np.polyval(self.den, s)
        return g * np.exp(-self.delay * s)

    @property
    def dc_gain(self) -> float:
        return float(self.num[-1] / self.den[-1])

    def latex(self) -> str:
        """LaTeX string of the transfer function, useful for plot titles."""

        def poly(coeffs: tuple[float, ...]) -> str:
            n = len(coeffs) - 1
            terms = []
            for i, c in enumerate(coeffs):
                p = n - i
                if c == 0:
                    continue
                c_str = "" if (abs(c) == 1 and p > 0) else f"{c:g}"
                s_str = "" if p == 0 else ("s" if p == 1 else f"s^{p}")
                terms.append(f"{c_str}{s_str}")
            return " + ".join(terms) if terms else "0"

        expr = rf"\frac{{{poly(self.num)}}}{{{poly(self.den)}}}"
        if self.delay:
            expr += rf"e^{{-{self.delay:g}s}}"
        return expr


# ---------------------------------------------------------------- benchmarks
def first_order_plus_dead_time(
    gain: float, time_constant: float, delay: float, name: str = "fopdt", **kwargs
) -> Plant:
    """``K e^{-L s} / (T s + 1)``."""
    return Plant(name=name, num=(gain,), den=(time_constant, 1.0), delay=delay, **kwargs)


def second_order(
    gain: float,
    natural_frequency: float,
    damping: float,
    delay: float = 0.0,
    name: str = "second_order",
    **kwargs,
) -> Plant:
    """``K wn^2 e^{-L s} / (s^2 + 2 zeta wn s + wn^2)``."""
    wn = natural_frequency
    return Plant(
        name=name,
        num=(gain * wn**2,),
        den=(1.0, 2 * damping * wn, wn**2),
        delay=delay,
        **kwargs,
    )


def benchmark_plants() -> dict[str, Plant]:
    """The three reference plants used throughout the experiments.

    * ``fopdt_thermal``: lag-dominant first order process with dead time,
      typical of thermal and level processes (L/T = 0.2).
    * ``sopdt_underdamped``: lightly damped second order system with a small
      delay, representative of mechanical/servo loops (zeta = 0.3).
    * ``third_order_lag``: the classical ``1/(s+1)^3`` benchmark used in
      the PID literature (Åström & Hägglund, 2006); analytical ``Ku = 8``.
    """
    return {
        "fopdt_thermal": first_order_plus_dead_time(
            gain=1.0,
            time_constant=10.0,
            delay=2.0,
            name="fopdt_thermal",
            description="Proceso térmico de primer orden con retardo",
            horizon=100.0,
        ),
        "sopdt_underdamped": second_order(
            gain=1.0,
            natural_frequency=1.0,
            damping=0.3,
            delay=0.5,
            name="sopdt_underdamped",
            description="Sistema de segundo orden subamortiguado con retardo",
            horizon=60.0,
        ),
        "third_order_lag": Plant(
            name="third_order_lag",
            num=(1.0,),
            den=(1.0, 3.0, 3.0, 1.0),
            description="Sistema de tercer orden (s+1)^-3",
            horizon=40.0,
        ),
    }


def perturbed(
    plant: Plant,
    gain_factor: float = 1.0,
    time_factor: float = 1.0,
    extra_delay: float = 0.0,
    name: str | None = None,
) -> Plant:
    """Plant with modelling errors, for robustness tests.

    ``gain_factor`` scales the static gain, ``time_factor`` scales every time
    constant (``G(s) -> G(time_factor * s)``; < 1 means faster dynamics), and
    ``extra_delay`` adds dead time in seconds.
    """
    n = len(plant.den) - 1
    den = tuple(c * time_factor ** (n - i) for i, c in enumerate(plant.den))
    m = len(plant.num) - 1
    num = tuple(gain_factor * c * time_factor ** (m - i) for i, c in enumerate(plant.num))
    return Plant(
        name=name or f"{plant.name}_perturbed",
        num=num,
        den=den,
        delay=plant.delay * time_factor + extra_delay,
        description=plant.description,
        horizon=plant.horizon * max(1.0, time_factor),
    )
