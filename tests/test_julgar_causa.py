import json
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import julgar_causa as j  # noqa: E402

ROWS = [{"run": "V0-secreto", "function": "f", "expression": "xs[0]", "property": "IndexError", "note": "empty list"},
        {"run": "V1-secreto", "function": "f", "expression": "n / d", "property": "ZeroDivisionError", "note": "d is 0"}]


def test_the_judge_does_not_see_which_run_wrote_each_finding() -> None:
    text = j.judge_prompt({"defect": "x"}, "def f(): ...", ROWS)
    assert "secreto" not in text and "empty list" in text and "Finding 2" in text


def test_a_missing_or_repeated_verdict_is_an_error() -> None:
    ok = [{"number": 2, "why": "b", "verdict": "different"}, {"number": 1, "why": "a", "verdict": "same_defect"}]
    assert [r["verdict"] for r in j.attach(ROWS, ok)] == ["same_defect", "different"]
    with pytest.raises(ValueError):
        j.attach(ROWS, ok[:1])
    with pytest.raises(ValueError):
        j.attach(ROWS, [ok[0], ok[0]])


def test_score_counts_a_bug_once_and_keeps_missed_bugs() -> None:
    same = {**ROWS[0], "verdict": "same_defect"}
    judged = {"b1": {"findings": [same, same, {**ROWS[1], "verdict": "related"}]}, "b2": {"findings": []}}
    table = j.score(judged, ["V0-secreto", "V1-secreto"])
    assert table["V0-secreto"] == {"bugs": 2, "causa_certa": 1, "so_parecido": 0, "achados": 2}
    assert table["V1-secreto"]["causa_certa"] == 0 and table["V1-secreto"]["so_parecido"] == 1


def test_a_second_round_only_judges_new_findings(tmp_path, monkeypatch) -> None:
    calls = []

    def ask(self, kind, bug, system, user, schema):
        calls.append(kind)
        if kind == "criterios":
            return {"defect": "d"}
        return {"verdicts": [{"number": 1, "why": "", "verdict": "same_defect"}]}

    monkeypatch.setattr(j.Judge, "ask", ask)
    monkeypatch.setattr(j, "parts_of", lambda bug: (tmp_path, []))
    monkeypatch.setattr(j, "fix_diff", lambda *a: "")
    monkeypatch.setattr(j, "collect", lambda runs, bug, parts: ROWS[:len(runs)])
    judge = j.Judge(tmp_path, "m", "medium")
    judge.bug("b", [Path("V0")])
    judge.bug("b", [Path("V0"), Path("V1")])
    assert calls == ["criterios", "juiz", "juiz"]
    assert len(json.loads((tmp_path / "b.json").read_text())["findings"]) == 2


def test_the_blocks_of_one_version_share_a_label() -> None:
    assert j.label(Path("x/V0-sonnet-5-5-r1/b3")) == "V0-sonnet-5-5-r1" and j.label(Path("x/rodada")) == "rodada"
