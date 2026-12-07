import math

import numpy as np
import pytest

from pid.controller import PIDGains
from pid.plant import first_order_plus_dead_time, second_order
from pid.stability import closed_loop_poles, is_closed_loop_stable, stability_margins
from pid.tuning import (
    classical_tunings,
    identify_reaction_curve,
    tyreus_luyben,
    ultimate_parameters,
    ziegler_nichols_closed_loop,
    ziegler_nichols_open_loop,
    ReactionCurve,
)


def test_ultimate_parameters_third_order_lag(plants):
    up = ultimate_parameters(plants["third_order_lag"])
    assert up.ku == pytest.approx(8.0, rel=1e-6)
    assert up.wu == pytest.approx(math.sqrt(3), rel=1e-6)
    assert up.tu == pytest.approx(2 * math.pi / math.sqrt(3), rel=1e-6)


def test_ultimate_parameters_fopdt_satisfy_definition(plants):
    p = plants["fopdt_thermal"]
    up = ultimate_parameters(p)
    g = p.frequency_response(up.wu)
    assert abs(g) * up.ku == pytest.approx(1.0, rel=1e-6)
    assert np.angle(g) == pytest.approx(math.pi, abs=1e-6) or np.angle(g) == pytest.approx(-math.pi, abs=1e-6)
    # Analytic: tan(wu*L) = -wu*T  -> wu*T = tan(pi - wu*L)
    assert math.tan(math.pi - up.wu * 2.0) == pytest.approx(up.wu * 10.0, rel=1e-6)


def test_ultimate_gain_infinite_for_second_order_without_delay():
    with pytest.raises(ValueError):
        ultimate_parameters(second_order(1.0, 1.0, 0.3))


def test_p_controller_at_ultimate_gain_is_marginal(plants):
    p = plants["third_order_lag"]
    assert is_closed_loop_stable(p, PIDGains(7.9))
    assert not is_closed_loop_stable(p, PIDGains(8.1))
    poles = closed_loop_poles(p, PIDGains(8.0))
    assert np.min(np.abs(poles - 1j * math.sqrt(3))) < 1e-6


def test_zn_tables():
    g = ziegler_nichols_closed_loop(ku=10.0, tu=2.0)
    assert (g.kp, g.ki, g.kd) == pytest.approx((6.0, 6.0, 1.5))
    gpi = ziegler_nichols_closed_loop(ku=10.0, tu=2.0, kind="PI")
    assert (gpi.kp, gpi.ki, gpi.kd) == pytest.approx((4.5, 4.5 * 1.2 / 2.0, 0.0))
    tl = tyreus_luyben(ku=10.0, tu=2.0)
    assert (tl.kp, tl.ki, tl.kd) == pytest.approx((10 / 2.2, (10 / 2.2) / 4.4, (10 / 2.2) * 2 / 6.3))
    ol = ziegler_nichols_open_loop(ReactionCurve(gain=2.0, dead_time=1.0, time_constant=4.0, max_slope=0.5))
    # a = K L / T = 0.5 -> Kp = 2.4, Ti = 2, Td = 0.5
    assert (ol.kp, ol.ki, ol.kd) == pytest.approx((2.4, 1.2, 1.2))


def test_reaction_curve_recovers_fopdt_parameters():
    p = first_order_plus_dead_time(2.0, 8.0, 1.5, horizon=60.0)
    curve = identify_reaction_curve(p, dt=0.005)
    assert curve.gain == pytest.approx(2.0, rel=1e-3)
    assert curve.dead_time == pytest.approx(1.5, abs=0.02)
    assert curve.time_constant == pytest.approx(8.0, rel=1e-2)


def test_margins_of_p_controller_on_third_order_lag(plants):
    m = stability_margins(plants["third_order_lag"], PIDGains(4.0))
    assert m.gain_margin == pytest.approx(2.0, rel=1e-4)
    assert m.phase_crossover == pytest.approx(math.sqrt(3), rel=1e-4)
    # |L(jwgc)| = 1 -> 4 = (1 + w^2)^1.5
    wgc = math.sqrt(4 ** (2 / 3) - 1)
    assert m.gain_crossover == pytest.approx(wgc, rel=1e-4)
    pm = 180 - 3 * math.degrees(math.atan(wgc))
    assert m.phase_margin_deg == pytest.approx(pm, abs=1e-2)
    assert m.stable


def test_classical_tunings_are_stable_on_benchmarks(plants):
    for p in plants.values():
        for method, info in classical_tunings(p).items():
            assert is_closed_loop_stable(p, info["gains"]), (p.name, method)
