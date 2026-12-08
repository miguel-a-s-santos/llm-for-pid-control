# Source code

Two packages, importable once `src/` is on the path (pytest does this through `pyproject.toml`;
the experiment scripts add it themselves).

## `pid/`: simulation and classical control

| Module | Contents |
| --- | --- |
| `plant.py` | `Plant` (rational transfer function plus input dead time), the three benchmark plants (`benchmark_plants()`) and `perturbed()` for robustness tests |
| `controller.py` | `PIDGains`, the discrete parallel `PIDController` (derivative on measurement, filter `Tf = Kd/(10·Kp)`), `pid_tf` |
| `simulation.py` | Fixed-step closed-loop and open-loop simulation; ZOH discretisation with an exact sample delay |
| `metrics.py` | Step metrics (Mp, tr, ts, ess, IAE, ISE, ITAE, control effort) and load-disturbance metrics |
| `stability.py` | Closed-loop poles with Padé, stability test, gain and phase margins, Ms |
| `evaluation.py` | `evaluate_gains()`: servo test, regulator test and margins in one flat metrics dictionary |
| `specification.py` | `Specification` (limits, violations, relative violation score) and `BENCHMARK_SPECS` |
| `tuning.py` | Ziegler-Nichols closed loop and reaction curve, Tyreus-Luyben, `classical_tunings()`, and `optimize_gains()` (multi-start Nelder-Mead) |

## `llm/`: the supervisor

| Module | Contents |
| --- | --- |
| `prompts.py` | System prompts (`expert` and `minimal`), the user prompt with spec, limits and history, the JSON response schema, and `parse_response()` |
| `providers.py` | One interface for all backends: `AnthropicClient`, `OpenAICompatibleClient` (OpenAI, Gemini, Ollama, LM Studio, llama.cpp), `HeuristicClient` (rule-based tuner, offline) and `ScriptedClient` (tests). `make_client(backend, model)` builds one |
| `supervisor.py` | `LLMSupervisor` (the iterative loop), `Guardrails` and `SupervisionResult` / `IterationRecord` (saved as JSON) |

## Minimal example

```python
from pid.plant import benchmark_plants
from pid.specification import BENCHMARK_SPECS
from pid.tuning import classical_tunings
from llm.providers import make_client
from llm.supervisor import LLMSupervisor, Guardrails

plant = benchmark_plants()["third_order_lag"]
spec = BENCHMARK_SPECS["third_order_lag"]
zn = classical_tunings(plant)["ZN-CL"]["gains"]          # starting point

client = make_client("heuristic")                         # or "lmstudio", "gemini", "anthropic", ...
sup = LLMSupervisor(client, spec, Guardrails.around(zn), prompt_style="expert", max_iterations=10)
result = sup.run(plant, zn)
print(result.iterations_to_spec, result.best.gains)       # 6 {'kp': 2.51, 'ki': 0.536, 'kd': 2.18}
```

`src/main.py` is an empty placeholder; the entry points are the scripts in `experiments/`.
