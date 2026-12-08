import json
import math
from types import SimpleNamespace

import pytest

from llm.prompts import RESPONSE_SCHEMA, build_user_prompt, parse_response, system_prompt
from llm.providers import AnthropicClient, HeuristicClient, ScriptedClient, make_client
from llm.supervisor import (
    BENCHMARK_SPECS,
    Guardrails,
    LLMSupervisor,
    Specification,
)
from pid.controller import PIDGains
from pid.tuning import classical_tunings


def answer(kp, ki, kd, done=False):
    return {"diagnosis": "d", "reasoning": "r", "kp": kp, "ki": ki, "kd": kd,
            "expected_effect": "e", "done": done}


# ------------------------------------------------------------------ prompts
def test_parse_response_variants():
    assert parse_response(json.dumps(answer(1, 2, 3)))["kd"] == 3.0
    fenced = "```json\n" + json.dumps(answer(1, 2, 3)) + "\n```"
    assert parse_response(fenced)["kp"] == 1.0
    prose = "Here you go: " + json.dumps(answer(4, 5, 6)) + " Thanks."
    assert parse_response(prose)["ki"] == 5.0
    with pytest.raises(ValueError):
        parse_response('{"kp": 1, "ki": 2}')
    with pytest.raises(ValueError):
        parse_response("no json here")


def test_schema_is_strict_and_complete():
    assert RESPONSE_SCHEMA["additionalProperties"] is False
    assert set(RESPONSE_SCHEMA["required"]) == set(RESPONSE_SCHEMA["properties"])


def test_prompt_styles():
    assert "Åström" in system_prompt("expert")
    assert "Åström" not in system_prompt("minimal")
    with pytest.raises(ValueError):
        system_prompt("other")


def test_user_prompt_contains_history_spec_and_feedback():
    text = build_user_prompt(
        iteration=2, max_iterations=5, plant_description="a plant",
        spec={"max_overshoot_pct": 10, "max_settling_time": 8},
        history=[{"iteration": 0, "status": "initial", "gains": {"kp": 1, "ki": 0.5, "kd": 0.1},
                  "metrics": {"overshoot_pct": 40.0, "settling_time": math.inf},
                  "violations": ["Mp = 40 % > 10 %"]}],
        guardrails=Guardrails().describe(),
        feedback="rejected because unstable",
    )
    for fragment in ("Iteration 2 of at most 5", "Overshoot Mp <= 10 %", "Kp=1", "not reached",
                     "Mp = 40 % > 10 %", "rejected because unstable"):
        assert fragment in text


# ------------------------------------------------------------ specification
def test_specification_violations_and_score():
    spec = Specification(max_overshoot_pct=10, max_settling_time=8, max_sensitivity=2.0)
    ok = {"overshoot_pct": 5, "settling_time": 6, "steady_state_error": 0.0,
          "max_sensitivity": 1.5, "stable": True}
    assert spec.violations(ok) == [] and spec.violation_score(ok) == 0
    bad = dict(ok, overshoot_pct=20, settling_time=math.inf)
    v = spec.violations(bad)
    assert len(v) == 2 and spec.violation_score(bad) > 1.0
    assert spec.violation_score(dict(ok, stable=False)) == math.inf


# --------------------------------------------------------------- guardrails
def test_rate_limit_and_bounds(plants):
    g = Guardrails(upper=PIDGains(10, 10, 10), max_change_factor=2.0)
    limited, changed = g.rate_limit(PIDGains(1, 1, 0), PIDGains(5, 0.1, 3))
    assert changed and (limited.kp, limited.ki, limited.kd) == (2, 0.5, 3)
    applied, status, note = g.check(plants["third_order_lag"], PIDGains(1, 0.5, 0.5), PIDGains(1.2, 0.5, 0.5))
    assert status == "accepted" and applied == PIDGains(1.2, 0.5, 0.5)
    applied, status, note = g.check(plants["third_order_lag"], PIDGains(1, 0.5, 0.5), PIDGains(-1, 0.5, 0.5))
    assert status == "clipped" and applied.kp == 0.5   # rate-limited first, then >= 0


def test_unstable_and_fragile_proposals_rejected(plants):
    p = plants["third_order_lag"]
    g = Guardrails(max_change_factor=100)
    applied, status, note = g.check(p, PIDGains(4), PIDGains(12))
    assert applied is None and status == "rejected" and "UNSTABLE" in note
    applied, status, note = Guardrails(max_change_factor=100, max_sensitivity_hard=2.5).check(
        p, PIDGains(4), PIDGains(6))
    assert applied is None and "Ms" in note


def test_guardrails_around_reference():
    g = Guardrails.around(PIDGains(2, 0, 1), scale=4)
    assert g.upper.kp == 8 and g.upper.ki > 0 and g.upper.kd == 4


# --------------------------------------------------------------- supervisor
def _supervisor(client, **kw):
    spec = Specification(max_overshoot_pct=10, max_settling_time=10, max_sensitivity=2.0)
    return LLMSupervisor(client, spec, Guardrails(max_change_factor=5), **kw)


def test_loop_rejects_then_accepts_and_feeds_back(plants):
    p = plants["third_order_lag"]
    client = ScriptedClient([answer(30, 1, 1), answer(2.5, 0.6, 2.0), answer(2.5, 0.6, 2.0, True)])
    res = _supervisor(client, max_iterations=3).run(p, PIDGains(4.8, 2.646, 2.177))
    statuses = [r.status for r in res.records]
    assert statuses[:3] == ["initial", "rejected", "accepted"]
    assert "rejected" in client.calls[1]["user"] and "UNSTABLE" in client.calls[1]["user"]
    assert res.records[1].gains == res.records[0].gains   # rejected -> controller unchanged
    assert res.best.metrics is not None
    assert res.n_rejected == 1


def test_loop_stops_when_spec_met(plants):
    p = plants["third_order_lag"]
    good = PIDGains(2.5, 0.536, 2.177)    # meets the spec above (checked below)
    client = ScriptedClient([])
    res = _supervisor(client, max_iterations=5).run(p, good)
    assert res.records[0].meets_spec
    assert res.stop_reason == "spec_met" and res.n_llm_calls == 0
    assert res.iterations_to_spec == 0


def test_loop_survives_bad_llm_output(plants):
    p = plants["third_order_lag"]
    client = ScriptedClient(["not json", answer(2.5, 0.536, 2.177)])
    res = _supervisor(client, max_iterations=2).run(p, PIDGains(4.8, 2.646, 2.177))
    assert [r.status for r in res.records] == ["initial", "error", "accepted"]
    assert "JSON" in client.calls[1]["user"]


def test_black_box_prompt_hides_transfer_function(plants):
    p = plants["fopdt_thermal"]
    for reveal, expected in ((False, False), (True, True)):
        client = ScriptedClient([answer(5, 1.3, 4.7)])
        _supervisor(client, max_iterations=1, reveal_model=reveal, stop_when_met=False).run(
            p, PIDGains(5.1, 1.37, 4.75))
        assert ("Transfer function" in client.calls[0]["user"]) is expected


def test_result_serialises(tmp_path, plants):
    p = plants["third_order_lag"]
    res = _supervisor(ScriptedClient([answer(4, 1.5, 2.2)]), max_iterations=1).run(p, PIDGains(4.8, 2.646, 2.177))
    path = tmp_path / "run.json"
    res.save(path)
    data = json.loads(path.read_text(encoding="utf-8"))
    assert data["summary"]["llm_calls"] == 1 and len(data["records"]) == 2


def test_heuristic_reaches_spec_on_third_order_lag(plants):
    p = plants["third_order_lag"]
    g0 = classical_tunings(p)["ZN-CL"]["gains"]
    res = LLMSupervisor(HeuristicClient(), BENCHMARK_SPECS[p.name], Guardrails.around(g0),
                        max_iterations=10).run(p, g0)
    assert res.best.meets_spec


# ---------------------------------------------------------------- providers
def test_make_client_validation():
    assert make_client("heuristic").name == "heuristic"
    with pytest.raises(ValueError):
        make_client("openai")          # model required
    with pytest.raises(ValueError):
        make_client("unknown")


def test_anthropic_client_request_shape(monkeypatch):
    import anthropic

    captured = {}

    class FakeMessages:
        def create(self, **kwargs):
            captured.update(kwargs)
            return SimpleNamespace(
                stop_reason="end_turn",
                stop_details=None,
                model=kwargs["model"],
                content=[SimpleNamespace(type="thinking", thinking=""),
                         SimpleNamespace(type="text", text=json.dumps(answer(1, 2, 3)))],
                usage=SimpleNamespace(input_tokens=100, output_tokens=50),
            )

    class FakeClient:
        def __init__(self, *a, **k):
            self.beta = SimpleNamespace(messages=FakeMessages())

    monkeypatch.setattr(anthropic, "Anthropic", FakeClient)
    reply = AnthropicClient().propose("sys", "user", {})
    assert reply.data["kd"] == 3.0 and reply.input_tokens == 100
    assert captured["model"] == "claude-opus-5-5"
    assert captured["output_config"]["format"]["schema"] == RESPONSE_SCHEMA
    assert captured["output_config"]["effort"] == "medium"
    assert captured["fallbacks"] == "default"
    assert "thinking" not in captured and "temperature" not in captured


def test_anthropic_client_refusal(monkeypatch):
    import anthropic

    class FakeMessages:
        def create(self, **kwargs):
            return SimpleNamespace(stop_reason="refusal", stop_details="x", content=[], model="m",
                                   usage=None)

    monkeypatch.setattr(anthropic, "Anthropic",
                        lambda *a, **k: SimpleNamespace(beta=SimpleNamespace(messages=FakeMessages())))
    with pytest.raises(RuntimeError):
        AnthropicClient().propose("s", "u", {})


def _fake_openai(monkeypatch, behaviour):
    import openai

    calls = []

    class FakeCompletions:
        def create(self, **kwargs):
            calls.append(kwargs)
            return behaviour(kwargs)

    class FakeOpenAI:
        def __init__(self, **kw):
            calls.append({"init": kw})
            self.chat = SimpleNamespace(completions=FakeCompletions())

    monkeypatch.setattr(openai, "OpenAI", FakeOpenAI)
    return calls


def _completion(text):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))],
                           model="gemini-3.8-flash",
                           usage=SimpleNamespace(prompt_tokens=10, completion_tokens=5))


def test_gemini_client_request_shape(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "k")
    calls = _fake_openai(monkeypatch, lambda kw: _completion(json.dumps(answer(1, 2, 3))))
    client = make_client("gemini", reasoning_effort="low")
    reply = client.propose("sys", "user", {})
    assert reply.data["ki"] == 2.0 and client.model == "gemini-3.8-flash"
    init, req = calls[0]["init"], calls[1]
    assert "generativelanguage.googleapis.com" in init["base_url"] and init["api_key"] == "k"
    assert req["response_format"]["json_schema"]["schema"] == RESPONSE_SCHEMA
    assert req["reasoning_effort"] == "low"
    assert req["messages"][0] == {"role": "system", "content": "sys"}


def test_gemini_key_from_proxy(monkeypatch):
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("LLM_KEY_FROM_PROXY", raising=False)
    _fake_openai(monkeypatch, lambda kw: _completion("{}"))
    with pytest.raises(RuntimeError):
        make_client("gemini")
    monkeypatch.setenv("LLM_KEY_FROM_PROXY", "1")
    calls = _fake_openai(monkeypatch, lambda kw: _completion("{}"))
    make_client("gemini")
    assert calls[0]["init"]["api_key"] == "injected-by-proxy"


def test_structured_output_fallback(monkeypatch):
    import openai

    try:  # recent openai releases use httpx2
        import httpx2 as httpx
    except ImportError:
        import httpx

    monkeypatch.setenv("GEMINI_API_KEY", "k")

    def behaviour(kw):
        if kw["response_format"]["type"] == "json_schema":
            req = httpx.Request("POST", "https://x")
            raise openai.BadRequestError("response_format json_schema not supported",
                                         response=httpx.Response(400, request=req), body=None)
        return _completion(json.dumps(answer(4, 5, 6)))

    calls = _fake_openai(monkeypatch, behaviour)
    reply = make_client("gemini").propose("s", "u", {})
    assert reply.data["kp"] == 4.0
    assert calls[-1]["response_format"] == {"type": "json_object"}


def test_result_roundtrip(tmp_path, plants):
    from llm.supervisor import SupervisionResult

    p = plants["sopdt_underdamped"]
    res = _supervisor(ScriptedClient([answer(1.9, 1.0, 0.9), answer(0.7, 0.36, 0.48)]), max_iterations=2).run(p, PIDGains(0.78, 0.35, 0.44))
    res.save(tmp_path / "r.json")
    back = SupervisionResult.load(tmp_path / "r.json")
    assert back.best_iteration == res.best_iteration
    assert back.records[1].status == "rejected" and back.records[1].metrics is None
    assert back.records[2].metrics["settling_time"] == res.records[2].metrics["settling_time"]
    assert back.n_llm_calls == 2 and back.n_rejected == 1


def test_anthropic_client_uses_dedicated_key(monkeypatch):
    import anthropic

    seen = {}

    def fake(*a, **k):
        seen.update(k)
        return SimpleNamespace(beta=None)

    monkeypatch.setattr(anthropic, "Anthropic", fake)
    monkeypatch.setenv("PID_ANTHROPIC_API_KEY", "sk-test")
    AnthropicClient()
    assert seen == {"api_key": "sk-test"}
    seen.clear()
    monkeypatch.delenv("PID_ANTHROPIC_API_KEY")
    AnthropicClient()
    assert seen == {}
