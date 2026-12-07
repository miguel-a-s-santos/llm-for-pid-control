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
- `src/llm/`: LLM integration and supervisory logic.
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

Stage 1 done (simulation environment and classical baseline). Next: LLM
supervisor with guardrails.