# Experiments

Each script can be run from the repository root and writes to `results/`. Figure labels are in
Spanish because the figures go into the slides.

## `baseline_pid.py`: stage 1, classical baseline

Tunes each benchmark plant with Ziegler-Nichols (closed loop and reaction curve) and Tyreus-Luyben,
simulates servo and regulator tests, and writes metric tables (CSV, JSON, Markdown) and figures.

```bash
python experiments/baseline_pid.py [--out results/baseline] [--dt 0.01] [--no-plots]
```

## `llm_supervisor.py`: stage 2, single supervisor runs

Runs the supervisor on the benchmark plants with one backend, starting from a classical tuning. It
logs every iteration as JSON and plots the run.

```bash
python experiments/llm_supervisor.py --backend heuristic                 # offline, no key
python experiments/llm_supervisor.py --backend lmstudio                  # local model
python experiments/llm_supervisor.py --backend gemini --runs 5           # repeatability
```

| Option | Default | Meaning |
| --- | --- | --- |
| `--backend` | `heuristic` | `heuristic`, `anthropic`, `openai`, `gemini`, `ollama`, `lmstudio`, `llamacpp` |
| `--model` | backend default | Model id |
| `--plants` | all three | Subset of `fopdt_thermal sopdt_underdamped third_order_lag` |
| `--initial` | `ZN-CL` | Starting tuning: `ZN-CL`, `ZN-OL` or `TL` |
| `--prompt-style` | `expert` | `expert` or `minimal` |
| `--reveal-model` | off | Give the transfer function to the LLM instead of a black box |
| `--max-iterations` | 10 | Closed-loop trials per run |
| `--runs` | 1 | Independent repetitions |
| `--keep-going` | off | Keep iterating after the specification is met |
| `--effort` / `--reasoning-effort` | — | Reasoning effort for Claude / OpenAI-compatible backends |
| `--out` | `results/supervisor` | Output folder |

## `compare_methods.py`: stage 3, comparison of methods

Compares ZN closed loop, ZN reaction curve, Tyreus-Luyben, the rule-based tuner, any number of LLM
configurations and the numerical optimum on every plant. It reports:

1. nominal performance of each final controller;
2. supervision statistics (success rate, iterations to spec, rejected and clipped proposals, tokens,
   latency, run-to-run spread);
3. robustness with +30 % gain, extra dead time, both, and measurement noise;
4. step-response and convergence figures.

```bash
python experiments/compare_methods.py                                     # offline, about 1.5 min
python experiments/compare_methods.py --llm lmstudio --workers 1 --reuse-logs
python experiments/compare_methods.py --llm lmstudio --workers 1 --reuse-logs \
    --prompt-styles expert minimal --information black-box revealed        # ablation grid
```

| Option | Default | Meaning |
| --- | --- | --- |
| `--llm` | none | `backend[:model]`; repeatable |
| `--runs` | 3 | Runs per LLM configuration |
| `--prompt-styles` | `expert` | One or both of `expert minimal` |
| `--information` | `black-box` | One or both of `black-box revealed` |
| `--max-iterations` | 10 | Trial budget per run |
| `--workers` | 5 | Parallel runs per configuration (use 1 for local servers) |
| `--reuse-logs` | off | Load runs whose JSON log already exists (resume) |
| `--plants` | all three | Subset of plants |
| `--no-optimum` | off | Skip the Nelder-Mead reference |
| `--optimizer-evaluations` | 300 | Evaluations per Nelder-Mead start |
| `--noise-std` | 0.01 | Measurement noise for the noise-sensitivity column |
| `--out` | `results/comparison` | Output folder |

## `analyze_llm_runs.py`: stage 4, post-hoc analysis

Reads the JSON logs written by `compare_methods.py` and produces the tables and figures used in the
slides: per-run outcomes, search behaviour (rejections, repeated proposals, direction of each gain
change), trajectories in the Mp–ts plane, gain trajectories, robustness of every run, and the
ablation summary.

```bash
python experiments/analyze_llm_runs.py [--results results/comparison] [--out <folder>]
```

Output goes to `results/comparison/analisis_llm/`. The write-up is in
`docs/resultados_llm_qwen3.md`.
