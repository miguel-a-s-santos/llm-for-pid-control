"""Iterative LLM supervisor for PID tuning, with numerical guardrails.

Architecture (agent-in-the-loop)::

    [plant G(s)] -> [simulate PID] -> [metrics + margins] -> [LLM]
          ^                                                    |
          +---- [guardrails: bounds, rate limit, stability] <--+

Each iteration:

1. The current controller's metrics, the specifications and the full history
   are sent to the LLM (``llm.prompts``).
2. The LLM answers with a diagnosis and new gains (JSON).
3. Guardrails clip the gains to absolute bounds and to a maximum change per
   iteration, then reject proposals that give an unstable loop or a maximum
   sensitivity above a hard limit. Rejected proposals are never simulated
   as the new controller; the reason is fed back to the LLM.
4. Accepted gains are simulated and become the current controller.

The loop stops when the specifications are met (if ``stop_when_met``), when
the LLM declares ``done`` with the specifications met, or after
``max_iterations``.
"""

from __future__ import annotations

import json
import math
import time
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from pid.controller import PIDGains, clip_gains
from pid.evaluation import evaluate_gains
from pid.plant import Plant
from pid.stability import is_closed_loop_stable, stability_margins

from .prompts import build_user_prompt, system_prompt
from .providers import LLMClient


# ------------------------------------------------------------ specification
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


# --------------------------------------------------------------- guardrails
@dataclass
class Guardrails:
    lower: PIDGains = field(default_factory=lambda: PIDGains(0.0, 0.0, 0.0))
    upper: PIDGains = field(default_factory=lambda: PIDGains(50.0, 20.0, 50.0))
    max_change_factor: float = 3.0       # each gain within [old/f, old*f]
    max_sensitivity_hard: float = 3.0    # reject proposals with Ms above this
    require_stable: bool = True

    @classmethod
    def around(cls, gains: PIDGains, scale: float = 5.0, **kwargs) -> "Guardrails":
        """Bounds as a multiple of a reference controller (e.g. Ziegler-Nichols)."""
        upper = PIDGains(
            max(gains.kp * scale, 1e-3), max(gains.ki * scale, 1e-3), max(gains.kd * scale, 1e-3)
        )
        return cls(upper=upper, **kwargs)

    def describe(self) -> dict[str, Any]:
        lo, hi = self.lower, self.upper
        return {
            "bounds": (
                f"{lo.kp:g} <= Kp <= {hi.kp:.4g}, {lo.ki:g} <= Ki <= {hi.ki:.4g}, "
                f"{lo.kd:g} <= Kd <= {hi.kd:.4g}"
            ),
            "max_change_factor": self.max_change_factor,
            "max_sensitivity_hard": self.max_sensitivity_hard,
        }

    def rate_limit(self, old: PIDGains, new: PIDGains) -> tuple[PIDGains, bool]:
        f = self.max_change_factor
        out, changed = [], False
        for o, n in zip((old.kp, old.ki, old.kd), (new.kp, new.ki, new.kd)):
            if o > 0:
                lim = min(max(n, o / f), o * f)
                changed |= lim != n
                out.append(lim)
            else:
                out.append(n)  # a gain that was zero may be switched on freely
        return PIDGains(*out), changed

    def check(self, plant: Plant, old: PIDGains, proposal: PIDGains) -> tuple[PIDGains | None, str, str]:
        """Return (gains to apply or None, status, note)."""
        notes = []
        g, rate_clipped = self.rate_limit(old, proposal)
        if rate_clipped:
            notes.append(f"change limited to a factor of {self.max_change_factor:g}")
        g, bound_clipped = clip_gains(g, self.lower, self.upper)
        if bound_clipped:
            notes.append("clipped to the gain bounds")
        status = "clipped" if notes else "accepted"
        if self.require_stable and not is_closed_loop_stable(plant, g):
            return None, "rejected", "; ".join(notes + ["closed loop would be UNSTABLE"])
        ms = stability_margins(plant, g).max_sensitivity
        if ms > self.max_sensitivity_hard:
            return None, "rejected", "; ".join(
                notes + [f"Ms = {ms:.3g} exceeds the hard limit {self.max_sensitivity_hard:g}"]
            )
        if notes:
            notes.insert(0, f"applied Kp={g.kp:.4g}, Ki={g.ki:.4g}, Kd={g.kd:.4g}")
        return g, status, "; ".join(notes)


# ----------------------------------------------------------------- records
@dataclass
class IterationRecord:
    iteration: int
    status: str                       # initial | accepted | clipped | rejected | error
    gains: dict[str, float]           # gains in force after this iteration's decision
    proposed: dict[str, float] | None = None
    metrics: dict[str, Any] | None = None
    violations: list[str] = field(default_factory=list)
    note: str = ""
    diagnosis: str = ""
    reasoning: str = ""
    expected_effect: str = ""
    llm_done: bool = False
    latency_s: float = 0.0
    input_tokens: int | None = None
    output_tokens: int | None = None

    @property
    def meets_spec(self) -> bool:
        return self.metrics is not None and not self.violations


@dataclass
class SupervisionResult:
    plant: str
    backend: str
    model: str
    prompt_style: str
    spec: dict[str, Any]
    guardrails: dict[str, Any]
    initial_gains: dict[str, float]
    records: list[IterationRecord]
    best_iteration: int
    stop_reason: str
    wall_time_s: float

    @property
    def best(self) -> IterationRecord:
        return next(r for r in self.records if r.iteration == self.best_iteration)

    @property
    def iterations_to_spec(self) -> int | None:
        for r in self.records:
            if r.meets_spec:
                return r.iteration
        return None

    @property
    def n_llm_calls(self) -> int:
        return sum(1 for r in self.records if r.status != "initial")

    @property
    def n_rejected(self) -> int:
        return sum(1 for r in self.records if r.status == "rejected")

    @property
    def n_clipped(self) -> int:
        return sum(1 for r in self.records if r.status == "clipped")

    def to_dict(self) -> dict[str, Any]:
        d = asdict(self)
        d["summary"] = {
            "best_gains": self.best.gains,
            "best_metrics": self.best.metrics,
            "best_meets_spec": self.best.meets_spec,
            "iterations_to_spec": self.iterations_to_spec,
            "llm_calls": self.n_llm_calls,
            "rejected": self.n_rejected,
            "clipped": self.n_clipped,
        }
        return d

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(_json_safe(self.to_dict()), indent=2, ensure_ascii=False))


def _json_safe(obj: Any) -> Any:
    if isinstance(obj, float):
        return obj if math.isfinite(obj) else ("inf" if obj > 0 else "-inf" if obj < 0 else None)
    if isinstance(obj, dict):
        return {k: _json_safe(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_json_safe(v) for v in obj]
    return obj


def score(record: IterationRecord, spec: Specification) -> tuple[float, float]:
    """Ranking key for the best controller: smallest total relative spec
    violation (0 if met), then lowest IAE."""
    if record.metrics is None:
        return (math.inf, math.inf)
    iae = record.metrics.get("iae", math.inf)
    return (spec.violation_score(record.metrics), iae if math.isfinite(iae) else math.inf)


# ---------------------------------------------------------------- supervisor
class LLMSupervisor:
    def __init__(
        self,
        client: LLMClient,
        spec: Specification,
        guardrails: Guardrails,
        prompt_style: str = "expert",
        max_iterations: int = 10,
        stop_when_met: bool = True,
        reveal_model: bool = False,
        dt: float = 0.01,
        verbose: bool = False,
    ) -> None:
        self.client = client
        self.spec = spec
        self.guardrails = guardrails
        self.prompt_style = prompt_style
        self.max_iterations = max_iterations
        self.stop_when_met = stop_when_met
        self.reveal_model = reveal_model
        self.dt = dt
        self.verbose = verbose

    def _plant_description(self, plant: Plant) -> str:
        if self.reveal_model:
            return (f"{plant.description}. Transfer function G(s) = "
                    f"{list(plant.num)}/{list(plant.den)} * exp(-{plant.delay:g} s).")
        return (f"{plant.description} (black box: only closed-loop measurements are available). "
                f"Static gain approximately {plant.dc_gain:.3g}.")

    def _log(self, msg: str) -> None:
        if self.verbose:
            print(msg, flush=True)

    def _evaluate(self, plant: Plant, gains: PIDGains) -> tuple[dict, list[str]]:
        metrics = evaluate_gains(plant, gains, dt=self.dt).metrics
        return metrics, self.spec.violations(metrics)

    def run(self, plant: Plant, initial: PIDGains) -> SupervisionResult:
        t_start = time.perf_counter()
        system = system_prompt(self.prompt_style)
        spec_d = self.spec.as_dict()
        guard_d = self.guardrails.describe()

        metrics, viol = self._evaluate(plant, initial)
        records = [IterationRecord(0, "initial", initial.as_dict(), metrics=metrics,
                                   violations=viol, note="initial controller")]
        current, current_metrics = initial, metrics
        feedback: str | None = None
        last_ok = True
        stop_reason = "max_iterations"
        self._log(f"[0] initial {initial} violations={viol}")

        for it in range(1, self.max_iterations + 1):
            if self.stop_when_met and not records_violations(records, current):
                stop_reason = "spec_met"
                break
            user = build_user_prompt(
                iteration=it,
                max_iterations=self.max_iterations,
                plant_description=self._plant_description(plant),
                spec=spec_d,
                history=[_history_entry(r) for r in records],
                guardrails=guard_d,
                feedback=feedback,
            )
            context = {
                "current_gains": current.as_dict(),
                "current_metrics": current_metrics,
                "spec": spec_d,
                "last_status_ok": last_ok,
                "iteration": it,
            }
            try:
                reply = self.client.propose(system, user, context)
            except Exception as exc:  # network errors, invalid JSON, refusals
                records.append(IterationRecord(it, "error", current.as_dict(),
                                               note=f"LLM call failed: {exc}"))
                feedback = "Your previous answer could not be used (invalid or missing). Answer with the JSON object only."
                last_ok = False
                self._log(f"[{it}] error: {exc}")
                continue

            d = reply.data
            proposal = PIDGains(d["kp"], d["ki"], d["kd"])
            applied, status, note = self.guardrails.check(plant, current, proposal)
            rec = IterationRecord(
                iteration=it,
                status=status,
                gains=(applied or current).as_dict(),
                proposed=proposal.as_dict(),
                note=note,
                diagnosis=d.get("diagnosis", ""),
                reasoning=d.get("reasoning", ""),
                expected_effect=d.get("expected_effect", ""),
                llm_done=bool(d.get("done", False)),
                latency_s=reply.latency_s,
                input_tokens=reply.input_tokens,
                output_tokens=reply.output_tokens,
            )
            if applied is None:
                feedback = f"Proposal Kp={proposal.kp:.4g}, Ki={proposal.ki:.4g}, Kd={proposal.kd:.4g} was rejected: {note}. The previous controller is still in force."
                last_ok = False
            else:
                rec.metrics, rec.violations = self._evaluate(plant, applied)
                current, current_metrics = applied, rec.metrics
                feedback = f"Your proposal was applied with modifications: {note}." if status == "clipped" else None
                last_ok = True
            records.append(rec)
            self._log(f"[{it}] {status} {proposal} -> violations={rec.violations} {note}")

            if rec.llm_done and applied is not None and rec.meets_spec:
                stop_reason = "llm_done"
                break
        else:
            if not records_violations(records, current):
                stop_reason = "spec_met"

        evaluated = [r for r in records if r.metrics is not None]
        best = min(evaluated, key=lambda r: score(r, self.spec))
        return SupervisionResult(
            plant=plant.name,
            backend=getattr(self.client, "name", "?"),
            model=getattr(self.client, "model", "?"),
            prompt_style=self.prompt_style,
            spec=spec_d,
            guardrails={**guard_d, "upper": self.guardrails.upper.as_dict()},
            initial_gains=initial.as_dict(),
            records=records,
            best_iteration=best.iteration,
            stop_reason=stop_reason,
            wall_time_s=time.perf_counter() - t_start,
        )


def records_violations(records: list[IterationRecord], current: PIDGains) -> list[str] | None:
    """Violations of the latest evaluated record whose gains are the current ones."""
    for r in reversed(records):
        if r.metrics is not None and r.gains == current.as_dict():
            return r.violations
    return ["not evaluated"]


def _history_entry(r: IterationRecord) -> dict[str, Any]:
    entry = {
        "iteration": r.iteration,
        "status": r.status,
        "gains": r.proposed if r.status == "rejected" and r.proposed else r.gains,
        "metrics": r.metrics,
        "violations": r.violations,
        "note": r.note,
    }
    if r.diagnosis:
        entry["note"] = (f"your diagnosis: {r.diagnosis}. " + (r.note or "")).strip()
    return entry
