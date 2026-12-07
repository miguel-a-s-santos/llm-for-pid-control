import control
import numpy as np
import pytest

from pid.controller import PIDGains, pid_tf
from pid.plant import first_order_plus_dead_time
from pid.simulation import SimulationConfig, simulate_closed_loop, simulate_open_loop_step


def test_open_loop_fopdt_matches_analytic():
    p = first_order_plus_dead_time(2.0, 5.0, 1.0)
    res = simulate_open_loop_step(p, t_final=30.0, dt=0.01)
    expected = np.where(res.t >= 1.0, 2.0 * (1 - np.exp(-(res.t - 1.0) / 5.0)), 0.0)
    np.testing.assert_allclose(res.y, expected, atol=5e-3)
    assert np.all(res.y[res.t < 1.0 - 1e-9] == 0.0)


def test_closed_loop_matches_linear_model_without_delay(plants):
    plant = plants["third_order_lag"]
    gains = PIDGains(2.0, 0.8, 1.0)
    cfg = SimulationConfig(t_final=30.0, dt=0.001, derivative_on_measurement=False)
    res = simulate_closed_loop(plant, gains, cfg)
    cl = control.feedback(pid_tf(gains) * plant.rational_tf(), 1)
    t_ref, y_ref = control.step_response(cl, T=res.t)
    np.testing.assert_allclose(res.y, y_ref, atol=5e-3)


def test_closed_loop_with_delay_matches_pade_model(plants):
    plant = plants["fopdt_thermal"]
    gains = PIDGains(2.0, 0.2, 1.0)
    cfg = SimulationConfig(t_final=80.0, dt=0.002, derivative_on_measurement=False)
    res = simulate_closed_loop(plant, gains, cfg)
    cl = control.feedback(pid_tf(gains) * plant.pade_tf(10), 1)
    _, y_ref = control.step_response(cl, T=res.t)
    # The Pade model shows a small non-causal undershoot just before the
    # dead time elapses; compare once the true delay has passed.
    after = res.t >= 3.0
    np.testing.assert_allclose(res.y[after], y_ref[after], atol=1e-2)


def test_integral_action_removes_load_disturbance(plants):
    plant = plants["fopdt_thermal"]
    cfg = SimulationConfig(setpoint=0.0, disturbance_amplitude=1.0, t_final=200.0)
    res = simulate_closed_loop(plant, PIDGains(2.0, 0.2, 1.0), cfg)
    assert np.max(np.abs(res.y)) > 0.1
    assert abs(res.y[-1]) < 1e-3


def test_unstable_loop_is_flagged_not_crashing(plants):
    plant = plants["third_order_lag"]
    res = simulate_closed_loop(plant, PIDGains(30.0), SimulationConfig(t_final=200.0))
    assert not np.all(np.isfinite(res.y)) or np.max(np.abs(res.y)) > 1e3


def test_noise_is_reproducible(plants):
    plant = plants["third_order_lag"]
    cfg = SimulationConfig(noise_std=0.01, seed=42, t_final=10.0)
    a = simulate_closed_loop(plant, PIDGains(1.0, 0.5), cfg)
    b = simulate_closed_loop(plant, PIDGains(1.0, 0.5), cfg)
    np.testing.assert_array_equal(a.y, b.y)


def test_actuator_limits_respected(plants):
    cfg = SimulationConfig(u_min=-2.0, u_max=2.0, t_final=150.0)
    res = simulate_closed_loop(plants["fopdt_thermal"], PIDGains(4.0, 0.4, 4.0), cfg)
    assert np.nanmax(res.u) <= 2.0 + 1e-12
    assert np.nanmin(res.u) >= -2.0 - 1e-12
    assert res.y[-1] == pytest.approx(1.0, abs=1e-2)
