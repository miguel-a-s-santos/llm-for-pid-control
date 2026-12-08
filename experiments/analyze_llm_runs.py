"""Post-hoc analysis of the LLM supervision logs produced by compare_methods.py.

Reads the per-run JSON logs in ``results/comparison/logs`` and the summary CSVs,
and writes extra tables and figures (labels in Spanish) that look inside the
runs: per-run outcomes, search behaviour of the LLM (rejections, repeated
proposals, direction of each gain change), trajectories in the Mp–ts plane,
gain trajectories and robustness of *every* run's final controller (the main
script only checks the median run).

    python experiments/analyze_llm_runs.py [--results results/comparison]
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "experiments"))

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Rectangle  # noqa: E402

from compare_methods import FIXED_STYLE, PALETTE, robustness_scenarios, write_table  # noqa: E402
from pid.controller import PIDGains  # noqa: E402
from pid.evaluation import evaluate_gains  # noqa: E402
from pid.plant import benchmark_plants  # noqa: E402
from pid.specification import BENCHMARK_SPECS  # noqa: E402
from pid.stability import is_closed_loop_stable  # noqa: E402

PLANT_LABEL = {
    "fopdt_thermal": "Térmica (1.er orden + retardo)",
    "sopdt_underdamped": "2.º orden subamortiguado + retardo",
    "third_order_lag": "3.er orden $(s+1)^{-3}$",
}
LLM_COLOR = PALETTE[4]
RUN_STYLE = {1: ("o", "-"), 2: ("s", "--"), 3: ("^", "-.")}
STATUS = {"ok": "#008a17", "fail": "#bdbdbd", "unstable": "#ec4647"}
TEXT = "#191919"
MUTED = "#666666"


def load_runs(log_dir: Path) -> dict[str, dict[str, list[dict]]]:
    """{tag: {plant: [run dicts sorted by run index]}}"""
    out: dict[str, dict[str, list[dict]]] = defaultdict(lambda: defaultdict(list))
    for f in sorted(log_dir.glob("*/*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        d["run"] = int(f.stem.rsplit("run", 1)[1])
        out[f.parent.name][d["plant"]].append(d)
    for tag in out:
        for p in out[tag]:
            out[tag][p].sort(key=lambda d: d["run"])
    return out


def read_csv(path: Path) -> list[dict]:
    with path.open(encoding="utf-8") as fh:
        return list(csv.DictReader(fh))


def gains_tuple(g: dict) -> tuple[float, float, float]:
    return (round(g["kp"], 4), round(g["ki"], 4), round(g["kd"], 4))


def violation(spec, metrics: dict | None) -> float:
    return math.inf if metrics is None else spec.violation_score(metrics)


def behaviour(run: dict, spec) -> dict:
    """Search-behaviour statistics of one supervision run."""
    recs = run["records"]
    seen = {gains_tuple(recs[0]["gains"])}
    current = recs[0]
    cur_score = violation(spec, current["metrics"])
    n_prop = rejected = repeated = improved = worsened = 0
    signs = {k: [0, 0, 0] for k in ("kp", "ki", "kd")}   # down, same, up
    tokens = latency = 0.0
    for r in recs[1:]:
        tokens += (r.get("input_tokens") or 0) + (r.get("output_tokens") or 0)
        latency += r.get("latency_s") or 0.0
        prop = r["proposed"]
        if prop is None:
            continue
        n_prop += 1
        for k in signs:
            ref = current["gains"][k]
            rel = (prop[k] - ref) / ref if ref else 0.0
            signs[k][0 if rel < -0.005 else 2 if rel > 0.005 else 1] += 1
        if r["status"] == "rejected":
            rejected += 1
            continue
        key = gains_tuple(r["gains"])
        if key in seen:
            repeated += 1
        seen.add(key)
        s = violation(spec, r["metrics"])
        if s < cur_score - 1e-9:
            improved += 1
        elif s > cur_score + 1e-9:
            worsened += 1
        current, cur_score = r, s
    best = recs[run["best_iteration"]]
    m = best["metrics"]
    return {
        "run": run["run"], "best_iteration": run["best_iteration"],
        "kp": best["gains"]["kp"], "ki": best["gains"]["ki"], "kd": best["gains"]["kd"],
        "overshoot_pct": m["overshoot_pct"], "settling_time": m["settling_time"],
        "max_sensitivity": m["max_sensitivity"], "iae": m["iae"],
        "violation": spec.violation_score(m), "meets_spec": not spec.violations(m),
        "violations": "; ".join(spec.violations(m)) or "—",
        "proposals": n_prop, "rejected": rejected, "repeated": repeated,
        "evaluated": sum(1 for r in recs if r["metrics"] is not None),
        "improved": improved, "worsened": worsened,
        "kp_down": signs["kp"][0], "kp_up": signs["kp"][2],
        "ki_down": signs["ki"][0], "ki_same": signs["ki"][1], "ki_up": signs["ki"][2],
        "kd_down": signs["kd"][0], "kd_up": signs["kd"][2],
        "tokens": tokens, "latency_s": latency, "wall_time_s": run.get("wall_time_s", 0.0),
    }


# --------------------------------------------------------------------------- figures

def style_axes(ax):
    ax.grid(alpha=0.25)
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(colors=MUTED)


def plot_mp_ts(plants, llm_runs, heur_runs, nominal, path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(15, 5.2))
    for ax, name in zip(axes, plants):
        spec = BENCHMARK_SPECS[name]
        ts_max = 3.2 * spec.max_settling_time
        mp_max = 70
        clip = lambda ts, mp: (min(ts, ts_max * 0.98), min(mp, mp_max * 0.98))  # noqa: E731
        ax.add_patch(Rectangle((0, 0), spec.max_settling_time, spec.max_overshoot_pct,
                               color="#008a17", alpha=0.10, lw=0))
        ax.text(spec.max_settling_time * 0.04, spec.max_overshoot_pct * 0.55, "zona que\ncumple",
                fontsize=8, color="#008a17")
        for run in llm_runs[name]:
            pts = [clip(r["metrics"]["settling_time"], r["metrics"]["overshoot_pct"])
                   for r in run["records"] if r["metrics"] is not None]
            mk, ls = RUN_STYLE[run["run"]]
            xs, ys = zip(*pts)
            ax.plot(xs, ys, color=LLM_COLOR, ls=ls, lw=1.2, alpha=0.75, marker=mk, ms=5,
                    mec="white", mew=0.8)
            b = run["records"][run["best_iteration"]]["metrics"]
            bx, by = clip(b["settling_time"], b["overshoot_pct"])
            ax.plot(bx, by, marker=mk, ms=11, color=LLM_COLOR, mec=TEXT, mew=1.2, zorder=5)
        for run in heur_runs.get(name, []):
            pts = [clip(r["metrics"]["settling_time"], r["metrics"]["overshoot_pct"])
                   for r in run["records"] if r["metrics"] is not None]
            xs, ys = zip(*pts)
            ax.plot(xs, ys, color=FIXED_STYLE["Heurístico (reglas)"][0], ls=":", lw=1.6,
                    marker="D", ms=4, mec="white", mew=0.6)
        for meth, mk in (("ZN lazo cerrado", "P"), ("Tyreus-Luyben", "X"), ("Óptimo numérico", "*")):
            row = next(r for r in nominal if r["plant"] == name and r["method"] == meth)
            x, y = clip(float(row["settling_time"]), float(row["overshoot_pct"]))
            ax.plot(x, y, marker=mk, ms=14 if mk == "*" else 11, color=FIXED_STYLE[meth][0],
                    mec="white", mew=1, zorder=6, ls="none")
        if name == "fopdt_thermal":
            ax.annotate("las 3 corridas del LLM\nterminan en ZN (sin mejora)", (19, 57),
                        xytext=(22, 40), fontsize=8, color=TEXT,
                        arrowprops=dict(arrowstyle="->", color=MUTED, lw=0.8))
        ax.set_xlim(0, ts_max)
        ax.set_ylim(-2, mp_max)
        ax.set_xlabel("Tiempo de establecimiento ts [s]")
        ax.set_title(PLANT_LABEL[name], fontsize=11)
        style_axes(ax)
    axes[0].set_ylabel("Sobreimpulso Mp [%]")
    handles = [
        Line2D([], [], color=LLM_COLOR, ls=RUN_STYLE[k][1], marker=RUN_STYLE[k][0],
               label=f"LLM Qwen3-4B, corrida {k}") for k in (1, 2, 3)
    ] + [
        Line2D([], [], color=LLM_COLOR, marker="o", ms=10, mec=TEXT, ls="none",
               label="Mejor controlador de la corrida"),
        Line2D([], [], color=FIXED_STYLE["Heurístico (reglas)"][0], ls=":", marker="D",
               label="Heurístico (reglas)"),
        Line2D([], [], color=FIXED_STYLE["ZN lazo cerrado"][0], marker="P", ls="none",
               ms=10, label="ZN lazo cerrado (punto de partida)"),
        Line2D([], [], color=FIXED_STYLE["Tyreus-Luyben"][0], marker="X", ls="none",
               ms=10, label="Tyreus-Luyben"),
        Line2D([], [], color=FIXED_STYLE["Óptimo numérico"][0], marker="*", ls="none",
               ms=13, label="Óptimo numérico"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=4, fontsize=9, frameon=False)
    fig.suptitle("Trayectoria de cada corrida en el plano Mp–ts (valores fuera de escala, en el borde)",
                 fontsize=12)
    fig.tight_layout(rect=(0, 0.11, 1, 0.95))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_gains(plants, llm_runs, heur_runs, nominal, path: Path) -> None:
    fig, axes = plt.subplots(3, 3, figsize=(14, 10), sharex=True)
    labels = {"kp": "Kp", "ki": "Ki", "kd": "Kd"}
    for i, name in enumerate(plants):
        opt = next(r for r in nominal if r["plant"] == name and r["method"] == "Óptimo numérico")
        for j, k in enumerate(("kp", "ki", "kd")):
            ax = axes[i, j]
            for run in llm_runs[name]:
                mk, ls = RUN_STYLE[run["run"]]
                recs = run["records"]
                ax.plot([r["iteration"] for r in recs], [r["gains"][k] for r in recs],
                        color=LLM_COLOR, ls=ls, lw=1.6, marker=mk, ms=4, mec="white", mew=0.6)
                rej = [r for r in recs if r["status"] == "rejected"]
                ax.plot([r["iteration"] for r in rej], [r["proposed"][k] for r in rej], ls="none",
                        marker="x", ms=7, color="#ec4647", mew=1.6)
            for run in heur_runs.get(name, []):
                recs = run["records"]
                ax.plot([r["iteration"] for r in recs], [r["gains"][k] for r in recs],
                        color=FIXED_STYLE["Heurístico (reglas)"][0], ls=":", lw=1.8)
            ax.axhline(float(opt[k]), color=FIXED_STYLE["Óptimo numérico"][0], ls="--", lw=1.2)
            style_axes(ax)
            if i == 0:
                ax.set_title(labels[k], fontsize=12)
            if j == 0:
                ax.set_ylabel(PLANT_LABEL[name].split(" (")[0].replace("$(s+1)^{-3}$", ""), fontsize=10)
            if i == 2:
                ax.set_xlabel("Iteración")
    handles = [Line2D([], [], color=LLM_COLOR, ls=RUN_STYLE[k][1], marker=RUN_STYLE[k][0],
                      label=f"LLM, corrida {k}") for k in (1, 2, 3)] + [
        Line2D([], [], color="#ec4647", marker="x", ls="none", mew=1.6,
               label="Propuesta rechazada por el resguardo (Ms > 3)"),
        Line2D([], [], color=FIXED_STYLE["Heurístico (reglas)"][0], ls=":", label="Heurístico (reglas)"),
        Line2D([], [], color=FIXED_STYLE["Óptimo numérico"][0], ls="--", label="Óptimo numérico"),
    ]
    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=9, frameon=False)
    fig.suptitle("Ganancias aplicadas en cada iteración (iteración 0 = Ziegler-Nichols)", fontsize=12)
    fig.tight_layout(rect=(0, 0.06, 1, 0.97))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_outcomes(plants, per_run, nominal, path: Path) -> None:
    """Dot plot: final spec violation of each method / LLM run, per plant."""
    methods = ["ZN lazo cerrado", "Tyreus-Luyben", "Heurístico (reglas)", "LLM (3 corridas)",
               "Óptimo numérico"]
    colors = {m: FIXED_STYLE.get(m, (LLM_COLOR,))[0] for m in methods}
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.4), sharey=True)
    for ax, name in zip(axes, plants):
        for y, meth in enumerate(methods):
            if meth.startswith("LLM"):
                vals = [(r["violation"], RUN_STYLE[r["run"]][0], (r["run"] - 2) * 0.22)
                        for r in per_run[name]]
            else:
                row = next(r for r in nominal if r["plant"] == name and r["method"] == meth)
                g = PIDGains(float(row["kp"]), float(row["ki"]), float(row["kd"]))
                ev = evaluate_gains(benchmark_plants()[name], g)
                vals = [(BENCHMARK_SPECS[name].violation_score(ev.metrics), "o", 0.0)]
            for v, mk, dy in vals:
                ax.plot(min(v, 5) + 0.01, y + dy, marker=mk, ms=9, color=colors[meth], mec="white",
                        mew=1, ls="none")
                zero = v < 1e-9
                ax.annotate("cumple" if zero else (f"{v:.2f}" if v < 5 else "> 5"),
                            (min(v, 5) + 0.01, y + dy), textcoords="offset points",
                            xytext=(8, 0) if zero else (-8, 0), ha="left" if zero else "right",
                            va="center",
                            fontsize=7.5, color=MUTED)
        ax.axvline(0.01, color="#008a17", lw=1.2)
        ax.set_xscale("symlog", linthresh=0.1)
        ax.set_xlim(0, 6)
        ax.set_yticks(range(len(methods)), methods)
        ax.set_ylim(-0.6, len(methods) - 0.4)
        ax.set_xlabel("Violación relativa de las especificaciones (0 = cumple)")
        ax.set_title(PLANT_LABEL[name], fontsize=11)
        style_axes(ax)
    fig.suptitle("Resultado final por método y por corrida del LLM (○ □ △ = corridas 1, 2, 3)",
                 fontsize=12)
    fig.tight_layout(rect=(0, 0, 1, 0.92))
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_robustness(plants, rob_rows, path: Path) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(16, 5.2))
    for ax, name in zip(axes, plants):
        rows = [r for r in rob_rows if r["plant"] == name]
        methods = list(dict.fromkeys(r["method"] for r in rows))
        scen = list(dict.fromkeys(r["scenario"] for r in rows))
        for i, m in enumerate(methods):
            for j, s in enumerate(scen):
                r = next(x for x in rows if x["method"] == m and x["scenario"] == s)
                state = "ok" if r["meets_spec"] else ("fail" if r["stable"] else "unstable")
                ax.add_patch(Rectangle((j + 0.04, i + 0.06), 0.92, 0.88, color=STATUS[state], lw=0))
                txt = "inestable" if state == "unstable" else f"Mp {r['overshoot_pct']:.0f} %"
                ax.text(j + 0.5, i + 0.5, txt, ha="center", va="center", fontsize=8,
                        color="white" if state != "fail" else TEXT)
        ax.set_xlim(0, len(scen))
        ax.set_ylim(len(methods), 0)
        ax.set_xticks([j + 0.5 for j in range(len(scen))],
                      [s.replace(" y retardo", "\n+ retardo").replace("Retardo", "Retardo\n")
                       for s in scen], fontsize=8)
        ax.set_yticks([i + 0.5 for i in range(len(methods))], methods if ax is axes[0] else [],
                      fontsize=9)
        ax.tick_params(length=0)
        for sp in ax.spines.values():
            sp.set_visible(False)
        ax.set_title(PLANT_LABEL[name], fontsize=11)
    handles = [Patch(color=STATUS["ok"], label="Estable y cumple"),
               Patch(color=STATUS["fail"], label="Estable, no cumple"),
               Patch(color=STATUS["unstable"], label="Inestable")]
    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=9, frameon=False)
    fig.suptitle("Robustez ante errores de modelado (controlador final de cada método y de cada corrida del LLM)",
                 fontsize=12)
    fig.tight_layout(rect=(0, 0.06, 1, 0.94))
    fig.savefig(path, dpi=150)
    plt.close(fig)


# --------------------------------------------------------------------------- ablations

BASELINE = "_expert_black-box"
CONFIGS = [("expert", "black-box"), ("expert", "revealed"), ("minimal", "black-box"), ("minimal", "revealed")]
INFO_LABEL = {"black-box": "caja negra", "revealed": "FT revelada"}


def parse_tag(tag: str) -> tuple[str, str]:
    _, style, info = tag.rsplit("_", 2)
    return style, info


def config_order(tag: str) -> int:
    try:
        return CONFIGS.index(parse_tag(tag))
    except ValueError:
        return len(CONFIGS)


def config_label(tag: str) -> str:
    style, info = parse_tag(tag)
    return f"{style} · {INFO_LABEL.get(info, info)}"


def config_slug(tag: str) -> str:
    style, info = parse_tag(tag)
    return f"{style}_{info}"


def write_ablation(all_per_run, all_rob, heur, nominal, out: Path) -> None:
    tags = sorted(all_per_run, key=config_order)
    plants = list(all_per_run[tags[0]])
    rows = []
    for p in plants:
        for tag in tags:
            rs = all_per_run[tag][p]
            rob = [r for r in all_rob[tag] if r["plant"] == p and r["method"].startswith("LLM")]
            props = max(1, sum(r["proposals"] for r in rs))
            rows.append({
                "plant": p, "config": config_label(tag), "runs": len(rs),
                "success": sum(r["meets_spec"] for r in rs),
                "violation_min": min(r["violation"] for r in rs),
                "violation_mean": statistics.mean(r["violation"] for r in rs),
                "iae_mean": statistics.mean(r["iae"] for r in rs),
                "iae_sd": statistics.stdev([r["iae"] for r in rs]) if len(rs) > 1 else None,
                "best_iter_zero": sum(r["best_iteration"] == 0 for r in rs),
                "rejected_pct": 100 * sum(r["rejected"] for r in rs) / props,
                "repeated": sum(r["repeated"] for r in rs),
                "ki_down_pct": 100 * sum(r["ki_down"] for r in rs) / props,
                "unstable": sum(not r["stable"] for r in rob),
                "rob_cases": len(rob),
                "tokens_run": statistics.mean(r["tokens"] for r in rs),
                "wall_run": statistics.mean(r["wall_time_s"] for r in rs),
            })
    for r in rows:
        r["unstable_txt"] = f"{r['unstable']}/{r['rob_cases']}"
    write_table(rows, [
        ("Planta", "plant"), ("Configuración", "config"), ("Corridas", "runs"), ("Cumplen", "success"),
        ("Violación mín.", "violation_min"), ("Violación media", "violation_mean"),
        ("IAE medio", "iae_mean"), ("IAE desv.", "iae_sd"), ("Corridas sin mejorar ZN", "best_iter_zero"),
        ("% rechazadas", "rejected_pct"), ("Repetidas", "repeated"),
        ("% propuestas que bajan Ki", "ki_down_pct"), ("Inestables en robustez", "unstable_txt"),
        ("Tokens/corrida", "tokens_run"), ("Tiempo/corrida [s]", "wall_run"),
    ], out / "ablaciones")

    # Figure: final violation of every run, per configuration, with references
    fig, axes = plt.subplots(1, len(plants), figsize=(15, 4.6), sharey=True)
    ref = {"ZN lazo cerrado (inicio)": FIXED_STYLE["ZN lazo cerrado"],
           "Heurístico (reglas)": FIXED_STYLE["Heurístico (reglas)"],
           "Tyreus-Luyben": FIXED_STYLE["Tyreus-Luyben"]}
    for ax, name in zip(axes, plants):
        spec = BENCHMARK_SPECS[name]
        for meth, (c, ls) in ref.items():
            key = meth.replace(" (inicio)", "")
            row = next(r for r in nominal if r["plant"] == name and r["method"] == key)
            g = PIDGains(float(row["kp"]), float(row["ki"]), float(row["kd"]))
            v = spec.violation_score(evaluate_gains(benchmark_plants()[name], g).metrics)
            ax.axvline(min(v, 5) + 0.01, color=c, ls=ls, lw=1.6)
        for y, tag in enumerate(tags):
            for r in all_per_run[tag][name]:
                v, mk = r["violation"], RUN_STYLE[r["run"]][0]
                dy = (r["run"] - 2) * 0.2
                ax.plot(min(v, 5) + 0.01, y + dy, marker=mk, ms=9, color=LLM_COLOR, mec="white",
                        mew=1, ls="none")
                ax.annotate(f"{v:.2f}" if v < 5 else "> 5", (min(v, 5) + 0.01, y + dy),
                            textcoords="offset points", xytext=(-8, 0), ha="right", va="center",
                            fontsize=7.5, color=MUTED)
        ax.axvline(0.01, color="#008a17", lw=1.2)
        ax.set_xscale("symlog", linthresh=0.1)
        ax.set_xlim(0, 6)
        ax.set_yticks(range(len(tags)), [config_label(t) for t in tags])
        ax.set_ylim(len(tags) - 0.5, -0.5)
        ax.set_xlabel("Violación relativa (0 = cumple)")
        ax.set_title(PLANT_LABEL[name], fontsize=11)
        style_axes(ax)
    handles = [Line2D([], [], color=LLM_COLOR, marker=RUN_STYLE[k][0], ls="none", ms=8,
                      label=f"LLM, corrida {k}") for k in (1, 2, 3)] + [
        Line2D([], [], color=c, ls=ls, label=m) for m, (c, ls) in ref.items()] + [
        Line2D([], [], color="#008a17", label="Cumple (violación 0)")]
    fig.legend(handles=handles, loc="lower center", ncol=7, fontsize=8.5, frameon=False)
    fig.suptitle("Ablaciones con Qwen3-4B: estilo de prompt × información sobre la planta", fontsize=12)
    fig.tight_layout(rect=(0, 0.07, 1, 0.94))
    fig.savefig(out / "ablaciones.png", dpi=150)
    plt.close(fig)


# --------------------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--results", type=Path, default=ROOT / "results" / "comparison")
    ap.add_argument("--out", type=Path, default=None)
    args = ap.parse_args(argv)
    base_out = args.out or args.results / "analisis_llm"
    base_out.mkdir(parents=True, exist_ok=True)

    runs = load_runs(args.results / "logs")
    heur = runs.pop("heuristic", {})
    nominal = read_csv(args.results / "desempeno_nominal.csv")
    robust_main = read_csv(args.results / "robustez.csv")
    bench = benchmark_plants()

    all_per_run, all_rob = {}, {}
    for tag, llm_runs in sorted(runs.items(), key=lambda kv: config_order(kv[0])):
        out = base_out if tag.endswith(BASELINE) else base_out / "configuraciones" / config_slug(tag)
        out.mkdir(parents=True, exist_ok=True)
        plants = [p for p in ("fopdt_thermal", "sopdt_underdamped", "third_order_lag") if p in llm_runs]
        per_run = {p: [behaviour(r, BENCHMARK_SPECS[p]) for r in llm_runs[p]] for p in plants}
        heur_beh = {p: [behaviour(r, BENCHMARK_SPECS[p]) for r in heur.get(p, [])] for p in plants}

        # Table 1: per-run outcome
        rows = [{"plant": p, **r} for p in plants for r in per_run[p]]
        write_table(rows, [
            ("Planta", "plant"), ("Corrida", "run"), ("Mejor iter.", "best_iteration"),
            ("Kp", "kp"), ("Ki", "ki"), ("Kd", "kd"), ("Mp [%]", "overshoot_pct"),
            ("ts [s]", "settling_time"), ("Ms", "max_sensitivity"), ("IAE", "iae"),
            ("Violación", "violation"), ("Cumple", "meets_spec"), ("Especificaciones violadas", "violations"),
        ], out / "corridas_llm")

        # Table 2: search behaviour (LLM per run + heuristic)
        brows = []
        for p in plants:
            for r in heur_beh[p]:
                brows.append({"plant": p, "who": "Heurístico (reglas)", **r})
            for r in per_run[p]:
                brows.append({"plant": p, "who": f"LLM corrida {r['run']}", **r})
        for b in brows:
            b.update(kp_dir=f"{b['kp_down']}/{b['kp_up']}",
                     ki_dir=f"{b['ki_down']}/{b['ki_same']}/{b['ki_up']}",
                     kd_dir=f"{b['kd_down']}/{b['kd_up']}")
        write_table(brows, [
            ("Planta", "plant"), ("Supervisor", "who"), ("Propuestas", "proposals"),
            ("Rechazadas", "rejected"), ("Ensayos en planta", "evaluated"),
            ("Repetidas", "repeated"), ("Mejoran", "improved"), ("Empeoran", "worsened"),
            ("Kp ↓/↑", "kp_dir"), ("Ki ↓/=/↑", "ki_dir"), ("Kd ↓/↑", "kd_dir"),
            ("Tokens", "tokens"), ("Latencia [s]", "latency_s"),
        ], out / "comportamiento_busqueda")

        # Robustness of every LLM run's final controller
        rob_rows = []
        for p in plants:
            spec = BENCHMARK_SPECS[p]
            controllers = [(m, None) for m in ("ZN lazo cerrado", "Tyreus-Luyben", "Heurístico (reglas)")]
            controllers += [(f"LLM corrida {r['run']}", PIDGains(r["kp"], r["ki"], r["kd"])) for r in per_run[p]]
            controllers += [("Óptimo numérico", None)]
            for meth, g in controllers:
                if g is None:   # reuse the main script's numbers
                    for r in robust_main:
                        if r["plant"] == p and r["method"] == meth:
                            rob_rows.append({"plant": p, "method": meth, "scenario": r["scenario"],
                                             "stable": r["stable"] == "True",
                                             "overshoot_pct": float(r["overshoot_pct"]),
                                             "settling_time": float(r["settling_time"]),
                                             "iae": float(r["iae"]),
                                             "meets_spec": r["meets_spec"] == "True"})
                    continue
                for scen, plant in robustness_scenarios(bench[p]).items():
                    stable = is_closed_loop_stable(plant, g)
                    em = evaluate_gains(plant, g).metrics if stable else {}
                    rob_rows.append({"plant": p, "method": meth, "scenario": scen, "stable": stable,
                                     "overshoot_pct": em.get("overshoot_pct", math.nan),
                                     "settling_time": em.get("settling_time", math.inf),
                                     "iae": em.get("iae", math.inf),
                                     "meets_spec": bool(stable and not spec.violations(em))})
        write_table(rob_rows, [
            ("Planta", "plant"), ("Método", "method"), ("Escenario", "scenario"), ("Estable", "stable"),
            ("Mp [%]", "overshoot_pct"), ("ts [s]", "settling_time"), ("IAE", "iae"), ("Cumple", "meets_spec"),
        ], out / "robustez_todas_corridas")

        # Aggregated LLM summary per plant
        agg = []
        for p in plants:
            rs = per_run[p]
            agg.append({
                "plant": p, "runs": len(rs), "success": sum(r["meets_spec"] for r in rs),
                "violation_min": min(r["violation"] for r in rs),
                "violation_mean": statistics.mean(r["violation"] for r in rs),
                "iae_mean": statistics.mean(r["iae"] for r in rs),
                "iae_sd": statistics.stdev([r["iae"] for r in rs]) if len(rs) > 1 else None,
                "best_iter_zero": sum(r["best_iteration"] == 0 for r in rs),
                "rejected_pct": 100 * sum(r["rejected"] for r in rs) / max(1, sum(r["proposals"] for r in rs)),
                "repeated": sum(r["repeated"] for r in rs),
                "improved_pct": 100 * sum(r["improved"] for r in rs)
                / max(1, sum(r["improved"] + r["worsened"] for r in rs)),
                "ki_down_pct": 100 * sum(r["ki_down"] for r in rs) / max(1, sum(r["proposals"] for r in rs)),
                "tokens_run": statistics.mean(r["tokens"] for r in rs),
                "wall_run": statistics.mean(r["wall_time_s"] for r in rs),
            })
        write_table(agg, [
            ("Planta", "plant"), ("Corridas", "runs"), ("Cumplen", "success"),
            ("Violación mín.", "violation_min"), ("Violación media", "violation_mean"),
            ("IAE medio", "iae_mean"), ("IAE desv.", "iae_sd"),
            ("Corridas sin mejorar ZN", "best_iter_zero"), ("% rechazadas", "rejected_pct"),
            ("Propuestas repetidas", "repeated"), ("% pasos que mejoran", "improved_pct"),
            ("% propuestas que bajan Ki", "ki_down_pct"), ("Tokens/corrida", "tokens_run"),
            ("Tiempo/corrida [s]", "wall_run"),
        ], out / "resumen_llm")

        plot_mp_ts(plants, llm_runs, heur, nominal, out / "trayectorias_mp_ts.png")
        plot_gains(plants, llm_runs, heur, nominal, out / "ganancias_por_iteracion.png")
        plot_outcomes(plants, per_run, nominal, out / "resultado_por_corrida.png")
        plot_robustness(plants, rob_rows, out / "robustez_mapa.png")
        all_per_run[tag], all_rob[tag] = per_run, rob_rows
        print(f"{tag}: tables and figures written to {out}")

    if len(all_per_run) > 1:
        write_ablation(all_per_run, all_rob, heur, nominal, base_out)


if __name__ == "__main__":
    main()
