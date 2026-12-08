# Results

Outputs of the scripts in `experiments/`. The folder is git-ignored by default; the files committed
here are the runs reported in the slides (`git add -f` was used to include them).

| Folder | Produced by | Contents |
| --- | --- | --- |
| `baseline/` | `baseline_pid.py` | Classical tunings and their metrics (not committed; regenerate in seconds) |
| `supervisor/` | `llm_supervisor.py` | Single supervisor runs (not committed) |
| `comparison/` | `compare_methods.py` | The reported comparison, run with Qwen3-4B-Instruct-2507 in LM Studio |
| `comparison/analisis_llm/` | `analyze_llm_runs.py` | Post-hoc analysis of the LLM runs and the ablations |

## `comparison/`

| File | Contents |
| --- | --- |
| `resultados.md` | All three tables in one Markdown file |
| `desempeno_nominal.{csv,md}` | Gains and metrics of each method's final controller |
| `estadisticas_supervision.{csv,md}` | Success rate, iterations, rejections, tokens, latency, run-to-run spread |
| `robustez.{csv,md}` | Final controllers under modelling errors |
| `respuesta_<plant>.png`, `convergencia_<plant>.png` | Step responses and convergence of the supervisors |
| `config.json` | Command-line options of the run |
| `logs/<backend>_<model>_<prompt>_<information>/<plant>_run<k>.json` | Every iteration of every run: metrics, LLM diagnosis and reasoning, proposed and applied gains, guardrail decision, tokens and latency |

The LLM logs cover four configurations (`expert` or `minimal` prompt × `black-box` or `revealed`
plant), with 3 runs per plant each: 36 runs in total.
