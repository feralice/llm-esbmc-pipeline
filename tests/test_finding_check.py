import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import conferir_achados as c  # noqa: E402

from research_pipeline.preprocess import preprocess_file  # noqa: E402
from research_pipeline.llm.context_request import ContextRequestingAnalyzer  # noqa: E402
from research_pipeline.llm.detection_cache import _fingerprint  # noqa: E402
from research_pipeline.llm.finding_check import CheckingAnalyzer, check_findings, check_request, render_checked  # noqa: E402
from research_pipeline.llm.rate_limit import UsageLimitReached  # noqa: E402
from research_pipeline.models import Finding  # noqa: E402

FINDINGS = [{"expression": "xs[0]", "violated_property": "IndexError", "note": "empty"},
            {"expression": "n / d", "violated_property": "ZeroDivisionError", "note": "d is 0"}]


def _check(number: int, verdict: str) -> dict:
    return {"number": number, "verdict": verdict, "likelihood": 3, "reason": "r"}


def test_answers_follow_the_order_of_the_findings() -> None:
    got = check_findings(lambda *a: {"checks": [_check(2, "refuted"), _check(1, "real")]}, "def f(): ...", "", FINDINGS)
    assert [g["verdict"] for g in got] == ["real", "refuted"]


@pytest.mark.parametrize("numbers", [[1], [1, 1], [1, 3], [1, 2, 2]])
def test_a_missing_or_repeated_answer_is_an_error(numbers) -> None:
    with pytest.raises(ValueError):
        check_findings(lambda *a: {"checks": [_check(n, "real") for n in numbers]}, "", "", FINDINGS)


def test_no_findings_means_no_call() -> None:
    assert check_findings(lambda *a: pytest.fail("chamou a LLM"), "", "", []) == []


def test_project_code_only_appears_when_there_is_some() -> None:
    assert "PROJECT_CODE" not in check_request("c", "", FINDINGS) and "helper" in check_request("c", "helper", FINDINGS)


def test_cases_join_findings_and_requested_context(tmp_path) -> None:
    source = tmp_path / "bug.py"
    source.write_text("def load(x):\n    return load.cache[x]\n")
    item = {"file": str(source), "function": "load", "expression": "e", "violated_property": "p", "note": "n"}
    (tmp_path / "v2_verify_report.json").write_text(json.dumps({"detection": {"candidates": [item], "rejected_findings": [item]}}))
    (tmp_path / "pedidos_de_contexto.jsonl").write_text(json.dumps({"file": "bug.py", "function": "load", "context": "ctx"}) + "\n")
    case = c.cases_of([tmp_path])["bug.py"]
    assert len(case["findings"]) == 2 and case["context"] == "ctx"
    assert "load" not in c.neutral_code(source, {"load"})


class _Inner:
    model, v2_variants = "m", ("A26",)

    def __init__(self, answer) -> None:
        self.telemetry_events, self.answer = [], answer

    def analyze(self, unit):
        return [Finding("1", "s", "suspected_bug", "", "", note, [], True, "high", {"expression": expression})
                for expression, note in (("a", "fraco"), ("b", "forte"))]

    def _run_cli(self, system, user, schema=None):
        if isinstance(self.answer, Exception):
            raise self.answer
        return {"payload": {"checks": self.answer}, "usage": {}}


@pytest.fixture
def unit(tmp_path):
    source = tmp_path / "m.py"
    source.write_text("def load(a, b):\n    return a / b\n")
    return preprocess_file(source)[0]


def test_the_most_likely_finding_comes_first_and_none_is_dropped(unit, tmp_path) -> None:
    log = tmp_path / "log.jsonl"
    analyzer = CheckingAnalyzer(_Inner([{**_check(1, "refuted"), "likelihood": 1}, {**_check(2, "real"), "likelihood": 4}]),
                                "claude_cli", log)
    assert [f.metadata["expression"] for f in analyzer.analyze(unit)] == ["b", "a"]
    assert len(analyzer.telemetry_events) == 1
    text = render_checked(log)
    assert text.index("Lista principal") < text.index("forte") < text.index("Menos prováveis") < text.index("fraco")


def test_a_failed_check_keeps_the_findings_but_a_usage_limit_stops(unit, tmp_path) -> None:
    log = tmp_path / "log.jsonl"
    found = CheckingAnalyzer(_Inner(RuntimeError("x")), "claude_cli", log).analyze(unit)
    assert [f.metadata["expression"] for f in found] == ["a", "b"] and "Sem conferência: 2" in render_checked(log)
    with pytest.raises(UsageLimitReached):
        CheckingAnalyzer(_Inner(UsageLimitReached("fim")), "claude_cli", log).analyze(unit)


def test_the_cache_tells_checked_detections_apart_and_variants_reach_the_inner(tmp_path) -> None:
    inner = _Inner([])
    checking = CheckingAnalyzer(inner, "claude_cli", tmp_path / "l")
    assert _fingerprint(ContextRequestingAnalyzer(inner, "c", tmp_path, tmp_path / "x"), "p") != _fingerprint(
        ContextRequestingAnalyzer(checking, "c", tmp_path, tmp_path / "x"), "p")
    checking.v2_variants = ("A1",)
    assert inner.v2_variants == ("A1",)
