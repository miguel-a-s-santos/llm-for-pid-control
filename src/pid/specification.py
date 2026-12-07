"""Closed-loop performance specifications and how far a design is from them."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class Specification:
    max_overshoot_pct: float | None = 10.0
    max_settling_time: float | None = None
    max_rise_time: float | None = None
    max_steady_state_error: float | None = 0.02
    max_sensitivity: float | None = 2.0
    min_gain_margin: float | None = None
    min_phase_margin_deg: float | None = None

    def as_dict(self) -> dict[str, float | None]:
        return asdict(self)

    def violations(self, m: dict[str, Any]) -> list[str]:
        out = []
        if not m.get("stable", True):
            out.append("closed loop unstable")

        def gt(key: str, limit: float | None, label: str, unit: str = "") -> None:
            v = m.get(key)
            if limit is not None and (v is None or math.isnan(v) or v > limit):
                out.append(f"{label} = {_fmt(v)}{unit} > {limit:g}{unit}")

        def lt(key: str, limit: float | None, label: str, unit: str = "") -> None:
            v = m.get(key)
            if limit is not None and (v is None or math.isnan(v) or v < limit):
                out.append(f"{label} = {_fmt(v)}{unit} < {limit:g}{unit}")

        gt("overshoot_pct", self.max_overshoot_pct, "Mp", " %")
        gt("settling_time", self.max_settling_time, "ts", " s")
        gt("rise_time", self.max_rise_time, "tr", " s")
        if self.max_steady_state_error is not None:
            v = abs(m.get("steady_state_error", math.nan))
            if math.isnan(v) or v > self.max_steady_state_error:
                out.append(f"|ess| = {_fmt(v)} > {self.max_steady_state_error:g}")
        gt("max_sensitivity", self.max_sensitivity, "Ms")
        lt("gain_margin", self.min_gain_margin, "GM")
        lt("phase_margin_deg", self.min_phase_margin_deg, "PM", " deg")
        return out

    def violation_score(self, m: dict[str, Any]) -> float:
        """Sum of relative excesses over the limits (0 when the spec is met)."""
        if not m.get("stable", True):
            return math.inf

        def excess(v: float | None, lim: float | None, upper: bool = True) -> float:
            if lim is None:
                return 0.0
            if v is None or math.isnan(v):
                return math.inf
            if math.isinf(v):
                return 1e3 if (v > 0) == upper else 0.0
            rel = (v - lim) / abs(lim) if upper else (lim - v) / abs(lim)
            return max(0.0, rel)

        ess = m.get("steady_state_error")
        return (
            excess(m.get("overshoot_pct"), self.max_overshoot_pct)
            + excess(m.get("settling_time"), self.max_settling_time)
            + excess(m.get("rise_time"), self.max_rise_time)
            + excess(abs(ess) if ess is not None else None, self.max_steady_state_error)
            + excess(m.get("max_sensitivity"), self.max_sensitivity)
            + excess(m.get("gain_margin"), self.min_gain_margin, upper=False)
            + excess(m.get("phase_margin_deg"), self.min_phase_margin_deg, upper=False)
        )


#: Specifications used in the experiments. They are feasible: a numerical
#: optimiser finds PID gains meeting each of them (see docs).
BENCHMARK_SPECS: dict[str, Specification] = {
    "fopdt_thermal": Specification(max_overshoot_pct=10, max_settling_time=15,
                                   max_steady_state_error=0.02, max_sensitivity=2.0),
    "sopdt_underdamped": Specification(max_overshoot_pct=10, max_settling_time=10,
                                       max_steady_state_error=0.02, max_sensitivity=2.0),
    "third_order_lag": Specification(max_overshoot_pct=10, max_settling_time=8,
                                     max_steady_state_error=0.02, max_sensitivity=2.0),
}


def _fmt(v: Any) -> str:
    if v is None:
        return "n/a"
    if isinstance(v, float) and math.isinf(v):
        return "inf"
    return f"{v:.4g}"


