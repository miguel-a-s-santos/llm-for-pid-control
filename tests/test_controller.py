import pytest

from pid.controller import PIDController, PIDGains, clip_gains, derivative_filter_time


def test_from_standard_form():
    g = PIDGains.from_standard(kp=2.0, ti=4.0, td=0.5)
    assert (g.kp, g.ki, g.kd) == pytest.approx((2.0, 0.5, 1.0))
    assert PIDGains.from_standard(3.0, None).ki == 0.0


def test_derivative_filter_time():
    assert derivative_filter_time(PIDGains(2.0, 0.0, 1.0), n=10) == pytest.approx(0.05)
    assert derivative_filter_time(PIDGains(2.0, 1.0, 0.0)) == 0.0


def test_proportional_only():
    c = PIDController(PIDGains(kp=3.0), dt=0.1)
    assert c.update(1.0, 0.25) == pytest.approx(2.25)


def test_integral_accumulates_backward_euler():
    c = PIDController(PIDGains(kp=0.0, ki=2.0), dt=0.1)
    outs = [c.update(1.0, 0.0) for _ in range(5)]
    assert outs == pytest.approx([0.2, 0.4, 0.6, 0.8, 1.0])


def test_filtered_derivative_responds_to_ramp():
    # Error ramp with slope 1 -> filtered derivative converges to Kd * 1.
    g = PIDGains(kp=1.0, ki=0.0, kd=0.5)
    c = PIDController(g, dt=0.01)
    u = 0.0
    for k in range(2000):
        e = 0.01 * k
        u = c.update(e, 0.0)
    assert u - e == pytest.approx(0.5, rel=1e-3)


def test_derivative_on_measurement_has_no_setpoint_kick():
    g = PIDGains(kp=1.0, kd=1.0)
    kick = PIDController(g, dt=0.01).update(1.0, 0.0)
    no_kick = PIDController(g, dt=0.01, derivative_on_measurement=True).update(1.0, 0.0)
    assert kick > 5.0
    assert no_kick == pytest.approx(1.0)


def test_saturation_and_anti_windup():
    c = PIDController(PIDGains(kp=1.0, ki=10.0), dt=0.1, u_min=-1.0, u_max=1.0)
    for _ in range(100):
        u = c.update(5.0, 0.0)
        assert -1.0 <= u <= 1.0
    # Integrator must not have wound up: once the error reverses, the output
    # leaves saturation immediately.
    assert c.integral < 1.0
    assert c.update(0.0, 1.0) < 1.0


def test_clip_gains():
    g, clipped = clip_gains(PIDGains(10, -1, 0.5), PIDGains(0, 0, 0), PIDGains(5, 5, 5))
    assert clipped and (g.kp, g.ki, g.kd) == (5, 0, 0.5)
    g, clipped = clip_gains(PIDGains(1, 1, 1), PIDGains(0, 0, 0), PIDGains(5, 5, 5))
    assert not clipped


def test_invalid_arguments():
    with pytest.raises(ValueError):
        PIDController(PIDGains(1.0), dt=0.0)
    with pytest.raises(ValueError):
        PIDController(PIDGains(1.0), dt=0.1, u_min=1.0, u_max=0.0)
