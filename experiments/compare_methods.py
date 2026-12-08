"""Stage 3: comparison of classical tuning, rule-based and LLM supervision.

For every benchmark plant the script compares:

* Classical rules: Ziegler-Nichols closed loop (ZN-CL), Ziegler-Nichols
  reaction curve (ZN-OL) and Tyreus-Luyben (TL). One identification test each.
* Rule-based supervisor ("Heurístico"): the offline tuner, same loop and
  guardrails as the LLM, starting from ZN-CL.
* LLM supervisor(s): any backends given with ``--llm``, each repeated
  ``--runs`` times, optionally for several prompt styles and information
  levels (ablation).
* Numerical optimum ("Óptimo numérico"): Nelder-Mead search with hundreds of
  simulated experiments. It is the best-case reference, not a fair
  competitor.

It reports four things:

1. Nominal performance of the final controller of each method.
2. Supervision statistics: success rate, iterations to meet the spec, LLM
   calls, rejected/clipped proposals, tokens and latency, run-to-run spread.
3. Robustness: the final controllers on plants with modelling errors
   (gain +30 %, extra dead time, both) and with measurement noise.
4. Figures (Spanish labels): step responses and convergence per plant.

Examples::

    # Offline (no API key): classical vs heuristic vs optimum
    python experiments/compare_methods.py

    # With Claude, 5 runs, both prompt styles
    python experiments/compare_methods.py --llm anthropic --runs 5 --prompt-styles expert minimal

    # With Gemini (default model gemini-3.8-flash; GEMINI_API_KEY), full ablation
    python experiments/compare_methods.py --llm gemini --runs 5 \
        --prompt-styles expert minimal --information black-box revealed

    # Two Gemini models side by side
    python experiments/compare_methods.py --llm gemini:gemini-3.8-flash --llm gemini:gemini-4-argon
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import statistics
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from llm.prompts import PROMPT_STYLES  # noqa: E402
from llm.providers import make_client  # noqa: E402
from llm.supervisor import Guardrails, LLMSupervisor, SupervisionResult  # noqa: E402
from pid.controller import PIDGains  # noqa: E402
from pid.evaluation import evaluate_gains  # noqa: E402
from pid.plant import Plant, benchmark_plants, perturbed  # noqa: E402
from pid.specification import BENCHMARK_SPECS, Specification  # noqa: E402
from pid.stability import is_closed_loop_stable  # noqa: E402
from pid.tuning import classical_tunings, optimize_gains  # noqa: E402

# Validated categorical palette (fixed order) + line styles as secondary encoding.
# Colour follows the method (not its position), so adding LLM variants never
# repaints the other curves.
PALETTE = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17", "#6a4ce2", "#ec4647"]
FIXED_STYLE = {
    "ZN lazo cerrado": (PALETTE[0], "-"),
    "ZN curva de reacción": (PALETTE[1], "--"),
    "Tyreus-Luyben": (PALETTE[2], "-."),
    "Heurístico (reglas)": (PALETTE[3], ":"),
    "Óptimo numérico": (PALETTE[6], (0, (5, 1, 1, 1))),
}
LLM_STYLES = [(PALETTE[4], "-"), (PALETTE[5], "--"), (PALETTE[7], "-."), ("#555555", ":")]


def style_for(method: str, methods: list[str]) -> tuple[str, object]:
    if method in FIXED_STYLE:
        return FIXED_STYLE[method]
    llm = [m for m in methods if m not in FIXED_STYLE]
    return LLM_STYLES[llm.index(method) % len(LLM_STYLES)]


@dataclass
class MethodOutcome:
    """Final controller(s) of one method on one plant."""

    method: str
    family: str                      # classical | heuristic | llm | optimum
    gains: PIDGains                  # representative (median) controller
    experiments: int                 # closed-loop/identification tests used
    runs: list[SupervisionResult] = field(default_factory=list)
    extra: dict = field(default_factory=dict)


# --------------------------------------------------------------- utilities
def fmt(x, digits: int = 3) -> str:
    if x is None:
        return "—"
    if isinstance(x, bool):
        return "sí" if x else "no"
    if isinstance(x, float):
        if math.isnan(x):
            return "—"
        if math.isinf(x):
            return "∞"
        if abs(x) < 5e-4:
            return "0"
        return f"{x:.{digits}g}"
    return str(x)


def write_table(rows: list[dict], columns: list[tuple[str, str]], stem: Path) -> str:
    """Write ``rows`` as CSV (raw values) and Markdown (formatted, Spanish headers)."""
    stem.parent.mkdir(parents=True, exist_ok=True)
    with open(stem.with_suffix(".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([k for _, k in columns])
        for r in rows:
            w.writerow([r.get(k) for _, k in columns])
    lines = ["| " + " | ".join(h for h, _ in columns) + " |",
             "|" + "|".join(" --- " for _ in columns) + "|"]
    for r in rows:
        lines.append("| " + " | ".join(fmt(r.get(k)) for _, k in columns) + " |")
    md = "\n".join(lines) + "\n"
    stem.with_suffix(".md").write_text(md, encoding="utf-8")
    return md


def robustness_scenarios(plant: Plant) -> dict[str, Plant]:
    extra = 0.5 * plant.delay if plant.delay > 0 else 0.3
    return {
        "Nominal": plant,
        "Ganancia +30 %": perturbed(plant, gain_factor=1.3),
        f"Retardo +{extra:g} s": perturbed(plant, extra_delay=extra),
        "Ganancia +30 % y retardo": perturbed(plant, gain_factor=1.3, extra_delay=extra),
    }


def median_run(runs: list[SupervisionResult], spec: Specification) -> SupervisionResult:
    ranked = sorted(runs, key=lambda r: (spec.violation_score(r.best.metrics), r.best.metrics["iae"]))
    return ranked[(len(ranked) - 1) // 2]


# --------------------------------------------------------------- methods
def run_supervisor(client, plant, spec, initial, style, reveal, max_iter, runs, log_dir, tag,
                   workers: int = 1, reuse: bool = False):
    """Run ``runs`` independent supervisions (in parallel threads for remote
    LLMs, whose calls are I/O bound). With ``reuse``, runs whose JSON log
    already exists are loaded instead of re-run, so an interrupted
    experiment can be resumed."""

    def one(k: int) -> SupervisionResult:
        path = log_dir / tag / f"{plant.name}_run{k}.json"
        if reuse and path.exists():
            res = SupervisionResult.load(path)
            print(f"  {tag} run {k}: loaded from log", flush=True)
            return res
        sup = LLMSupervisor(client, spec, Guardrails.around(initial), prompt_style=style,
                            max_iterations=max_iter, reveal_model=reveal)
        res = sup.run(plant, initial)
        res.save(path)
        print(f"  {tag} run {k}: iterations_to_spec={res.iterations_to_spec}, "
              f"best={PIDGains(**res.best.gains)}, rejected={res.n_rejected}, "
              f"errors={sum(r.status == 'error' for r in res.records)}", flush=True)
        return res

    if workers <= 1 or runs == 1:
        return [one(k) for k in range(1, runs + 1)]
    with ThreadPoolExecutor(max_workers=min(workers, runs)) as pool:
        return list(pool.map(one, range(1, runs + 1)))


def collect_methods(plant: Plant, spec: Specification, args, llm_clients) -> list[MethodOutcome]:
    out: list[MethodOutcome] = []
    classical = classical_tunings(plant)
    names = {"ZN-CL": "ZN lazo cerrado", "ZN-OL": "ZN curva de reacción", "TL": "Tyreus-Luyben"}
    for key, label in names.items():
        out.append(MethodOutcome(label, "classical", classical[key]["gains"], experiments=1))
    initial = classical["ZN-CL"]["gains"]
    log_dir = args.out / "logs"

    heur = run_supervisor(make_client("heuristic"), plant, spec, initial, "expert", False,
                          args.max_iterations, 1, log_dir, "heuristic")
    out.append(MethodOutcome("Heurístico (reglas)", "heuristic", PIDGains(**heur[0].best.gains),
                             experiments=1 + sum(1 for r in heur[0].records if r.metrics is not None) - 1,
                             runs=heur))

    for label, client in llm_clients:
        for style in args.prompt_styles:
            for info in args.information:
                reveal = info == "revealed"
                tag = re.sub(r"[^A-Za-z0-9_.-]+", "-", f"{label}_{style}_{info}")
                runs = run_supervisor(client, plant, spec, initial, style, reveal,
                                      args.max_iterations, args.runs, log_dir, tag,
                                      workers=args.workers, reuse=args.reuse_logs)
                rep = median_run(runs, spec)
                name = f"LLM {label}"
                if len(args.prompt_styles) > 1:
                    name += f" [{style}]"
                if len(args.information) > 1:
                    name += f" [{'modelo' if reveal else 'caja negra'}]"
                n_eval = statistics.mean(
                    sum(1 for r in run.records if r.metrics is not None) for run in runs)
                out.append(MethodOutcome(name, "llm", PIDGains(**rep.best.gains),
                                         experiments=round(n_eval), runs=runs))

    if not args.no_optimum:
        starts = [initial, classical["TL"]["gains"],
                  PIDGains(initial.kp * 0.5, initial.ki * 0.25, initial.kd * 0.25)]
        opt = optimize_gains(plant, spec, starts, max_evaluations=args.optimizer_evaluations)
        out.append(MethodOutcome("Óptimo numérico", "optimum", opt.gains, experiments=opt.evaluations))
        print(f"  optimum: {opt.gains} meets_spec={opt.meets_spec} ({opt.evaluations} evaluations)")
    return out


# --------------------------------------------------------------- figures
def plot_steps(plant: Plant, spec: Specification, methods: list[MethodOutcome], path: Path) -> None:
    fig, (ax_y, ax_u) = plt.subplots(2, 1, figsize=(9.5, 7), sharex=True,
                                     gridspec_kw={"height_ratios": [2.2, 1]})
    names = [m.method for m in methods]
    for m in methods:
        ev = evaluate_gains(plant, m.gains)
        c, ls = style_for(m.method, names)
        ax_y.plot(ev.servo.t, ev.servo.y, color=c, ls=ls, lw=2, label=m.method)
        ax_u.plot(ev.servo.t, ev.servo.u, color=c, ls=ls, lw=1.4)
    ax_y.axhline(1.0, color="#555", ls="--", lw=0.8)
    ax_y.axhspan(0.98, 1.02, color="0.88", label="Banda ±2 %")
    if spec.max_overshoot_pct is not None:
        ax_y.axhline(1 + spec.max_overshoot_pct / 100, color="#999", ls=":", lw=1,
                     label=f"Límite Mp = {spec.max_overshoot_pct:g} %")
    if spec.max_settling_time is not None:
        ax_y.axvline(spec.max_settling_time, color="#999", ls=":", lw=1,
                     label=f"Límite ts = {spec.max_settling_time:g} s")
    if spec.max_settling_time is not None:
        ax_y.set_xlim(0, min(plant.horizon, 4 * spec.max_settling_time))
    ax_y.set_ylabel("Salida y(t)")
    ax_u.set_ylabel("Control u(t)")
    ax_u.set_xlabel("Tiempo [s]")
    ax_y.set_title(f"Comparación de métodos — {plant.description}\n$G(s)={plant.latex()}$")
    ax_y.legend(fontsize=8, ncol=2, loc="best")
    for ax in (ax_y, ax_u):
        ax.grid(alpha=0.25)
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_convergence(plant: Plant, spec: Specification, methods: list[MethodOutcome], path: Path) -> None:
    sup = [m for m in methods if m.runs]
    if not sup:
        return
    names = [m.method for m in methods]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    for m in sup:
        c, ls = style_for(m.method, names)
        curves = []
        for run in m.runs:
            best_so_far, xs, ys = math.inf, [], []
            for r in run.records:
                if r.metrics is not None:
                    best_so_far = min(best_so_far, spec.violation_score(r.metrics))
                xs.append(r.iteration)
                ys.append(min(best_so_far, 10.0))
            curves.append((xs, ys))
            if len(m.runs) > 1:
                ax.step(xs, ys, where="post", color=c, alpha=0.25, lw=1)
        n = max(len(x) for x, _ in curves)
        grid = np.full((len(curves), n), np.nan)
        for j, (_, ys) in enumerate(curves):
            grid[j, : len(ys)] = ys
            grid[j, len(ys):] = ys[-1]
        ax.step(range(n), np.nanmedian(grid, axis=0), where="post", color=c, lw=2.2, ls=ls,
                label=m.method + (f" (mediana de {len(m.runs)})" if len(m.runs) > 1 else ""))
    ax.axhline(0, color="#2b2b2b", lw=0.8)
    ax.set_xlabel("Iteración (ensayo en lazo cerrado)")
    ax.set_ylabel("Violación relativa de la especificación\n(mejor hasta ahora, 0 = cumple)")
    ax.set_title(f"Convergencia de los supervisores — {plant.description}")
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(fontsize=8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# --------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--llm", action="append", default=[],
                        help="backend[:model], e.g. anthropic, anthropic:claude-opus-5-5, "
                             "gemini:<id>, openai:<id>, ollama:<id>, lmstudio[:<id>], llamacpp. Repeatable.")
    parser.add_argument("--effort", default="medium", help="Claude effort level")
    parser.add_argument("--reasoning-effort", default=None,
                        help="reasoning_effort for OpenAI-compatible backends (Gemini: minimal|low|medium|high)")
    parser.add_argument("--runs", type=int, default=3, help="repetitions per LLM configuration")
    parser.add_argument("--prompt-styles", nargs="+", default=["expert"], choices=PROMPT_STYLES)
    parser.add_argument("--information", nargs="+", default=["black-box"],
                        choices=["black-box", "revealed"])
    parser.add_argument("--max-iterations", type=int, default=10)
    parser.add_argument("--workers", type=int, default=5,
                        help="parallel LLM runs per configuration (remote backends)")
    parser.add_argument("--reuse-logs", action="store_true",
                        help="load runs whose JSON log already exists (resume an interrupted experiment)")
    parser.add_argument("--plants", nargs="*", default=list(BENCHMARK_SPECS))
    parser.add_argument("--no-optimum", action="store_true")
    parser.add_argument("--optimizer-evaluations", type=int, default=300)
    parser.add_argument("--noise-std", type=float, default=0.01,
                        help="std of the measurement noise for the noise-sensitivity column")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "comparison")
    args = parser.parse_args(argv)

    llm_clients = []
    for item in args.llm:
        backend, _, model = item.partition(":")
        if backend == "anthropic":
            kwargs = {"effort": args.effort}
        elif backend == "heuristic":
            kwargs = {}
        else:
            kwargs = {"reasoning_effort": args.reasoning_effort}
        client = make_client(backend, model or None, **kwargs)
        llm_clients.append((f"{backend}:{client.model}", client))

    plants = benchmark_plants()
    nominal_rows, stats_rows, robust_rows = [], [], []
    for name in args.plants:
        plant, spec = plants[name], BENCHMARK_SPECS[name]
        print(f"=== {name} ===", flush=True)
        methods = collect_methods(plant, spec, args, llm_clients)

        for m in methods:
            ev = evaluate_gains(plant, m.gains)
            met = ev.metrics
            nominal_rows.append({
                "plant": name, "method": m.method, "family": m.family,
                "kp": m.gains.kp, "ki": m.gains.ki, "kd": m.gains.kd,
                "overshoot_pct": met["overshoot_pct"], "rise_time": met["rise_time"],
                "settling_time": met["settling_time"], "iae": met["iae"], "itae": met["itae"],
                "disturbance_iae": met["disturbance_iae"], "max_sensitivity": met["max_sensitivity"],
                "gain_margin": met["gain_margin"], "phase_margin_deg": met["phase_margin_deg"],
                "meets_spec": not spec.violations(met),
                "violation_score": spec.violation_score(met),
                "experiments": m.experiments,
            })
            noisy = evaluate_gains(plant, m.gains, noise_std=args.noise_std, seed=1).servo
            clean_u = ev.servo.u
            for scen, p in robustness_scenarios(plant).items():
                stable = is_closed_loop_stable(p, m.gains)
                em = evaluate_gains(p, m.gains).metrics if stable else {}
                robust_rows.append({
                    "plant": name, "method": m.method, "scenario": scen, "stable": stable,
                    "overshoot_pct": em.get("overshoot_pct", math.nan),
                    "settling_time": em.get("settling_time", math.inf),
                    "iae": em.get("iae", math.inf),
                    "meets_spec": bool(stable and not spec.violations(em)),
                })
            # Control activity caused by measurement noise alone.
            nominal_rows[-1]["noise_u_std"] = float(np.std(noisy.u - clean_u))

            if m.runs:
                its = [r.iterations_to_spec for r in m.runs]
                ok = [i for i in its if i is not None]
                scores = [spec.violation_score(r.best.metrics) for r in m.runs]
                iaes = [r.best.metrics["iae"] for r in m.runs]
                tokens = [sum((x.input_tokens or 0) + (x.output_tokens or 0) for x in r.records)
                          for r in m.runs]
                lat = [sum(x.latency_s for x in r.records) for r in m.runs]
                kps = [r.best.gains["kp"] for r in m.runs]
                stats_rows.append({
                    "plant": name, "method": m.method, "runs": len(m.runs),
                    "success_rate": len(ok) / len(its),
                    "iterations_to_spec_mean": statistics.mean(ok) if ok else None,
                    "iterations_to_spec_sd": statistics.stdev(ok) if len(ok) > 1 else None,
                    "llm_calls_mean": statistics.mean(r.n_llm_calls for r in m.runs),
                    "rejected_mean": statistics.mean(r.n_rejected for r in m.runs),
                    "clipped_mean": statistics.mean(r.n_clipped for r in m.runs),
                    "best_violation_mean": statistics.mean(scores),
                    "best_iae_mean": statistics.mean(iaes),
                    "best_iae_sd": statistics.stdev(iaes) if len(iaes) > 1 else None,
                    "best_kp_cv": (statistics.stdev(kps) / statistics.mean(kps))
                    if len(kps) > 1 and statistics.mean(kps) else None,
                    "tokens_mean": statistics.mean(tokens),
                    "latency_s_mean": statistics.mean(lat),
                })

        plot_steps(plant, spec, methods, args.out / f"respuesta_{name}.png")
        plot_convergence(plant, spec, methods, args.out / f"convergencia_{name}.png")

    md = ["# Resultados de la comparación\n",
          "## 1. Desempeño nominal del controlador final\n",
          write_table(nominal_rows, [
              ("Planta", "plant"), ("Método", "method"), ("Kp", "kp"), ("Ki", "ki"), ("Kd", "kd"),
              ("Mp [%]", "overshoot_pct"), ("tr [s]", "rise_time"), ("ts [s]", "settling_time"),
              ("IAE", "iae"), ("IAE pert.", "disturbance_iae"), ("Ms", "max_sensitivity"),
              ("MF [°]", "phase_margin_deg"), (f"σ(u) por ruido", "noise_u_std"),
              ("Cumple", "meets_spec"), ("Ensayos", "experiments"),
          ], args.out / "desempeno_nominal"),
          "\n## 2. Estadísticas de supervisión\n",
          write_table(stats_rows, [
              ("Planta", "plant"), ("Método", "method"), ("Corridas", "runs"),
              ("Tasa de éxito", "success_rate"), ("Iter. hasta cumplir (media)", "iterations_to_spec_mean"),
              ("Iter. (desv.)", "iterations_to_spec_sd"), ("Llamadas", "llm_calls_mean"),
              ("Rechazadas", "rejected_mean"), ("Recortadas", "clipped_mean"),
              ("Violación final", "best_violation_mean"), ("IAE final", "best_iae_mean"),
              ("IAE (desv.)", "best_iae_sd"), ("CV de Kp", "best_kp_cv"),
              ("Tokens", "tokens_mean"), ("Latencia [s]", "latency_s_mean"),
          ], args.out / "estadisticas_supervision"),
          "\n## 3. Robustez ante errores de modelado\n",
          write_table(robust_rows, [
              ("Planta", "plant"), ("Método", "method"), ("Escenario", "scenario"),
              ("Estable", "stable"), ("Mp [%]", "overshoot_pct"), ("ts [s]", "settling_time"),
              ("IAE", "iae"), ("Cumple", "meets_spec"),
          ], args.out / "robustez"),
          ]
    (args.out / "resultados.md").write_text("\n".join(md), encoding="utf-8")
    config = {k: (str(v) if isinstance(v, Path) else v) for k, v in vars(args).items()}
    (args.out / "config.json").write_text(json.dumps(config, indent=2), encoding="utf-8")
    print(f"\nResults in {args.out}")
    return {"nominal": nominal_rows, "stats": stats_rows, "robustness": robust_rows}


if __name__ == "__main__":
    main()
