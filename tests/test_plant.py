import numpy as np
import pytest

from pid.plant import Plant, first_order_plus_dead_time, second_order


def test_frequency_response_delay_changes_phase_not_magnitude():
    g0 = first_order_plus_dead_time(2.0, 5.0, 0.0)
    gd = first_order_plus_dead_time(2.0, 5.0, 1.5)
    w = np.logspace(-2, 1, 50)
    np.testing.assert_allclose(np.abs(gd.frequency_response(w)), np.abs(g0.frequency_response(w)))
    dphase = np.angle(gd.frequency_response(w) / g0.frequency_response(w))
    np.testing.assert_allclose(np.unwrap(dphase), -1.5 * w, atol=1e-9)


def test_second_order_coefficients():
    p = second_order(gain=2.0, natural_frequency=3.0, damping=0.5)
    assert p.den == (1.0, 3.0, 9.0)
    assert p.dc_gain == pytest.approx(2.0)


def test_pade_model_matches_exact_at_low_frequency():
    p = first_order_plus_dead_time(1.0, 10.0, 2.0)
    w = np.logspace(-3, 0, 30)
    approx = np.array([complex(p.pade_tf(6)(1j * wi)) for wi in w])
    np.testing.assert_allclose(approx, p.frequency_response(w), rtol=1e-6, atol=1e-6)


def test_invalid_plants_rejected():
    with pytest.raises(ValueError):
        Plant("bad", num=(1.0, 1.0), den=(1.0, 1.0))
    with pytest.raises(ValueError):
        Plant("bad", num=(1.0,), den=(1.0, 1.0), delay=-1.0)


def test_benchmarks_have_unit_static_gain(plants):
    for p in plants.values():
        assert p.dc_gain == pytest.approx(1.0)
