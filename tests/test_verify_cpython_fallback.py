"""Idea B30: replay refused programs in confined CPython and report reproductions apart from ESBMC confirmations."""

from __future__ import annotations

import json
from pathlib import Path

from research_pipeline.models import ESBMCDirectResult
from research_pipeline.verify import esbmc_run, healing, loop
from research_pipeline.verify.hypothesis import BugHypothesis
from research_pipeline.verify.llm_client import SynthResult
from research_pipeline.verify.outcome import (
    CHECKED,
    DEPENDS_ON_LIBRARY,
    INVENTED_NONE,
    REPRODUCED_CPYTHON,
    UNSUPPORTED,
)
from research_pipeline.verify.replay import ReplayVerdict

SOURCE = "def ratio(total, count):\n    return total // count\n"
SPEC = json.dumps({"params": {"total": "int", "count": "int"}})


class _FakeLLM:
    def __init__(self, reply: str = SPEC):
        self._reply = reply

    def complete(self, system: str, prompt: str, json_mode: bool = False) -> SynthResult:
        return SynthResult(harness=self._reply, raw_response=self._reply, model="fake")


def _refused_esbmc():
    def run(path, **_):
        return ESBMCDirectResult(
            source_file=str(path), status="unsupported_case", command=["esbmc"], returncode=1,
            summary="ERROR: feature not supported", stdout="ERROR: feature not supported",
        )
    return run


def test_reproduced_cpython_is_never_counted_as_esbmc_checked():
    assert REPRODUCED_CPYTHON not in CHECKED


def test_cpython_fallback_is_off_by_default_and_on_in_profile_completo():
    from main import build_parser

    assert not build_parser().parse_args(["--mode", "scan", "--input", "."]).cpython_fallback
    assert build_parser().parse_args(["--mode", "scan", "--input", ".", "--profile", "completo"]).cpython_fallback
    assert build_parser().parse_args(["--mode", "scan", "--input", ".", "--cpython-fallback"]).cpython_fallback


def test_refused_program_stays_unsupported_when_fallback_is_off(tmp_path, monkeypatch):
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", _refused_esbmc())
    called = []
    monkeypatch.setattr(loop, "concrete_replay", lambda *a, **k: (called.append(True), ReplayVerdict("reproduced", "ZeroDivisionError", 2))[1])
    h = BugHypothesis("r.py", "ratio", "total // count", category="division_by_zero")
    res = loop.verify_hypothesis(h, llm=_FakeLLM(), source=SOURCE, esbmc_command=["esbmc"], bound=5,
                                 timeout_seconds=30, work_dir=tmp_path, max_repairs=0)
    assert res.verdict == UNSUPPORTED
    assert not called


def test_refused_program_reproduced_in_cpython_becomes_reproduced_cpython(tmp_path, monkeypatch):
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", _refused_esbmc())
    monkeypatch.setattr(loop, "concrete_replay", lambda *a, **k: ReplayVerdict(
        "reproduced", "ZeroDivisionError", 2, message="integer division or modulo by zero"))
    h = BugHypothesis("r.py", "ratio", "total // count", category="division_by_zero")
    res = loop.verify_hypothesis(h, llm=_FakeLLM(), source=SOURCE, esbmc_command=["esbmc"], bound=5,
                                 timeout_seconds=30, work_dir=tmp_path, max_repairs=0, cpython_fallback=True)
    assert res.verdict == REPRODUCED_CPYTHON
    assert "ZeroDivisionError" in res.reason
    assert res.replay["status"] == "reproduced"


def test_cpython_fallback_still_applies_invented_none_and_opaque_filters(tmp_path, monkeypatch):
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", _refused_esbmc())
    src = "def lookup(mapping, key):\n    return mapping.get(key)\n"
    spec = json.dumps({"params": {"mapping": "Optional[dict[str, str]]", "key": "str"}})
    h = BugHypothesis("m.py", "lookup", "mapping.get(key)")

    monkeypatch.setattr(loop, "concrete_replay", lambda *a, **k: ReplayVerdict(
        "reproduced", "AttributeError", 2, message="'NoneType' object has no attribute 'get'"))
    res_none = loop.verify_hypothesis(h, llm=_FakeLLM(spec), source=src, esbmc_command=["esbmc"], bound=5,
                                      timeout_seconds=30, work_dir=tmp_path / "a", max_repairs=0,
                                      none_check=True, cpython_fallback=True)
    assert res_none.verdict == INVENTED_NONE

    monkeypatch.setattr(loop, "concrete_replay", lambda *a, **k: ReplayVerdict(
        "reproduced", "TypeError", 2, message="'_Opaque' object is not subscriptable"))
    res_opaque = loop.verify_hypothesis(h, llm=_FakeLLM(spec), source=src, esbmc_command=["esbmc"], bound=5,
                                        timeout_seconds=30, work_dir=tmp_path / "b", max_repairs=0,
                                        none_check=True, cpython_fallback=True)
    assert res_opaque.verdict == DEPENDS_ON_LIBRARY


def test_cpython_fallback_not_reproduced_keeps_unsupported(tmp_path, monkeypatch):
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", _refused_esbmc())
    monkeypatch.setattr(loop, "concrete_replay", lambda *a, **k: ReplayVerdict("not_reproduced", runs=50))
    h = BugHypothesis("r.py", "ratio", "total // count", category="division_by_zero")
    res = loop.verify_hypothesis(h, llm=_FakeLLM(), source=SOURCE, esbmc_command=["esbmc"], bound=5,
                                 timeout_seconds=30, work_dir=tmp_path, max_repairs=0, cpython_fallback=True)
    assert res.verdict == UNSUPPORTED
    assert res.replay["status"] == "not_reproduced"


def test_cpython_fallback_runs_after_healing_gives_up(tmp_path, monkeypatch):
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", _refused_esbmc())
    replay_calls = []

    def fake_replay(*a, **k):
        replay_calls.append(True)
        return ReplayVerdict("reproduced", "ZeroDivisionError", 2, message="integer division or modulo by zero")

    monkeypatch.setattr(loop, "concrete_replay", fake_replay)

    class _NoOpHealer:
        def refresh(self):
            return 1

        def propose(self, *a, **k):
            return None

        def learn(self, *a, **k):
            pass

    h = BugHypothesis("r.py", "ratio", "total // count", category="division_by_zero")
    res = healing.verify_with_healing(
        h, healer=_NoOpHealer(), source=SOURCE, rounds=1,
        llm=_FakeLLM(), esbmc_command=["esbmc"], bound=5,
        timeout_seconds=30, work_dir=tmp_path, max_repairs=0, cpython_fallback=True,
    )
    assert res.verdict == REPRODUCED_CPYTHON
    assert len(replay_calls) == 1
