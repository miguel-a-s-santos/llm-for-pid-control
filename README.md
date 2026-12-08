# LLM-supervised PID tuning

Can a large language model tune a PID controller the way a control engineer does: read the closed-loop
response, diagnose what is wrong and propose better gains? This repository is the final project for
*Tópicos de Inteligencia Artificial* (2026). It answers that question in simulation. It compares an
LLM supervisor with Ziegler-Nichols, a rule-based tuner and a numerical optimum on three benchmark
plants.

The LLM never acts on the plant in real time. It supervises the **tuning process**. A simulator
measures every candidate controller, the LLM reasons about the numbers and proposes new gains, and
hard guardrails check each proposal before it is applied.

```text
[Plant G(s)] -> [PID simulation] -> [Metrics and margins] -> [LLM supervisor] -> [Guardrails]
      ^                                                                              |
      +-------------------------------- new gains (Kp, Ki, Kd) <---------------------+
```

Code and documentation are in English. The slides, video script, figures and the analysis documents
in `docs/` are in Spanish, the language of the course.

## Main results

All numbers below come from this repository's own simulations (`results/comparison/`), with
**Qwen3-4B-Instruct-2507** running locally in LM Studio. Results from the literature are summarised
separately in the slides.

| | Thermal + delay | 2nd order underdamped | 3rd order `(s+1)^-3` |
| --- | --- | --- | --- |
| Ziegler-Nichols (closed loop) | fails | fails | fails |
| Tyreus-Luyben | fails | fails | fails |
| Rule-based tuner (≤ 10 trials) | fails | fails | **meets spec** (6 iterations) |
| LLM, expert prompt (3 runs, ≤ 10 trials) | 0/3 | 0/3 | 0/3 |
| Numerical optimum (Nelder-Mead) | meets spec (700 sims) | meets spec (644 sims) | meets spec (582 sims) |

Specifications: overshoot ≤ 10 %, settling time ≤ 15 / 10 / 8 s, |e_ss| ≤ 0.02, Ms ≤ 2.

- **0 of 9 runs** of the main configuration meet every specification, and **0 of 36** across the
  ablations (expert or minimal prompt × black-box or revealed transfer function). Two runs come within
  1 to 1.5 s of the settling-time limit.
- The answers are always valid JSON with plausible justifications, but the control reasoning is
  unreliable. On the thermal plant the model says "Ki is low" for 30 proposals in a row, while Ki is
  four times the optimum. It also seldom learns from the iteration history.
- The expert prompt matters most. With the minimal prompt, 14 of 18 runs never improve on
  Ziegler-Nichols. Revealing the transfer function helps on some plants and hurts on others.
- **The guardrails are indispensable.** They blocked every unsafe proposal, including 16 that would
  have made the loop unstable.
- Robustness and nominal performance compete. The numerical optimum sits exactly at Ms = 2 and becomes
  unstable on the 3rd-order plant with +30 % gain and extra delay. The rule-based tuner stays stable in
  every scenario.

Full analysis: [`docs/resultados_llm_qwen3.md`](docs/resultados_llm_qwen3.md). Slides:
[`presentation/slides.pdf`](presentation/slides.pdf).

## Repository layout

| Path | Contents |
| --- | --- |
| [`src/pid/`](src/README.md) | Plants, discrete PID, simulation, metrics, stability, classical tuning, specifications |
| [`src/llm/`](src/README.md) | LLM backends, structured prompts and the iterative supervisor with guardrails |
| [`experiments/`](experiments/README.md) | Command-line scripts for every stage of the study |
| [`results/`](results/README.md) | Outputs of the experiments (tables, figures, JSON logs of every LLM run) |
| [`docs/`](docs/README.md) | Problem statement, design notes, result write-ups and references (Spanish) |
| [`presentation/`](presentation/README.md) | Beamer slides (LaTeX source and PDF) and the video script |
| `tests/` | Unit tests (pytest) |

## Installation

Python 3.10 or newer.

```bash
git clone https://github.com/miguel-a-s-santos/llm-for-pid-control.git
cd llm-for-pid-control
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python -m pytest                                       # 67 tests, about 20 s
```

`anthropic` and `openai` are only needed for the backend you actually use. The offline parts (classical
tuning, rule-based tuner, numerical optimum) need neither of them, and they need no API key.

## Reproducing the study

| Stage | Command | Output |
| --- | --- | --- |
| 1. Classical baseline | `python experiments/baseline_pid.py` | `results/baseline/` |
| 2. Single supervisor runs | `python experiments/llm_supervisor.py --backend heuristic` | `results/supervisor/` |
| 3. Full comparison (offline) | `python experiments/compare_methods.py` | `results/comparison/` |
| 3. Full comparison with an LLM | `python experiments/compare_methods.py --llm lmstudio --workers 1 --reuse-logs` | `results/comparison/` |
| 3. Ablations | add `--prompt-styles expert minimal --information black-box revealed` | `results/comparison/` |
| 4. Post-hoc analysis of LLM runs | `python experiments/analyze_llm_runs.py` | `results/comparison/analisis_llm/` |
| 4. Slides | `cd presentation && latexmk -pdf slides.tex` | `presentation/slides.pdf` |

The offline comparison takes about 1.5 min. Each LLM run with a local 4B model takes about 3.3 min
(10 calls of about 19 s), so the full ablation grid (36 runs) takes about 2 hours on a laptop GPU.
`--reuse-logs` resumes an interrupted experiment from the JSON logs that already exist.
[`experiments/README.md`](experiments/README.md) lists every option.

## LLM backends

| Backend | `--llm` / `--backend` | Credentials | Default model |
| --- | --- | --- | --- |
| Rule-based tuner (no LLM) | `heuristic` | none | — |
| Claude | `anthropic` | `PID_ANTHROPIC_API_KEY` or `ant auth login` | `claude-opus-5-5` |
| Gemini (OpenAI-compatible endpoint) | `gemini` | `GEMINI_API_KEY` | `gemini-3.8-flash` |
| OpenAI | `openai` | `OPENAI_API_KEY` | pass `--model` |
| Ollama | `ollama` | none (`localhost:11434`) | first model listed |
| LM Studio | `lmstudio` | none (`localhost:1234`) | first model loaded |
| llama.cpp `llama-server` | `llamacpp` | none (`localhost:8080`) | first model loaded |

Choose a model with `backend:model`, for example `--llm gemini:gemini-3.8-flash`. `--llm` can be
repeated to compare several models side by side. `LLM_BASE_URL` overrides the address of a local
server.

### Running a local model (no key, no cost)

The reported results use **Qwen3-4B-Instruct-2507, Q4_K_M** (about 2.5 GB; it fits a 6 GB laptop GPU
and has no thinking mode, so its answers are short).

- **LM Studio** (Windows/macOS/Linux): download `qwen3-4b-instruct-2507` (Q4_K_M) and load it with a
  context length of 8192 and maximum GPU offload. Then go to *Developer > Start server* (port 1234) and
  run:

  ```bash
  python experiments/compare_methods.py --llm lmstudio --workers 1 --reuse-logs
  ```

- **llama.cpp**:

  ```bash
  llama-server -hf lmstudio-community/Qwen3-4B-Instruct-2507-GGUF:Q4_K_M -ngl 99 -c 8192 -np 1 --jinja
  python experiments/compare_methods.py --llm llamacpp --workers 1 --reuse-logs
  ```

Use `--workers 1` with local servers, because a single GPU answers one request at a time. Prompts reach
about 2,500 tokens, so give the server a context of at least 8192 tokens. Local answers are capped at
2048 tokens and any `<think>` block is discarded. If the server rejects the JSON schema, the client
falls back to plain JSON mode.

### Cloud keys

For Gemini, create a key in Google AI Studio and export it as `GEMINI_API_KEY`. A Gemini app
subscription does not include API credit: the API is billed through the Google Cloud project linked to
the key. In a Claude Code cloud environment, the key can instead be stored as a network secret for
`generativelanguage.googleapis.com` and used with `LLM_KEY_FROM_PROXY=1`, so the key never enters the
session.

## Experimental design

**Benchmark plants**

| Name | Transfer function | Represents | Specification (ts) |
| --- | --- | --- | --- |
| `fopdt_thermal` | `e^{-2s} / (10s + 1)` | Lag-dominant thermal or level process | ≤ 15 s |
| `sopdt_underdamped` | `e^{-0.5s} / (s^2 + 0.6s + 1)` | Lightly damped servo or mechanical loop (ζ = 0.3) | ≤ 10 s |
| `third_order_lag` | `1 / (s + 1)^3` | Classical PID benchmark (Ku = 8) | ≤ 8 s |

All three plants also require overshoot ≤ 10 %, |e_ss| ≤ 0.02 and Ms ≤ 2. No classical rule meets
these specifications on any plant, and a numerical search shows that they are achievable.

**Methods compared.** All supervisors start from Ziegler-Nichols closed loop and have the same budget
of 10 closed-loop trials.

- *Classical rules*: Ziegler-Nichols closed loop and reaction curve, and Tyreus-Luyben (one
  identification test each).
- *Rule-based tuner* (`heuristic`): fixed rules of thumb with the same loop and guardrails as the LLM.
  It is the "expert system without an LLM" reference.
- *LLM supervisor*: 3 independent runs per plant and configuration.
- *Numerical optimum*: multi-start Nelder-Mead with hundreds of simulations. It bounds what is
  achievable and is not a fair competitor.

**Supervisor loop.** At each iteration the LLM receives the specification, the guardrail limits and
the full history of trials. It answers with a JSON object containing a diagnosis, the reasoning, the
new `Kp`, `Ki` and `Kd`, the expected effect and a `done` flag. The **expert** prompt adds a short
PID-tuning knowledge base and asks for step-by-step reasoning. The **minimal** prompt gives only the
task, the data and the format. By default the plant is a black box; `--reveal-model` gives the transfer
function to the LLM.

**Guardrails** applied to every proposal before it reaches the plant:

- each gain stays in `[0, 5 × initial gain]`;
- no gain changes by more than a factor of 3 in one iteration;
- the closed loop must be stable (poles with an 8th-order Padé approximation of the delay);
- proposals with `Ms > 3` are rejected.

A rejected proposal leaves the previous controller in place, and the reason is fed back to the LLM.

**Robustness.** The final controller of every method is re-evaluated with +30 % plant gain, extra dead
time, both errors together, and measurement noise.

## Simulation conventions

- Parallel PID `Kp + Ki/s + Kd·s/(Tf·s + 1)` with `Tf = Kd / (10·Kp)`. The derivative acts on the
  measurement by default, so a setpoint step causes no derivative kick.
- The plant is discretised with a zero-order hold at `dt = 0.01 s`. Dead time is an exact sample delay.
  Padé is used only for closed-loop pole checks and margins.
- Each trial runs two simulations: a unit setpoint step (servo test) and a unit load disturbance
  with r = 0 (regulator test).
- Metrics: overshoot, rise time (10–90 %), settling time (2 % band), steady-state error, IAE, ISE,
  ITAE, peak and total variation of the control signal, disturbance IAE, gain and phase margins, and Ms.

## References

The five core sources are Åström & Hägglund (2006), *Advanced PID Control*; Guo et al. (2024),
*ControlAgent*; Narimani & Emami (2025), *AgenticControl*; Arif & Rahim (2025), *Agentic AI for
Real-Time Adaptive PID Control of a Servo Motor*; and Wen et al. (2026), *An experiment of using a
large language model to control a water tank system*. The full bibliography is in
[`presentation/references.bib`](presentation/references.bib) and
[`docs/references.md`](docs/references.md).

## Use of AI tools

The LLM supervisor is the object of study. An AI assistant (Claude) helped with programming, analysis
and the preparation of the slides. All references were checked against their sources, and every
number reported as our own comes from the files in `results/`.

## License

MIT. See [LICENSE](LICENSE).
