import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import achados_llm  # noqa: E402

BUGGY = '''def f(alias):
    x = 1
    name, value = alias.split(" ", 1)
    return name


def g(alias):
    name, value = alias.split(" ", 1)
'''
FIXED = BUGGY.replace('    name, value = alias.split(" ", 1)\n    return', '    name = alias\n    return')
BUG = {"id": "b1", "file": "b1.py", "function": "f", "expression": "x = 1", "failure_kind": "excecao_local"}


def _dataset(tmp_path):
    for folder, text in (("arquivo_com_bug", BUGGY), ("arquivo_corrigido", FIXED)):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "b1.py").write_text(text)
    return tmp_path


def _report(expression, key="rejected_findings"):
    detection = {"candidates": [], "rejected_findings": []}
    detection[key] = [{"file": "d/b1.py", "function": "f", "expression": expression, "violated_property": "ValueError"}]
    return {"detection": detection, "results": []}


def test_a_finding_the_llm_held_back_still_counts_as_found(tmp_path):
    bug = achados_llm.judge(_report("name, value = alias.split(' ', 1)"), BUG, _dataset(tmp_path))
    assert bug["funcao"] and bug["linha"]
    assert bug["achados"][0]["verdict"] == "não enviado ao ESBMC"


def test_a_finding_on_an_unchanged_line_counts_only_for_the_function(tmp_path):
    bug = achados_llm.judge(_report("return name", "candidates"), BUG, _dataset(tmp_path))
    assert bug["funcao"] and not bug["linha"]


def test_a_bug_without_findings_is_missed(tmp_path):
    report = {"detection": {"candidates": [], "rejected_findings": []}, "results": []}
    bug = achados_llm.judge(report, BUG, _dataset(tmp_path))
    assert not bug["funcao"] and not bug["linha"]
    assert "não achou" in achados_llm.render("r", [bug])


def test_changed_lines_ignore_pure_insertions():
    assert achados_llm.changed_lines("a\nb\n", "a\nnew\nb\n") == set()
    assert achados_llm.changed_lines(BUGGY, FIXED) == {3}


def test_an_expression_is_searched_only_inside_the_function():
    assert achados_llm.expression_lines(BUGGY, (7, 8), "alias.split(' ', 1)") == {8}


def test_a_bug_with_several_parts_counts_once_and_needs_no_labelled_expression(tmp_path):
    parts = [{"id": f"b1__p{n}", "bug": "b1", "file": "b1.py", "function": name} for n, name in ((1, "f"), (2, "g"))]
    report = _report("name, value = alias.split(' ', 1)")
    judged = [achados_llm.judge(report, part, _dataset(tmp_path) if not n else tmp_path) for n, part in enumerate(parts)]
    bugs = achados_llm.join_parts(judged, parts)
    assert len(bugs) == 1 and bugs[0]["id"] == "b1" and bugs[0]["linha"]
    assert not judged[1]["funcao"]


def test_a_finding_in_a_function_defined_inside_the_bug_function_counts(tmp_path):
    buggy = "def f(x):\n    if x:\n        def g(y):\n            return y\n    return g\n"
    for folder, text in (("arquivo_com_bug", buggy), ("arquivo_corrigido", buggy.replace("return y", "return -y"))):
        (tmp_path / folder).mkdir()
        (tmp_path / folder / "b1.py").write_text(text)
    report = _report("return y")
    report["detection"]["rejected_findings"][0]["function"] = "f.g"
    assert achados_llm.judge(report, BUG, tmp_path)["linha"]
    report["detection"]["rejected_findings"][0]["function"] = "fg"
    assert not achados_llm.judge(report, BUG, tmp_path)["funcao"]
