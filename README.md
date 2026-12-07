# LLM-Assisted PID Tuning

A research project exploring the application of Large Language Models (LLMs) to supervise and assist the tuning of Proportional-Integral-Derivative (PID) controllers.

## Objective

Develop a language-model-based supervisory system capable of analyzing the dynamic response of controlled systems and recommending adjustments to PID controller parameters (\(K_p\), \(K_i\), and \(K_d\)).

## Project Scope

- Implementation of PID controllers.
- Simulation of dynamic systems.
- Analysis of control performance metrics.
- Integration of Large Language Models.
- Evaluation of LLM-generated tuning recommendations.
- Comparison with conventional PID tuning methods.

## Technologies

- Python
- NumPy
- SciPy
- Python Control Systems Library
- Matplotlib
- Large Language Models

## Project Structure

- `src/pid/`: plant models (`plant.py`), discrete PID (`controller.py`),
  fixed-step simulation with exact dead time (`simulation.py`), performance
  metrics (`metrics.py`), stability margins and closed-loop poles
  (`stability.py`) and classical tuning rules (`tuning.py`).
- `src/llm/`: LLM backends (`providers.py`), structured prompts with JSON
  output (`prompts.py`) and the iterative supervisor with guardrails
  (`supervisor.py`).
- `experiments/`: Simulation experiments.
- `results/`: Experimental results.
- `tests/`: Automated tests.
- `docs/`: Technical documentation and references.

## Quick Start

```bash
pip install -r requirements.txt
python -m pytest                       # unit tests
python experiments/baseline_pid.py     # classical baseline -> results/baseline/
```

The baseline experiment tunes each benchmark plant with Ziegler-Nichols
(closed loop and reaction curve) and Tyreus-Luyben, then writes metric tables
(CSV/JSON/Markdown) and Spanish-labelled figures for the slides.

### LLM supervisor

```bash
python experiments/llm_supervisor.py --backend heuristic            # offline, no key
python experiments/llm_supervisor.py --backend anthropic            # Claude (PID_ANTHROPIC_API_KEY or ant auth login)
python experiments/llm_supervisor.py --backend gemini               # GEMINI_API_KEY, gemini-3.8-flash
python experiments/llm_supervisor.py --backend openai --model <id>  # OPENAI_API_KEY
python experiments/llm_supervisor.py --backend ollama --model <id>  # local model (Ollama)
python experiments/llm_supervisor.py --backend lmstudio             # local model (LM Studio server)
python experiments/llm_supervisor.py --backend llamacpp             # local model (llama.cpp llama-server)
```

#### Local models (no key, no cost)

Any local server with an OpenAI-compatible endpoint works. Defaults:
`ollama` → `localhost:11434`, `lmstudio` → `localhost:1234`, `llamacpp` →
`localhost:8080`; `LLM_BASE_URL` overrides the address. Without `--model`, the
first model the server lists is used. Give the server a context of at least
8192 tokens (prompts reach ~2,500 tokens) and run the comparison with
`--workers 1`, since a single GPU answers one request at a time. Local
answers are capped at 2048 tokens, a `<think>` block is ignored, and if the
server rejects the JSON schema the client falls back to plain JSON mode.

Recommended model for a 6 GB laptop GPU: Qwen3 4B Instruct 2507, Q4_K_M
(~2.5 GB; no thinking mode, so answers are short and fast).

*LM Studio* (Windows installer, no Ollama needed): search for
`qwen3-4b-instruct-2507`, download Q4_K_M, load it with context length 8192
and GPU offload at the maximum, then Developer > Start server (port 1234).

```bash
python experiments/compare_methods.py --llm lmstudio --workers 1 --reuse-logs
```

*llama.cpp*: unzip the `bin-win-cuda-12.x-x64` release from
github.com/ggml-org/llama.cpp/releases (or `winget install llama.cpp`), then

```bash
llama-server -hf lmstudio-community/Qwen3-4B-Instruct-2507-GGUF:Q4_K_M -ngl 99 -c 8192 -np 1 --jinja
python experiments/compare_methods.py --llm llamacpp --workers 1 --reuse-logs
```

For Gemini, create a key in Google AI Studio and export it as `GEMINI_API_KEY`
(a Gemini app subscription does not include API credit; the API is billed
through the Google Cloud project linked to the key). In a Claude Code cloud
environment you can instead store the key as a *network secret* for
`generativelanguage.googleapis.com` and run with `LLM_KEY_FROM_PROXY=1`, so the
key never enters the session.

Useful options: `--runs N` (repeatability), `--prompt-style minimal|expert`
(prompt ablation), `--reveal-model` (give the transfer function instead of a
black box), `--initial ZN-CL|ZN-OL|TL`, `--max-iterations`. Each run writes a
JSON log and a figure to `results/supervisor/<backend>_<model>_<style>/`.

Guardrails applied to every proposal: gain bounds (5x the initial tuning),
at most a 3x change per gain per iteration, closed-loop stability (Padé
poles) and a hard limit `Ms <= 3`. Rejected proposals are fed back to the LLM.

### Comparative experiment

```bash
python experiments/compare_methods.py                                   # offline
python experiments/compare_methods.py --llm anthropic --runs 5 \
    --prompt-styles expert minimal --information black-box revealed      # with an LLM
```

Compares ZN-CL, ZN-OL, Tyreus-Luyben, the rule-based supervisor, any number of
LLM configurations (`--llm` is repeatable) and a multi-start Nelder-Mead
optimum. Reports nominal performance, supervision statistics (success rate,
iterations, rejected proposals, tokens, latency, run-to-run spread),
robustness under modelling errors and noise, and figures, all in
`results/comparison/`.

### Benchmark plants

| Name | Transfer function | Represents |
| --- | --- | --- |
| `fopdt_thermal` | `e^{-2s} / (10s + 1)` | Lag-dominant thermal/level process |
| `sopdt_underdamped` | `e^{-0.5s} / (s^2 + 0.6s + 1)` | Lightly damped servo/mechanical loop |
| `third_order_lag` | `1 / (s + 1)^3` | Classical PID benchmark (Ku = 8) |

### Simulation conventions

- Parallel PID `Kp + Ki/s + Kd s/(Tf s + 1)` with `Tf = Kd/(10 Kp)`.
- Derivative acts on the measurement by default (no setpoint kick).
- Plant discretised with zero-order hold, `dt = 0.01 s`; dead time is an
  exact sample delay (Padé is used only for closed-loop pole checks).
- Metrics: overshoot, 10–90 % rise time, 2 % settling time, steady-state
  error, IAE/ISE/ITAE, control effort, gain/phase margins and `Ms`.

## Status

Stages 1–3 done (simulation, classical baseline, LLM supervisor with
guardrails, comparative experiment). The LLM rows of the comparison are
pending an API key. Next: slides and video script.