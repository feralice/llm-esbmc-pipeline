import json
import subprocess
from pathlib import Path

import pytest

from research_pipeline.llm.backends.agy_cli import AgyCliAnalyzer
from research_pipeline.llm.backends.factory import build_analyzer
from research_pipeline.llm.rate_limit import UsageLimitReached
from research_pipeline.preprocess import preprocess_file

_FINDING = {"finding_type": "suspected_bug", "explanation": "y pode ser 0", "verifiable": True, "confidence": "high",
            "metadata": {"expression": "x // y", "line": 2}}


def _stream(result: dict, *steps: dict) -> str:
    lines = [{"event": "step_update", "step_update": s} for s in steps] + [{"event": "result", "result": result}]
    return "warning: aviso qualquer\n" + "\n".join(json.dumps(line) for line in lines)


def _fake(monkeypatch, stdout: str, code: int = 0) -> dict:
    seen: dict = {}

    def run(command, **kwargs):
        seen.update(command=command, **kwargs)
        return subprocess.CompletedProcess(command, code, stdout, "")
    monkeypatch.setattr(subprocess, "run", run)
    return seen


@pytest.fixture
def unit(tmp_path: Path):
    source = tmp_path / "sample.py"
    source.write_text("def divide(x: int, y: int) -> int:\n    return x // y\n", encoding="utf-8")
    return preprocess_file(source)[0]


_OK = {"status": "SUCCESS", "structured_output": {"findings": [_FINDING]},
       "usage": {"input_tokens": 18411, "output_tokens": 65, "cache_read_tokens": 100}}


def test_the_call_denies_every_tool_and_drops_api_keys(monkeypatch, unit):
    monkeypatch.setenv("GEMINI_API_KEY", "segredo")
    seen = _fake(monkeypatch, _stream(_OK, {"step_type": "agent_response"}))
    analyzer = build_analyzer(backend="agy_cli", llm_model="gemini-4-neon-medium", v2_detection=True)
    findings = analyzer.analyze(unit)
    assert [f.metadata["expression"] for f in findings] == ["x // y"]
    deny = json.loads(seen["command"][seen["command"].index("--settings") + 1])["permissions"]["deny"]
    assert {"read_file(*)", "command(*)", "mcp(*)", "read_url(*)"} <= set(deny)
    assert "GEMINI_API_KEY" not in seen["env"]
    event = analyzer.telemetry_events[0]
    assert (event["prompt_tokens"], event["completion_tokens"], event["billing"]) == (18411, 65, "assinatura")


def test_an_answer_that_tried_a_tool_is_rejected(monkeypatch, unit):
    _fake(monkeypatch, _stream(_OK, {"step_type": "tool", "tool_name": "read_file", "state": "ERROR"}))
    with pytest.raises(RuntimeError, match="read_file"):
        AgyCliAnalyzer(v2_detection=True).analyze(unit)


def test_quota_stops_the_run(monkeypatch, unit):
    _fake(monkeypatch, _stream({"status": "ERROR", "error": "RESOURCE_EXHAUSTED: quota"}), code=1)
    with pytest.raises(UsageLimitReached):
        AgyCliAnalyzer(v2_detection=True).analyze(unit)
