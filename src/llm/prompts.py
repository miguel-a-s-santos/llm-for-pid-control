"""Structured prompts for the LLM PID supervisor.

Design choices (following ControlAgent, Guo et al. 2024, and AgenticControl,
Narimani & Emami 2025):

* The LLM never computes metrics: the simulator measures them and the
  prompt hands them over as numbers. The LLM only reasons about them.
* The answer is a fixed JSON object (diagnosis, reasoning, new gains), so it
  can be validated and logged.
* The full iteration history is included, so the LLM can see which changes
  helped and which did not (in-context feedback).
* Guardrail rejections are reported back verbatim, so the LLM can correct
  itself on the next iteration.

Two prompt styles are available for the ablation study:

* ``"expert"``: includes a short PID tuning knowledge base and asks for an
  explicit step-by-step diagnosis before proposing gains.
* ``"minimal"``: only the task, the data and the output format.
"""

from __future__ import annotations

import json
import math
import re
from typing import Any

PROMPT_STYLES = ("expert", "minimal")

# JSON schema of the answer. Kept simple so that every provider's
# structured-output mode accepts it.
RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "diagnosis": {
            "type": "string",
            "description": "Short diagnosis of the current closed-loop response.",
        },
        "reasoning": {
            "type": "string",
            "description": "Step-by-step justification of the proposed change.",
        },
        "kp": {"type": "number", "description": "Proposed proportional gain."},
        "ki": {"type": "number", "description": "Proposed integral gain."},
        "kd": {"type": "number", "description": "Proposed derivative gain."},
        "expected_effect": {
            "type": "string",
            "description": "What the change should do to the metrics.",
        },
        "done": {
            "type": "boolean",
            "description": "True if the current gains already meet every specification and no change is needed.",
        },
    },
    "required": ["diagnosis", "reasoning", "kp", "ki", "kd", "expected_effect", "done"],
    "additionalProperties": False,
}

_BASE_ROLE = """You are a control engineer supervising the tuning of a PID controller.
At each iteration you receive the measured step response metrics of the closed loop
and the history of earlier attempts. You propose new controller gains.

The controller is a parallel PID: u = Kp*e + Ki*integral(e) + Kd*de/dt, with a
first-order derivative filter (N = 10) and the derivative acting on the measurement.
All metrics are computed by a numerical simulator: trust them, do not recompute them.

Answer only with the JSON object described by the response schema."""

_EXPERT_KNOWLEDGE = """
PID tuning knowledge (Åström & Hägglund, 2006):
- Increasing Kp: faster rise, more overshoot, lower stability margins.
- Increasing Ki: removes steady-state error faster and improves load-disturbance
  rejection, but adds overshoot and oscillation; too much Ki gives slow oscillations.
- Increasing Kd: adds damping and can reduce overshoot, but amplifies noise and,
  in plants with dead time, too much Kd destabilises the loop.
- Gain margin (GM) < 2 or phase margin (PM) < 30 deg or Ms > 2 indicates poor robustness.
- An oscillatory response that does not settle usually needs lower Kp and Ki.
- A slow, overdamped response with no overshoot usually needs higher Kp and/or Ki.
- Change the gains gradually (typically 10-50 % per iteration) and learn from the history:
  if a change made things worse, move in the opposite direction or change another gain.

Before proposing gains, reason step by step:
1. Compare each metric with its specification and list the violations.
2. Identify the dominant problem (oscillation, sluggishness, steady-state error, robustness).
3. Decide which gain(s) to change, in which direction and by how much, using the history."""


def system_prompt(style: str = "expert") -> str:
    if style not in PROMPT_STYLES:
        raise ValueError(f"unknown prompt style '{style}', expected one of {PROMPT_STYLES}")
    return _BASE_ROLE + ("\n" + _EXPERT_KNOWLEDGE if style == "expert" else "")


def _num(x: float | None, digits: int = 4) -> str:
    if x is None:
        return "n/a"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, float) and math.isinf(x):
        return "not reached" if x > 0 else "-inf"
    if isinstance(x, float) and math.isnan(x):
        return "n/a"
    return f"{x:.{digits}g}"


METRIC_LABELS = {
    "overshoot_pct": "Overshoot Mp [%]",
    "rise_time": "Rise time tr (10-90 %) [s]",
    "settling_time": "Settling time ts (2 % band) [s]",
    "steady_state_error": "Steady-state error ess",
    "iae": "IAE",
    "itae": "ITAE",
    "max_abs_u": "Peak control effort max|u|",
    "disturbance_iae": "Load-disturbance IAE",
    "gain_margin": "Gain margin GM (absolute)",
    "phase_margin_deg": "Phase margin PM [deg]",
    "max_sensitivity": "Max sensitivity Ms",
}


def format_metrics(metrics: dict[str, Any]) -> str:
    lines = []
    for key, label in METRIC_LABELS.items():
        if key in metrics:
            lines.append(f"  - {label}: {_num(metrics[key])}")
    return "\n".join(lines)


def format_spec(spec: dict[str, Any]) -> str:
    rules = {
        "max_overshoot_pct": "Overshoot Mp <= {} %",
        "max_settling_time": "Settling time ts <= {} s",
        "max_rise_time": "Rise time tr <= {} s",
        "max_steady_state_error": "|ess| <= {}",
        "max_sensitivity": "Ms <= {}",
        "min_gain_margin": "GM >= {}",
        "min_phase_margin_deg": "PM >= {} deg",
    }
    return "\n".join(
        f"  - {rules[k].format(_num(v))}" for k, v in spec.items() if k in rules and v is not None
    )


def build_user_prompt(
    *,
    iteration: int,
    max_iterations: int,
    plant_description: str,
    spec: dict[str, Any],
    history: list[dict[str, Any]],
    guardrails: dict[str, Any],
    feedback: str | None = None,
) -> str:
    """Build the per-iteration user message.

    ``history`` is a list of past iterations, each with ``gains`` (dict),
    ``metrics`` (dict or None), ``status`` and optional ``note``. The last
    accepted entry is the current controller.
    """
    parts = [
        f"Iteration {iteration} of at most {max_iterations}.",
        "",
        "Plant:",
        f"  {plant_description}",
        "",
        "Specifications (all must hold):",
        format_spec(spec),
        "",
        "Safety limits enforced by the supervisor (proposals outside them are clipped or rejected):",
        f"  - Gains must satisfy {guardrails['bounds']}",
        f"  - Each gain may change by at most a factor of {guardrails['max_change_factor']:g} per iteration",
        "  - The closed loop must be stable; proposals with Ms above "
        f"{guardrails['max_sensitivity_hard']:g} are rejected",
        "",
        "History (oldest first):",
    ]
    for h in history:
        g = h["gains"]
        head = (
            f"* Iteration {h['iteration']} [{h['status']}]: "
            f"Kp={_num(g['kp'])}, Ki={_num(g['ki'])}, Kd={_num(g['kd'])}"
        )
        parts.append(head)
        if h.get("note"):
            parts.append(f"  Note: {h['note']}")
        if h.get("metrics"):
            parts.append(format_metrics(h["metrics"]))
            if h.get("violations"):
                parts.append("  Violated specifications: " + "; ".join(h["violations"]))
            else:
                parts.append("  All specifications met.")
    if feedback:
        parts += ["", "Supervisor feedback on your previous proposal:", f"  {feedback}"]
    parts += [
        "",
        "Propose the next gains (Kp, Ki, Kd). If the current controller already meets every "
        "specification, you may set done=true and repeat the current gains.",
    ]
    return "\n".join(parts)


def parse_response(text: str) -> dict[str, Any]:
    """Parse the JSON answer, tolerating code fences, surrounding prose and
    the ``<think>...</think>`` block that local reasoning models emit."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("no JSON object found in the LLM answer") from None
        data = json.loads(text[start : end + 1])
    missing = [k for k in ("kp", "ki", "kd") if k not in data]
    if missing:
        raise ValueError(f"LLM answer is missing fields: {missing}")
    for k in ("kp", "ki", "kd"):
        data[k] = float(data[k])
        if not math.isfinite(data[k]):
            raise ValueError(f"LLM proposed a non-finite {k}")
    data.setdefault("done", False)
    data.setdefault("diagnosis", "")
    data.setdefault("reasoning", "")
    data.setdefault("expected_effect", "")
    return data
