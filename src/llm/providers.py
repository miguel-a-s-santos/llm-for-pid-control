"""LLM backends behind one small interface.

The supervisor only needs ``client.propose(system, user, context) -> LLMReply``.
Available backends:

* ``anthropic``  Claude through the official Anthropic SDK (default model
  ``claude-opus-5-5``). Credentials: ``PID_ANTHROPIC_API_KEY``, else the SDK
  defaults (``ANTHROPIC_API_KEY`` or ``ant auth login``).
* ``openai``     Any OpenAI-compatible chat endpoint through the ``openai``
  SDK. Presets: ``openai`` (OpenAI), ``gemini`` (Google AI Studio's
  OpenAI-compatible endpoint, key in ``GEMINI_API_KEY``, default model
  ``gemini-3.8-flash``) and the local servers ``ollama``, ``lmstudio`` and
  ``llamacpp`` (no key; if no model is given, the first model the server
  lists is used). ``LLM_BASE_URL`` overrides the endpoint of any preset.
* ``heuristic``  Offline rule-based tuner that mimics an experienced engineer.
  Needs no network or key; used for tests, demos, and as a non-LLM
  reference in the experiments.
* ``scripted``   Returns pre-written answers (unit tests).

SDKs are imported lazily, so the offline backends work without them.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field
from typing import Any, Protocol

from .prompts import RESPONSE_SCHEMA, parse_response


@dataclass
class LLMReply:
    data: dict[str, Any]           # parsed JSON answer (kp, ki, kd, diagnosis, ...)
    raw_text: str
    model: str
    latency_s: float = 0.0
    input_tokens: int | None = None
    output_tokens: int | None = None
    extra: dict[str, Any] = field(default_factory=dict)


class LLMClient(Protocol):
    name: str
    model: str

    def propose(self, system: str, user: str, context: dict[str, Any]) -> LLMReply: ...


# ----------------------------------------------------------------- Anthropic
ANTHROPIC_KEY_ENV = "PID_ANTHROPIC_API_KEY"


class AnthropicClient:
    """Claude via the Anthropic Messages API with structured JSON output."""

    name = "anthropic"

    def __init__(self, model: str = "claude-opus-5-5", effort: str = "medium",
                 max_tokens: int = 16000) -> None:
        import anthropic  # lazy import

        self._anthropic = anthropic
        # A dedicated variable avoids clashing with tools (such as Claude Code)
        # that read ANTHROPIC_API_KEY for their own use. Falls back to the
        # SDK's normal credential resolution (ANTHROPIC_API_KEY, `ant auth login`).
        key = os.environ.get(ANTHROPIC_KEY_ENV)
        self.client = anthropic.Anthropic(api_key=key) if key else anthropic.Anthropic()
        self.model = model
        self.effort = effort
        self.max_tokens = max_tokens
        self.json_mode = False          # set after a json_schema fallback

    def propose(self, system: str, user: str, context: dict[str, Any]) -> LLMReply:
        t0 = time.perf_counter()
        response = self.client.beta.messages.create(
            model=self.model,
            max_tokens=self.max_tokens,
            system=system,
            messages=[{"role": "user", "content": user}],
            output_config={
                "effort": self.effort,
                "format": {"type": "json_schema", "schema": RESPONSE_SCHEMA},
            },
            # Server-side fallback if the model declines for policy reasons.
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
        )
        latency = time.perf_counter() - t0
        if response.stop_reason == "refusal":
            raise RuntimeError(f"model refused: {response.stop_details}")
        if response.stop_reason == "max_tokens":
            raise RuntimeError("answer truncated by max_tokens")
        text = next(b.text for b in response.content if b.type == "text")
        return LLMReply(
            data=parse_response(text),
            raw_text=text,
            model=response.model,
            latency_s=latency,
            input_tokens=response.usage.input_tokens,
            output_tokens=response.usage.output_tokens,
        )


# ------------------------------------------------------- OpenAI-compatible
OPENAI_PRESETS = {
    "openai": {"base_url": None, "key_env": "OPENAI_API_KEY", "default_model": None},
    "gemini": {
        "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
        "key_env": "GEMINI_API_KEY",
        "default_model": "gemini-3.8-flash",
    },
    "ollama": {"base_url": "http://localhost:11434/v1", "key_env": None, "default_model": None},
    "lmstudio": {"base_url": "http://localhost:1234/v1", "key_env": None, "default_model": None},
    "llamacpp": {"base_url": "http://localhost:8080/v1", "key_env": None, "default_model": None},
}
LOCAL_PRESETS = {"ollama", "lmstudio", "llamacpp"}
# Cap on the answer length of local models, so that a small model that loses
# track of the JSON cannot generate until the context window is full.
LOCAL_MAX_TOKENS = 2048

# Placeholder used when the key is injected by an outbound proxy (for example a
# Claude Code cloud "network secret") instead of an environment variable.
PROXY_KEY_PLACEHOLDER = "injected-by-proxy"


class OpenAICompatibleClient:
    """OpenAI, Gemini or Ollama through the OpenAI chat-completions API."""

    name = "openai"

    def __init__(self, model: str, preset: str = "openai", base_url: str | None = None,
                 api_key: str | None = None, structured: bool = True,
                 reasoning_effort: str | None = None, max_retries: int = 6,
                 timeout: float = 180.0, max_tokens: int | None = None) -> None:
        import openai  # lazy import

        self._openai = openai
        cfg = OPENAI_PRESETS[preset]
        key = api_key or (os.environ.get(cfg["key_env"]) if cfg["key_env"] else "local")
        if not key:
            if os.environ.get("LLM_KEY_FROM_PROXY"):
                key = PROXY_KEY_PLACEHOLDER
            else:
                raise RuntimeError(
                    f"set {cfg['key_env']} to use the '{preset}' backend "
                    "(or LLM_KEY_FROM_PROXY=1 if a proxy injects the key)")
        # Generous retries: free and low tiers return 429 under rate limits.
        self.local = preset in LOCAL_PRESETS
        if self.local:
            # A laptop GPU can be slow, and local servers queue requests.
            timeout = max(timeout, 900.0)
            max_tokens = max_tokens or LOCAL_MAX_TOKENS
        base_url = base_url or os.environ.get("LLM_BASE_URL") or cfg["base_url"]
        self.client = openai.OpenAI(base_url=base_url, api_key=key,
                                    max_retries=max_retries, timeout=timeout)
        self.base_url = base_url
        if not model and self.local:
            try:
                models = [m.id for m in self.client.with_options(max_retries=1).models.list()]
            except openai.APIConnectionError as exc:
                raise RuntimeError(self._not_running()) from exc
            # LM Studio also lists embedding models, which cannot chat.
            models = [m for m in models if "embed" not in m.lower()]
            if not models:
                raise RuntimeError(f"no chat model is loaded in the local server at {base_url}")
            model = models[0]
        self.model = model
        self.preset = preset
        self.name = preset
        self.structured = structured
        self.reasoning_effort = reasoning_effort
        self.max_tokens = max_tokens

    def _not_running(self) -> str:
        return (f"no local LLM server is answering at {self.base_url}: start it first "
                "(LM Studio: Developer > Start server; llama.cpp: llama-server) "
                "or set LLM_BASE_URL")

    def propose(self, system: str, user: str, context: dict[str, Any]) -> LLMReply:
        kwargs: dict[str, Any] = {}
        if self.reasoning_effort:
            kwargs["reasoning_effort"] = self.reasoning_effort
        if self.max_tokens:
            kwargs["max_tokens"] = self.max_tokens
        if self.structured:
            kwargs["response_format"] = {
                "type": "json_schema",
                "json_schema": {"name": "pid_proposal", "schema": RESPONSE_SCHEMA, "strict": True},
            }
        elif self.json_mode:
            kwargs["response_format"] = {"type": "json_object"}
        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        t0 = time.perf_counter()
        try:
            response = self.client.chat.completions.create(model=self.model, messages=messages, **kwargs)
        except self._openai.APIConnectionError as exc:
            if self.local:
                raise RuntimeError(self._not_running()) from exc
            raise
        except self._openai.BadRequestError as exc:
            # Local servers word this error each in their own way, so for
            # them any 400 on a structured request triggers the fallback.
            if not self.structured or not (self.local or "response_format" in str(exc)):
                raise
            # Some OpenAI-compatible servers reject json_schema: fall back to
            # plain JSON mode and rely on the prompt + parser.
            self.structured = False
            self.json_mode = True
            kwargs["response_format"] = {"type": "json_object"}
            response = self.client.chat.completions.create(model=self.model, messages=messages, **kwargs)
        latency = time.perf_counter() - t0
        text = response.choices[0].message.content or ""
        usage = response.usage
        return LLMReply(
            data=parse_response(text),
            raw_text=text,
            model=response.model or self.model,
            latency_s=latency,
            input_tokens=getattr(usage, "prompt_tokens", None),
            output_tokens=getattr(usage, "completion_tokens", None),
        )


# ------------------------------------------------------------- offline
class HeuristicClient:
    """Rule-based tuner (no LLM). Encodes textbook tuning heuristics.

    It reads the structured ``context`` instead of the prompt text and applies
    one rule per iteration, in priority order: robustness, oscillation,
    overshoot, steady-state error, sluggishness. It serves as an offline
    stand-in for the LLM and as a "classical expert system" reference.
    """

    name = "heuristic"
    model = "rules-v1"

    def propose(self, system: str, user: str, context: dict[str, Any]) -> LLMReply:
        g = dict(context["current_gains"])
        m = context["current_metrics"] or {}
        spec = context["spec"]
        kp, ki, kd = g["kp"], g["ki"], g["kd"]
        ms_max = spec.get("max_sensitivity") or 2.0

        def worse(key: str, limit_key: str) -> bool:
            lim = spec.get(limit_key)
            v = m.get(key)
            return lim is not None and v is not None and v > lim

        if not context.get("last_status_ok", True):
            diag, kp, ki, kd = "Previous proposal rejected; backing off.", kp * 0.8, ki * 0.7, kd * 0.9
        elif m.get("max_sensitivity", 0) > 1.3 * ms_max or not m.get("stable", True):
            diag, kp, ki, kd = "Poor robustness (high Ms).", kp * 0.75, ki * 0.6, kd * 0.85
        elif m.get("settling_time", 0) == float("inf") and m.get("overshoot_pct", 0) > 5:
            diag, kp, ki = "Sustained oscillation.", kp * 0.75, ki * 0.6
        elif worse("overshoot_pct", "max_overshoot_pct"):
            diag, kp, ki = "Excessive overshoot.", kp * 0.85, ki * 0.75
        elif worse("max_sensitivity", "max_sensitivity"):
            diag, kp, ki, kd = "Ms slightly above limit.", kp * 0.9, ki * 0.85, kd
        elif abs(m.get("steady_state_error", 0)) > (spec.get("max_steady_state_error") or 1e9):
            diag, ki = "Steady-state error too large.", ki * 1.4
        elif worse("settling_time", "max_settling_time"):
            if m.get("overshoot_pct", 0) < 2:
                diag, kp, ki = "Sluggish response.", kp * 1.15, ki * 1.35
            else:
                diag, ki = "Slow settling with ringing.", ki * 0.8
        else:
            diag = "All specifications met."
        done = diag == "All specifications met."
        data = {
            "diagnosis": diag,
            "reasoning": "Rule-based adjustment.",
            "kp": kp, "ki": ki, "kd": kd,
            "expected_effect": "",
            "done": done,
        }
        return LLMReply(data=data, raw_text=json.dumps(data), model=self.model)


class ScriptedClient:
    """Returns a fixed sequence of answers (for tests)."""

    name = "scripted"
    model = "scripted"

    def __init__(self, answers: list[dict[str, Any] | str]) -> None:
        self.answers = list(answers)
        self.calls: list[dict[str, Any]] = []

    def propose(self, system: str, user: str, context: dict[str, Any]) -> LLMReply:
        self.calls.append({"system": system, "user": user, "context": context})
        if not self.answers:
            raise RuntimeError("no scripted answers left")
        ans = self.answers.pop(0)
        text = ans if isinstance(ans, str) else json.dumps(ans)
        return LLMReply(data=parse_response(text), raw_text=text, model=self.model)


def make_client(backend: str, model: str | None = None, **kwargs) -> LLMClient:
    """Factory used by the command-line scripts."""
    if backend == "anthropic":
        return AnthropicClient(model=model or "claude-opus-5-5", **kwargs)
    if backend in OPENAI_PRESETS:
        model = model or OPENAI_PRESETS[backend]["default_model"]
        if not model and backend not in LOCAL_PRESETS:
            raise ValueError(f"--model is required for the '{backend}' backend")
        return OpenAICompatibleClient(model=model, preset=backend, **kwargs)
    if backend == "heuristic":
        return HeuristicClient()
    raise ValueError(f"unknown backend '{backend}'")
