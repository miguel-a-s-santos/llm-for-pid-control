"""Run the LLM supervisor on the benchmark plants.

Starting from a classical tuning (Ziegler-Nichols closed loop by default),
the supervisor iterates with the chosen backend until the specifications are
met or the iteration budget runs out. Every run is logged as JSON (prompts'
inputs, LLM diagnoses, guardrail decisions, metrics) and plotted.

Examples::

    # Offline, no API key needed (rule-based stand-in for the LLM)
    python experiments/llm_supervisor.py --backend heuristic

    # Claude (ANTHROPIC_API_KEY or `ant auth login`)
    python experiments/llm_supervisor.py --backend anthropic

    # Gemini through its OpenAI-compatible endpoint (GEMINI_API_KEY)
    python experiments/llm_supervisor.py --backend gemini            # gemini-3.8-flash

    # Local model through Ollama
    python experiments/llm_supervisor.py --backend ollama --model <ollama-model>

    # Local model through LM Studio or llama.cpp (first loaded model is used)
    python experiments/llm_supervisor.py --backend lmstudio
    python experiments/llm_supervisor.py --backend llamacpp

    # Several repetitions to measure run-to-run variability
    python experiments/llm_supervisor.py --backend anthropic --runs 5

Figure labels are in Spanish because they are meant for the final slides.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from llm.prompts import PROMPT_STYLES  # noqa: E402
from llm.providers import make_client  # noqa: E402
from llm.supervisor import BENCHMARK_SPECS, Guardrails, LLMSupervisor, SupervisionResult  # noqa: E402
from pid.controller import PIDGains  # noqa: E402
from pid.evaluation import evaluate_gains  # noqa: E402
from pid.plant import benchmark_plants  # noqa: E402
from pid.tuning import classical_tunings  # noqa: E402


def plot_run(result: SupervisionResult, plant, path: Path) -> None:
    records = [r for r in result.records if r.metrics is not None]
    spec = BENCHMARK_SPECS[plant.name]
    fig, axes = plt.subplots(2, 2, figsize=(11, 7))

    # (a) step responses: initial vs best
    ax = axes[0, 0]
    for it, label, color in (
        (0, "Inicial (Ziegler-Nichols)", "#d62728"),
        (result.best_iteration, f"Mejor (iteración {result.best_iteration})", "#1f77b4"),
    ):
        g = next(r for r in result.records if r.iteration == it).gains
        ev = evaluate_gains(plant, PIDGains(**g))
        ax.plot(ev.servo.t, ev.servo.y, color=color, label=label)
    ax.axhline(1.0, color="k", ls="--", lw=0.8)
    ax.axhspan(0.98, 1.02, color="0.85", alpha=0.6)
    ax.set_title("Respuesta al escalón")
    ax.set_xlabel("Tiempo [s]")
    ax.set_ylabel("y(t)")
    ax.legend(fontsize=8)
    ax.grid(alpha=0.3)

    # (b)-(d) metric evolution
    its = [r.iteration for r in records]
    for ax, key, lim, title in (
        (axes[0, 1], "overshoot_pct", spec.max_overshoot_pct, "Sobreimpulso Mp [%]"),
        (axes[1, 0], "settling_time", spec.max_settling_time, "Tiempo de establecimiento ts [s]"),
        (axes[1, 1], "max_sensitivity", spec.max_sensitivity, "Sensibilidad máxima Ms"),
    ):
        vals = [min(r.metrics[key], 1e3) for r in records]
        ax.plot(its, vals, "o-", color="#1f77b4")
        if lim is not None:
            ax.axhline(lim, color="#2ca02c", ls="--", label="Especificación")
        rejected = [r.iteration for r in result.records if r.status == "rejected"]
        for x in rejected:
            ax.axvline(x, color="#d62728", alpha=0.3, lw=3)
        ax.set_title(title)
        ax.set_xlabel("Iteración")
        ax.grid(alpha=0.3)
        ax.legend(fontsize=8)
    fig.suptitle(
        f"Supervisor {result.backend} ({result.model}) — {plant.description}\n"
        f"barras rojas = propuestas rechazadas por los resguardos",
        fontsize=10,
    )
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def main(argv: list[str] | None = None) -> list[SupervisionResult]:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--backend", default="heuristic",
                        choices=["heuristic", "anthropic", "openai", "gemini", "ollama", "lmstudio", "llamacpp"])
    parser.add_argument("--model", default=None, help="model id (required for openai; optional for local servers)")
    parser.add_argument("--effort", default="medium", help="Claude effort level (anthropic backend)")
    parser.add_argument("--reasoning-effort", default=None,
                        help="reasoning_effort for OpenAI-compatible backends (Gemini: minimal|low|medium|high)")
    parser.add_argument("--plants", nargs="*", default=list(BENCHMARK_SPECS))
    parser.add_argument("--initial", default="ZN-CL", choices=["ZN-CL", "ZN-OL", "TL"])
    parser.add_argument("--prompt-style", default="expert", choices=PROMPT_STYLES)
    parser.add_argument("--max-iterations", type=int, default=10)
    parser.add_argument("--runs", type=int, default=1)
    parser.add_argument("--reveal-model", action="store_true",
                        help="give the LLM the plant transfer function (default: black box)")
    parser.add_argument("--keep-going", action="store_true",
                        help="do not stop as soon as the specifications are met")
    parser.add_argument("--out", type=Path, default=ROOT / "results" / "supervisor")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    if args.backend == "anthropic":
        kwargs = {"effort": args.effort}
    elif args.backend == "heuristic":
        kwargs = {}
    else:
        kwargs = {"reasoning_effort": args.reasoning_effort}
    client = make_client(args.backend, args.model, **kwargs)
    tag = re.sub(r"[^A-Za-z0-9_.-]+", "-", f"{args.backend}_{client.model}_{args.prompt_style}")
    plants = benchmark_plants()
    results = []
    for name in args.plants:
        plant = plants[name]
        initial = classical_tunings(plant)[args.initial]["gains"]
        for run in range(1, args.runs + 1):
            sup = LLMSupervisor(
                client,
                BENCHMARK_SPECS[name],
                Guardrails.around(initial),
                prompt_style=args.prompt_style,
                max_iterations=args.max_iterations,
                stop_when_met=not args.keep_going,
                reveal_model=args.reveal_model,
                verbose=not args.quiet,
            )
            if not args.quiet:
                print(f"=== {name} run {run} ({tag}) ===")
            res = sup.run(plant, initial)
            stem = args.out / tag / f"{name}_run{run}"
            res.save(stem.with_suffix(".json"))
            plot_run(res, plant, stem.with_suffix(".png"))
            best = res.best
            print(
                f"{name} run {run}: stop={res.stop_reason}, iterations_to_spec="
                f"{res.iterations_to_spec}, best it={best.iteration} {PIDGains(**best.gains)}, "
                f"violations={best.violations or 'none'}, rejected={res.n_rejected}"
            )
            results.append(res)
    return results


if __name__ == "__main__":
    main()
