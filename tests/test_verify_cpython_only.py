"""--verify-with cpython: the "LLM + execution" arm never calls ESBMC."""

from __future__ import annotations

import json

import pytest

from research_pipeline.verify import esbmc_run, loop
from research_pipeline.verify.hypothesis import BugHypothesis
from research_pipeline.verify.levels import consolidate, level_summary
from research_pipeline.verify.llm_client import SynthResult
from research_pipeline.verify.outcome import (
    CHECKED,
    DEPENDS_ON_LIBRARY,
    NOT_REPRODUCED_CPYTHON,
    REPRODUCED_CPYTHON,
    UNSUPPORTED,
)
from research_pipeline.verify.hypothesis import VALUE_ORACLE

INTS = json.dumps({"params": {"total": "int", "count": "int"}})


class _FakeLLM:
    def __init__(self, reply: str = INTS):
        self.reply, self.prompts = reply, []

    def complete(self, system: str, prompt: str, json_mode: bool = False) -> SynthResult:
        self.prompts.append(prompt)
        return SynthResult(harness=self.reply, raw_response=self.reply, model="fake")


@pytest.fixture(autouse=True)
def no_esbmc(monkeypatch):
    def refuse(*_args, **_kwargs):
        raise AssertionError("chamou o ESBMC")
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", refuse)
    monkeypatch.setattr(loop, "check", refuse)
    monkeypatch.setattr(loop, "convert", refuse)


def _run(source: str, expression: str, tmp_path, llm=None, **kwargs):
    h = BugHypothesis("r.py", "ratio", expression, **kwargs)
    return loop.verify_hypothesis(h, llm=llm or _FakeLLM(), source=source, esbmc_command=["esbmc"], bound=5,
                                  timeout_seconds=30, work_dir=tmp_path, cpython_only=True)


def test_a_real_failure_is_reproduced_by_running_the_code(tmp_path):
    res = _run("def ratio(total, count):\n    return total // count\n", "total // count", tmp_path)
    assert (res.verdict, res.replay["exception_type"], res.decided_by) == (REPRODUCED_CPYTHON, "ZeroDivisionError", "cpython")


def test_guarded_code_is_not_reproduced_and_is_not_called_checked(tmp_path):
    llm = _FakeLLM()
    res = _run("def ratio(total, count):\n    if count == 0:\n        return 0\n    return total // count\n",
               "total // count", tmp_path, llm)
    assert res.verdict == NOT_REPRODUCED_CPYTHON and NOT_REPRODUCED_CPYTHON not in CHECKED
    assert len(llm.prompts) == 1  # a clean run is an answer, not a reason to repair


def test_a_failure_elsewhere_goes_back_to_the_llm_within_the_repair_budget(tmp_path):
    llm = _FakeLLM()
    res = _run("def ratio(total, count):\n    [1][total * 0 + 5]\n    return total // count\n", "total // count", tmp_path, llm)
    assert res.verdict == NOT_REPRODUCED_CPYTHON and len(llm.prompts) == 3
    assert "IndexError" in llm.prompts[1]


def test_wrong_result_hypotheses_stop_before_the_llm(tmp_path):
    llm = _FakeLLM()
    res = _run("def ratio(total, count):\n    return total\n", "total", tmp_path, llm, oracle=VALUE_ORACLE)
    assert res.verdict == UNSUPPORTED and not llm.prompts


def test_levels_count_execution_apart_from_esbmc():
    def row(number, verdict, **extra):
        return {"hypothesis": {"hypothesis_id": str(number), "file": "f", "function": "g"}, "verdict": verdict, **extra}
    summary = level_summary(consolidate([
        row(1, REPRODUCED_CPYTHON), row(2, DEPENDS_ON_LIBRARY, decided_by="cpython"), row(3, DEPENDS_ON_LIBRARY),
        row(4, NOT_REPRODUCED_CPYTHON, decided_by="cpython")]))
    assert summary["reproduced_cpython"] == 1 and summary["by_level"]["cpython_only"] == 2 and summary["esbmc_verdict"] == 1
    assert summary["llm_only_by_limit"]["cpython_not_reproduced"] == 1


def test_the_scan_refuses_the_mode(monkeypatch, capsys):
    import main
    monkeypatch.setattr("sys.argv", ["main.py", "--mode", "scan", "--input", ".", "--verify-with", "cpython"])
    assert main.main() == 1 and "scan" in capsys.readouterr().err
