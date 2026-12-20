"""Tests for universal OpenAI-compatible LLM/SLM support, reasoning-tag stripping, and Anthropic caching."""

from __future__ import annotations

import io
import json
from urllib import error

import pytest

from research_pipeline.llm.backends import anthropic as anthropic_backend
from research_pipeline.llm.backends import chat_completions
from research_pipeline.llm.backends.anthropic import AnthropicAnalyzer
from research_pipeline.llm.backends.chat_completions import ChatCompletionsAnalyzer
from research_pipeline.llm.backends.factory import build_analyzer
from research_pipeline.models import CodeUnit
from research_pipeline.verify import llm_client
from research_pipeline.verify.llm_client import LLMClient
from research_pipeline.verify.spec import parse_spec


class _FakeHTTPResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


def _unit() -> CodeUnit:
    return CodeUnit(
        path=None, name="f", qualname="f", source="def f(x):\n    return 1 / x\n",
        start_line=1, end_line=2, parameters=["x"], type_hints={},
        operations=[], loops=[], conditionals=[], guards=[], metrics={},
    )


def test_ollama_backend_reads_ollama_base_url_env(monkeypatch):
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://10.0.0.5:11434/v1")
    analyzer = build_analyzer(backend="ollama")
    assert isinstance(analyzer, ChatCompletionsAnalyzer)
    assert analyzer.base_url == "http://10.0.0.5:11434/v1/chat/completions"


def test_openai_compat_backend_uses_base_url_and_api_key(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "http://localhost:1234/v1")
    monkeypatch.setenv("LLM_API_KEY", "secret-token")
    analyzer = build_analyzer(backend="openai_compat", llm_model="qwen2.5-coder:7b")
    assert isinstance(analyzer, ChatCompletionsAnalyzer)
    assert analyzer.base_url == "http://localhost:1234/v1/chat/completions"
    assert analyzer.model == "qwen2.5-coder:7b"
    assert analyzer.api_key == "secret-token"


def test_openai_compat_backend_requires_url_and_model(monkeypatch):
    monkeypatch.delenv("LLM_BASE_URL", raising=False)
    with pytest.raises(ValueError, match="LLM_BASE_URL"):
        build_analyzer(backend="openai_compat", llm_model="llama3")
    with pytest.raises(ValueError, match="--model"):
        build_analyzer(backend="openai_compat", base_url="http://localhost:8000/v1")


def test_chat_completions_falls_back_when_server_rejects_response_format(monkeypatch):
    seen_payloads: list[dict] = []

    def fake_urlopen(req, timeout):
        payload = json.loads(req.data.decode("utf-8"))
        seen_payloads.append(payload)
        if "response_format" in payload:
            raise error.HTTPError(
                req.full_url, 400, "bad request", {},
                io.BytesIO(b'{"error": "response_format json_object is not supported by this model"}'),
            )
        return _FakeHTTPResponse(json.dumps({
            "choices": [{"message": {"content": '<think>checking</think>\n{"findings": []}'}}]
        }).encode("utf-8"))

    monkeypatch.setattr(chat_completions.request, "urlopen", fake_urlopen)
    analyzer = ChatCompletionsAnalyzer(base_url="http://localhost:8000/v1", model="local-slm", api_key="not-needed")
    assert analyzer.analyze(_unit()) == []
    assert len(seen_payloads) == 2
    assert "response_format" in seen_payloads[0]
    assert "response_format" not in seen_payloads[1]


def test_synth_client_openai_compat_strips_think_and_falls_back_on_response_format(monkeypatch):
    seen_payloads: list[dict] = []

    def fake_urlopen(req, timeout):
        payload = json.loads(req.data.decode("utf-8"))
        seen_payloads.append(payload)
        if "response_format" in payload:
            raise error.HTTPError(
                req.full_url, 400, "bad request", {},
                io.BytesIO(b'{"error": "unsupported response_format"}'),
            )
        return _FakeHTTPResponse(json.dumps({
            "choices": [{"message": {"content": '<think>reasoning...</think>\n```json\n{"params": {"x": "int"}}\n```'}}]
        }).encode("utf-8"))

    monkeypatch.setattr(llm_client.request, "urlopen", fake_urlopen)
    client = LLMClient(backend="openai_compat", model="deepseek-r1:7b", base_url="http://localhost:8000/v1")
    result = client.complete("SYS", "USER", json_mode=True)
    assert len(seen_payloads) == 2
    assert "response_format" not in seen_payloads[1]
    assert parse_spec(result.harness).params == {"x": "int"}


def test_parse_spec_handles_slm_think_tags_fences_and_python_literals():
    raw = '<think>need x as int</think>\nHere is the spec:\n```json\n{"params": {"x": "int"}, "assumptions": []}\n```\n'
    spec = parse_spec(raw)
    assert spec.params == {"x": "int"}
    assert spec.assumptions == ()


def test_anthropic_detection_uses_prompt_caching_and_retries(monkeypatch):
    seen_bodies: list[dict] = []

    def fake_urlopen(req, timeout):
        seen_bodies.append(json.loads(req.data.decode("utf-8")))
        if len(seen_bodies) == 1:
            raise error.HTTPError(req.full_url, 529, "overloaded", {}, io.BytesIO(b"busy"))
        return _FakeHTTPResponse(json.dumps({
            "model": "claude-sonnet-5-5",
            "content": [{"type": "text", "text": '{"findings": []}'}],
            "usage": {"input_tokens": 10, "cache_read_input_tokens": 1200, "output_tokens": 5},
        }).encode("utf-8"))

    monkeypatch.setattr(anthropic_backend.request, "urlopen", fake_urlopen)
    monkeypatch.setattr(anthropic_backend.time, "sleep", lambda _s: None)
    analyzer = AnthropicAnalyzer(api_key="test-key", model="claude-sonnet-5-5", v2_detection=True)
    assert analyzer.analyze(_unit()) == []
    assert len(seen_bodies) == 2
    system_blocks = seen_bodies[0]["system"]
    assert isinstance(system_blocks, list)
    assert system_blocks[0]["cache_control"] == {"type": "ephemeral"}
    assert analyzer.telemetry_events[-1]["cached_tokens"] == 1200
    assert analyzer.telemetry_events[-1]["attempts"] == 2


def test_build_synthesizer_forwards_anthropic_api_key_and_ollama_env(monkeypatch):
    import main
    from research_pipeline.cli_args import build_parser

    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    monkeypatch.setenv("OLLAMA_BASE_URL", "http://127.0.0.1:11435/v1")
    args = build_parser().parse_args(["--input", "x.py", "--anthropic-api-key", "cli-key"])
    anth = main._build_synthesizer(args, "anthropic", "claude-sonnet-5-5", None, None, "cli-key")
    assert anth.api_key == "cli-key"
    oll = main._build_synthesizer(args, "ollama", "qwen2.5-coder:7b", None, None, None)
    assert oll.base_url == "http://127.0.0.1:11435/v1/chat/completions"
