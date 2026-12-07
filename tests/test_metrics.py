import math

import control
import numpy as np
import pytest

from pid.metrics import disturbance_metrics, step_metrics


def test_integral_indices_on_exponential_error():
    t = np.linspace(0, 40, 400001)
    y = 1 - np.exp(-t)                     # e(t) = exp(-t)
    m = step_metrics(t, y, 1.0)
    assert m.iae == pytest.approx(1.0, rel=1e-4)
    assert m.ise == pytest.approx(0.5, rel=1e-4)
    assert m.itae == pytest.approx(1.0, rel=1e-4)
    assert m.overshoot_pct == 0.0
    assert m.rise_time == pytest.approx(math.log(9), rel=1e-3)   # ln(0.9/0.1)
    assert m.settling_time == pytest.approx(-math.log(0.02), rel=1e-3)
    assert m.steady_state_error == pytest.approx(0.0, abs=1e-9)
    assert m.stable


def test_overshoot_of_second_order_system():
    zeta, wn = 0.3, 2.0
    sys = control.tf([wn**2], [1, 2 * zeta * wn, wn**2])
    t = np.linspace(0, 20, 20001)
    _, y = control.step_response(sys, T=t)
    m = step_metrics(t, y, 1.0)
    mp_theory = 100 * math.exp(-zeta * math.pi / math.sqrt(1 - zeta**2))
    tp_theory = math.pi / (wn * math.sqrt(1 - zeta**2))
    assert m.overshoot_pct == pytest.approx(mp_theory, rel=1e-3)
    assert m.peak_time == pytest.approx(tp_theory, abs=2e-3)
    info = control.step_info(sys, T=t, SettlingTimeThreshold=0.02)
    assert m.settling_time == pytest.approx(info["SettlingTime"], rel=1e-2)


def test_scaled_and_negative_setpoints():
    t = np.linspace(0, 40, 40001)
    base = step_metrics(t, 1 - np.exp(-t), 1.0)
    neg = step_metrics(t, -3 * (1 - np.exp(-t)), -3.0)
    assert neg.rise_time == pytest.approx(base.rise_time)
    assert neg.settling_time == pytest.approx(base.settling_time)
    assert neg.iae == pytest.approx(3 * base.iae)


def test_not_settled_and_steady_state_error():
    t = np.linspace(0, 10, 1001)
    y = 0.9 * (1 - np.exp(-2 * t))
    m = step_metrics(t, y, 1.0)
    assert math.isinf(m.settling_time)
    assert m.steady_state_error == pytest.approx(0.1, abs=1e-3)


def test_divergent_response_flagged():
    t = np.linspace(0, 20, 2001)
    y = 1 - np.exp(0.3 * t) * np.cos(2 * t)
    assert not step_metrics(t, y, 1.0).stable
    y_nan = np.where(t < 5, 1 - np.exp(-t), np.nan)
    assert not step_metrics(t, y_nan, 1.0).stable


def test_control_effort():
    t = np.linspace(0, 1, 5)
    u = np.array([0.0, 2.0, -1.0, 1.0, 1.0])
    m = step_metrics(t, np.ones_like(t), 1.0, u)
    assert m.max_abs_u == 2.0
    assert m.u_total_variation == 2.0 + 3.0 + 2.0


def test_disturbance_metrics():
    t = np.linspace(0, 30, 30001)
    y = t * np.exp(-t)               # peak 1/e at t = 1
    m = disturbance_metrics(t, y, 1.0)
    assert m.max_deviation == pytest.approx(math.exp(-1), rel=1e-6)
    assert m.iae == pytest.approx(1.0, rel=1e-4)
    assert 0 < m.recovery_time < 30
    assert m.stable
