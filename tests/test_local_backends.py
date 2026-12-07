"""Local OpenAI-compatible backends (LM Studio, llama.cpp) against a fake
HTTP server, so the real ``openai`` SDK is exercised over the wire."""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

pytest.importorskip("openai")

from llm.prompts import parse_response  # noqa: E402
from llm.providers import make_client  # noqa: E402

ANSWER = {"diagnosis": "d", "reasoning": "r", "kp": 1.5, "ki": 0.4, "kd": 0.2,
          "expected_effect": "e", "done": False}


class FakeServer:
    """Minimal /v1/models and /v1/chat/completions, like llama-server or LM Studio."""

    def __init__(self, models, reject_json_schema=False, content=None):
        self.requests: list[dict] = []
        outer = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def _send(self, code, body):
                data = json.dumps(body).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                self._send(200, {"object": "list",
                                 "data": [{"id": m, "object": "model"} for m in models]})

            def do_POST(self):
                body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                outer.requests.append(body)
                fmt = body.get("response_format", {}).get("type")
                if reject_json_schema and fmt == "json_schema":
                    return self._send(400, {"error": {"message": "unsupported grammar",
                                                      "type": "invalid_request_error"}})
                text = content if content is not None else json.dumps(ANSWER)
                self._send(200, {
                    "id": "x", "object": "chat.completion", "created": 0, "model": body["model"],
                    "choices": [{"index": 0, "finish_reason": "stop",
                                 "message": {"role": "assistant", "content": text}}],
                    "usage": {"prompt_tokens": 100, "completion_tokens": 20, "total_tokens": 120},
                })

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.httpd.server_port}/v1"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self):
        self.httpd.shutdown()


@pytest.fixture
def server(request, monkeypatch):
    kwargs = getattr(request, "param", {})
    srv = FakeServer(**{"models": ["text-embedding-nomic-embed-text-v1.5", "qwen3-4b-instruct-2507"],
                        **kwargs})
    monkeypatch.setenv("LLM_BASE_URL", srv.url)
    for var in ("NO_PROXY", "no_proxy"):           # never send localhost through a proxy
        monkeypatch.setenv(var, "127.0.0.1,localhost")
    yield srv
    srv.close()


def test_lmstudio_picks_chat_model_and_sends_schema(server):
    client = make_client("lmstudio")
    assert client.model == "qwen3-4b-instruct-2507"      # embedding model skipped
    reply = client.propose("sys", "user", {})
    assert reply.data["kp"] == 1.5 and reply.input_tokens == 100
    req = server.requests[0]
    assert req["response_format"]["type"] == "json_schema"
    assert req["max_tokens"] == 2048


@pytest.mark.parametrize("server", [{"models": ["qwen"], "reject_json_schema": True}],
                         indirect=True)
def test_llamacpp_falls_back_to_json_mode(server):
    client = make_client("llamacpp")
    assert client.propose("s", "u", {}).data["ki"] == 0.4
    assert [r["response_format"]["type"] for r in server.requests] == ["json_schema", "json_object"]
    client.propose("s", "u", {})                          # stays in JSON mode
    assert server.requests[-1]["response_format"]["type"] == "json_object"


@pytest.mark.parametrize("server", [{"models": ["qwen3-4b"],
                                     "content": "<think>kp {maybe}</think>" + json.dumps(ANSWER)}],
                         indirect=True)
def test_reasoning_block_is_ignored(server):
    assert make_client("llamacpp").propose("s", "u", {}).data["kd"] == 0.2


def test_server_not_running(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://127.0.0.1:9/v1")
    for var in ("NO_PROXY", "no_proxy"):
        monkeypatch.setenv(var, "127.0.0.1,localhost")
    with pytest.raises(RuntimeError, match="no local LLM server"):
        make_client("lmstudio")


def test_parse_think_block():
    text = "<think>\nI think {kp: 3}\n</think>\n" + json.dumps(ANSWER)
    assert parse_response(text)["kp"] == 1.5
