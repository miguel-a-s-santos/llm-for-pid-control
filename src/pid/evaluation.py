"""One-call evaluation of a PID controller on a plant.

Runs the servo test (unit setpoint step) and the regulator test (unit load
disturbance with r = 0), and computes the stability margins. Returns a flat
dictionary of metrics, which is what the LLM supervisor and the experiment
tables consume.
"""

from __future__ import annotations

from dataclasses import dataclass

from .controller import PIDGains
from .metrics import disturbance_metrics, step_metrics
from .plant import Plant
from .simulation import SimulationConfig, SimulationResult, simulate_closed_loop
from .stability import stability_margins


@dataclass
class Evaluation:
    metrics: dict
    servo: SimulationResult
    regulator: SimulationResult


def evaluate_gains(
    plant: Plant, gains: PIDGains, dt: float = 0.01, noise_std: float = 0.0, seed: int | None = 0
) -> Evaluation:
    servo = simulate_closed_loop(
        plant, gains, SimulationConfig(dt=dt, setpoint=1.0, noise_std=noise_std, seed=seed)
    )
    regulator = simulate_closed_loop(
        plant,
        gains,
        SimulationConfig(dt=dt, setpoint=0.0, disturbance_amplitude=1.0,
                         noise_std=noise_std, seed=seed),
    )
    sm = step_metrics(servo.t, servo.y, 1.0, servo.u)
    dm = disturbance_metrics(regulator.t, regulator.y, 1.0)
    mg = stability_margins(plant, gains)
    metrics = {
        **sm.as_dict(),
        "stable": bool(sm.stable and mg.stable),
        "disturbance_iae": dm.iae,
        "disturbance_max_deviation": dm.max_deviation,
        "disturbance_recovery_time": dm.recovery_time,
        "gain_margin": mg.gain_margin,
        "phase_margin_deg": mg.phase_margin_deg,
        "max_sensitivity": mg.max_sensitivity,
    }
    return Evaluation(metrics=metrics, servo=servo, regulator=regulator)
