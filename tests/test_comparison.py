import importlib.util
import json
import sys
from pathlib import Path

import pytest

from llm.providers import HeuristicClient
from pid.controller import PIDGains
from pid.plant import perturbed
from pid.specification import BENCHMARK_SPECS, Specification
from pid.tuning import optimize_gains

ROOT = Path(__file__).resolve().parents[1]


def test_perturbed_plant(plants):
    p = plants["fopdt_thermal"]
    q = perturbed(p, gain_factor=1.3, time_factor=2.0, extra_delay=0.5)
    assert q.dc_gain == pytest.approx(1.3)
    assert q.den == (20.0, 1.0)
    assert q.delay == pytest.approx(4.5)
    r = perturbed(plants["third_order_lag"], time_factor=0.5)
    assert r.den == (0.125, 0.75, 1.5, 1.0)


def test_optimizer_meets_spec_on_third_order_lag(plants):
    p = plants["third_order_lag"]
    res = optimize_gains(p, BENCHMARK_SPECS[p.name], PIDGains(4.8, 2.646, 2.177), max_evaluations=150)
    assert res.meets_spec and res.evaluations <= 150


def test_optimizer_accepts_several_starts(plants):
    p = plants["third_order_lag"]
    spec = Specification(max_overshoot_pct=20, max_settling_time=15)
    res = optimize_gains(p, spec, [PIDGains(4.8, 2.6, 2.2), PIDGains(2, 0.4, 1)], max_evaluations=40)
    assert res.evaluations <= 80


def _load_compare():
    spec = importlib.util.spec_from_file_location("compare_methods", ROOT / "experiments" / "compare_methods.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules["compare_methods"] = mod
    spec.loader.exec_module(mod)
    return mod


class FakeLLM(HeuristicClient):
    """Stands in for a real LLM backend in the end-to-end test."""
    name = "fake"
    model = "fake-1"


def test_compare_end_to_end_with_llm_backend(tmp_path, monkeypatch):
    mod = _load_compare()
    real_make = mod.make_client
    monkeypatch.setattr(mod, "make_client",
                        lambda backend, model=None, **kw: FakeLLM() if backend == "fake" else real_make(backend, model, **kw))
    out = mod.main(["--plants", "third_order_lag", "--llm", "fake", "--runs", "2",
                    "--prompt-styles", "expert", "minimal", "--no-optimum", "--workers", "2",
                    "--out", str(tmp_path)])
    methods = {r["method"] for r in out["nominal"]}
    assert {"ZN lazo cerrado", "Heurístico (reglas)", "LLM fake:fake-1 [expert]",
            "LLM fake:fake-1 [minimal]"} <= methods
    stats = {r["method"]: r for r in out["stats"]}
    assert stats["LLM fake:fake-1 [expert]"]["runs"] == 2
    assert stats["LLM fake:fake-1 [expert]"]["success_rate"] == 1.0
    assert len(out["robustness"]) == 4 * len(out["nominal"])
    for f in ("resultados.md", "desempeno_nominal.csv", "robustez.csv", "estadisticas_supervision.csv",
              "respuesta_third_order_lag.png", "convergencia_third_order_lag.png", "config.json"):
        assert (tmp_path / f).exists(), f
    logs = list((tmp_path / "logs").rglob("*.json"))
    assert len(logs) == 1 + 2 * 2
    assert json.loads(logs[0].read_text(encoding="utf-8"))["records"]
    # Resuming reuses every log instead of calling the backend again.
    calls = {"n": 0}

    class CountingLLM(FakeLLM):
        def propose(self, *a, **k):
            calls["n"] += 1
            return super().propose(*a, **k)

    monkeypatch.setattr(mod, "make_client",
                        lambda backend, model=None, **kw: CountingLLM() if backend == "fake" else real_make(backend, model, **kw))
    mod.main(["--plants", "third_order_lag", "--llm", "fake", "--runs", "2", "--prompt-styles", "expert",
              "minimal", "--no-optimum", "--reuse-logs", "--out", str(tmp_path)])
    assert calls["n"] == 0
