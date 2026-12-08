"""Classical PID baseline on the benchmark plants.

For each benchmark plant this script:

1. Identifies the classical tuning data (ultimate gain/period and the
   process reaction curve).
2. Computes Ziegler-Nichols closed-loop (ZN-CL), Ziegler-Nichols open-loop
   (ZN-OL) and Tyreus-Luyben (TL) gains.
3. Checks closed-loop stability and robustness margins.
4. Simulates a setpoint step (servo test) and a load-disturbance step
   (regulator test) and computes all performance metrics.
5. Writes tables (CSV, JSON, Markdown) and figures to ``results/baseline``.

Usage::

    python experiments/baseline_pid.py [--out results/baseline] [--dt 0.01]

Figure labels are in Spanish because they are meant for the final slides.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from pid.metrics import disturbance_metrics, step_metrics  # noqa: E402
from pid.plant import Plant, benchmark_plants  # noqa: E402
from pid.simulation import SimulationConfig, simulate_closed_loop  # noqa: E402
from pid.stability import stability_margins  # noqa: E402
from pid.tuning import classical_tunings  # noqa: E402

METHOD_LABELS = {
    "ZN-CL": "Ziegler-Nichols (lazo cerrado)",
    "ZN-OL": "Ziegler-Nichols (curva de reacción)",
    "TL": "Tyreus-Luyben",
}
COLORS = {"ZN-CL": "#1f77b4", "ZN-OL": "#d62728", "TL": "#2ca02c"}


def evaluate(plant: Plant, gains, dt: float) -> dict:
    """Servo + regulator tests and margins for one controller."""
    servo = simulate_closed_loop(plant, gains, SimulationConfig(dt=dt, setpoint=1.0))
    regulator = simulate_closed_loop(
        plant, gains, SimulationConfig(dt=dt, setpoint=0.0, disturbance_amplitude=1.0)
    )
    return {
        "servo": servo,
        "regulator": regulator,
        "step": step_metrics(servo.t, servo.y, 1.0, servo.u),
        "disturbance": disturbance_metrics(regulator.t, regulator.y, 1.0),
        "margins": stability_margins(plant, gains),
    }


def _fmt(x) -> str:
    if isinstance(x, bool):
        return "sí" if x else "no"
    if isinstance(x, float):
        if math.isinf(x):
            return "∞"
        return "0" if abs(x) < 5e-4 else f"{x:.3g}"
    return str(x)


def plot_plant(plant: Plant, runs: dict, out_dir: Path) -> list[Path]:
    paths = []
    for test, title, ylab in (
        ("servo", "Respuesta al escalón de referencia", "Salida y(t)"),
        ("regulator", "Rechazo de perturbación de carga (escalón unitario)", "Salida y(t)"),
    ):
        fig, (ax_y, ax_u) = plt.subplots(2, 1, figsize=(9, 6.5), sharex=True,
                                         gridspec_kw={"height_ratios": [2, 1]})
        for method, data in runs.items():
            res = data[test]
            ax_y.plot(res.t, res.y, color=COLORS[method], lw=1.6, label=METHOD_LABELS[method])
            ax_u.plot(res.t, res.u, color=COLORS[method], lw=1.2)
        ref = next(iter(runs.values()))[test]
        ax_y.plot(ref.t, ref.r, "k--", lw=1, label="Referencia r(t)")
        if test == "servo":
            ax_y.axhspan(0.98, 1.02, color="0.85", alpha=0.6, label="Banda ±2 %")
        ax_y.set_ylabel(ylab)
        ax_u.set_ylabel("Control u(t)")
        ax_u.set_xlabel("Tiempo [s]")
        ax_y.set_title(f"{title}\n{plant.description}:  $G(s)={plant.latex()}$")
        ax_y.grid(alpha=0.3)
        ax_u.grid(alpha=0.3)
        ax_y.legend(loc="best", fontsize=9)
        fig.tight_layout()
        path = out_dir / f"{plant.name}_{test}.png"
        fig.savefig(path, dpi=150)
        plt.close(fig)
        paths.append(path)
    return paths


def main(argv: list[str] | None = None) -> list[dict]:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "baseline")
    parser.add_argument("--dt", type=float, default=0.01)
    parser.add_argument("--no-plots", action="store_true")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)

    rows: list[dict] = []
    for plant in benchmark_plants().values():
        tunings = classical_tunings(plant)
        runs = {}
        for method, info in tunings.items():
            gains = info["gains"]
            ev = evaluate(plant, gains, args.dt)
            runs[method] = ev
            row = {"plant": plant.name, "method": method, **gains.as_dict()}
            row.update({f"step_{k}": v for k, v in ev["step"].as_dict().items()})
            row.update({f"dist_{k}": v for k, v in ev["disturbance"].as_dict().items()})
            row.update({f"margin_{k}": v for k, v in ev["margins"].as_dict().items()})
            row.update({f"tuning_{k}": v for k, v in info["source"].items()})
            rows.append(row)
        if not args.no_plots:
            plot_plant(plant, runs, args.out)
        print(f"[ok] {plant.name}")

    # CSV with the union of all keys (tuning_* differ between methods).
    keys: list[str] = []
    for r in rows:
        keys += [k for k in r if k not in keys]
    with open(args.out / "baseline_metrics.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)

    def _json_safe(v):
        return None if isinstance(v, float) and not math.isfinite(v) else v

    with open(args.out / "baseline_metrics.json", "w", encoding="utf-8") as f:
        json.dump([{k: _json_safe(v) for k, v in r.items()} for r in rows], f, indent=2)

    # Markdown summary (Spanish, ready for the slides).
    cols = [
        ("Planta", "plant"), ("Método", "method"),
        ("Kp", "kp"), ("Ki", "ki"), ("Kd", "kd"),
        ("Mp [%]", "step_overshoot_pct"), ("tr [s]", "step_rise_time"),
        ("ts [s]", "step_settling_time"), ("ess", "step_steady_state_error"),
        ("IAE", "step_iae"), ("ITAE", "step_itae"),
        ("IAE pert.", "dist_iae"), ("MG", "margin_gain_margin"),
        ("MF [°]", "margin_phase_margin_deg"), ("Ms", "margin_max_sensitivity"),
        ("Estable", "margin_stable"),
    ]
    lines = ["| " + " | ".join(c for c, _ in cols) + " |",
             "|" + "|".join(" --- " for _ in cols) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(_fmt(r[k]) for _, k in cols) + " |")
    (args.out / "baseline_summary.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))
    return rows


if __name__ == "__main__":
    main()
