import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import comparar_bracos as c  # noqa: E402

BUGS = [{"id": "b1", "file": "b1.py", "function": "f", "expression": "a / b", "expected_type": "ZeroDivisionError"},
        {"id": "b2", "file": "b2.py", "function": "g", "expression": "xs[0]", "expected_type": "IndexError"},
        {"id": "b3", "file": "b3.py", "function": "h", "expression": "d[k]", "expected_type": "KeyError"}]
F1, F2, EXTRA = ("b1.py", "f", "a / b"), ("b2.py", "g", "xs[0]"), ("b2.py", "g", "xs[9]")


def _report(findings, verdicts) -> dict:
    items = [{"file": f"/x/{file}", "function": function, "expression": expression} for file, function, expression in findings]
    return {"detection": {"candidates": items, "rejected_findings": []}, "results": [
        {"hypothesis": {"file": i["file"], "function": i["function"], "suspect_expression": i["expression"]},
         "verdict": verdict, "replay": {"exception_type": exception}} for i, (verdict, exception) in zip(items, verdicts)]}


def _reports() -> dict:
    fixed = _report([EXTRA], [("REPRODUCED_CPYTHON", "IndexError")])
    return {
        ("execucao", "com_bug"): _report([F1, F2], [("REPRODUCED_CPYTHON", "ZeroDivisionError"), ("REPRODUCED_CPYTHON", "TypeError")]),
        ("esbmc", "com_bug"): _report([F1, F2], [("UNSUPPORTED", ""), ("CONFIRMED", "IndexError")]),
        ("execucao", "corrigida"): fixed, ("esbmc", "corrigida"): _report([EXTRA], [("NOT_CONFIRMED", "")])}


def test_each_arm_is_scored_on_the_same_bugs() -> None:
    total = c.compare(BUGS, _reports())["total"]
    assert total["so_llm"] == {"acha": 2, "ainda_aponta_na_corrigida": 0, "avisos_com_bug": 2, "avisos_corrigida": 1}
    # b2 raised another exception under execution alone: not that bug
    assert total["execucao"]["acha"] == 1 and total["execucao"]["perdidos_por"] == {"REPRODUCED_CPYTHON": 1}
    assert total["execucao"]["avisos_corrigida"] == 1 and total["esbmc"]["avisos_corrigida"] == 0
    assert total["esbmc"]["perdidos_por"] == {"UNSUPPORTED": 1}
    assert total["pareado"] == {"os_dois": 0, "so_execucao": 1, "so_com_esbmc": 1, "nenhum": 1}


def test_arms_that_start_from_different_findings_are_refused() -> None:
    reports = _reports()
    reports["esbmc", "com_bug"] = _report([F1], [("CONFIRMED", "ZeroDivisionError")])
    with pytest.raises(ValueError, match="mesmos achados"):
        c.compare(BUGS, reports)


def test_a_bug_without_the_expected_exception_is_refused_instead_of_scored_zero() -> None:
    with pytest.raises(ValueError, match="b1"):
        c.compare([{**BUGS[0], "expected_type": None}], _reports())


def test_the_table_names_why_a_bug_was_lost() -> None:
    text = c.render(c.compare(BUGS, _reports()))
    assert "| b1 | quebra | sim | sim | UNSUPPORTED |" in text and "| b3 | quebra | não | LLM não apontou | LLM não apontou |" in text


def test_a_wrong_result_counts_when_only_the_buggy_version_breaks_the_property() -> None:
    bug = {"id": "v", "file": "v.py", "function": "f", "expression": "a + b", "expected_type": None, "failure_kind": "resultado_errado"}
    near, same = ("v.py", "f", "a - b"), ("v.py", "f", "a + b")
    total = c.compare([bug], {
        ("execucao", "com_bug"): _report([near], [("VALUE_CONFIRMED", "")]),
        ("esbmc", "com_bug"): _report([near], [("PROPERTY_REJECTED", "")]),
        ("execucao", "corrigida"): _report([same], [("VALUE_VIOLATION", "")]),
        ("esbmc", "corrigida"): _report([same], [("NOT_CONFIRMED", "")])})["total"]
    assert total["por_tipo"] == {"resultado errado": {"bugs": 1, "so_llm": 1, "execucao": 1, "esbmc": 0}}
    assert total["execucao"]["ainda_aponta_na_corrigida"] == 1 and total["esbmc"]["ainda_aponta_na_corrigida"] == 0
    assert total["esbmc"]["avisos_com_bug"] == 1  # nobody using the tool has the fixed version to reject it
