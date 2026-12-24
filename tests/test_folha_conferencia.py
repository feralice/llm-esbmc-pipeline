import sys
from collections import Counter
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import folha_conferencia as f  # noqa: E402


def test_kappa_of_known_tables() -> None:
    assert f.kappa([("a", "a"), ("b", "b")]) == 1.0
    # 45 yes/yes, 15 yes/no, 25 no/yes, 15 no/no: observed 0.60, chance 0.54
    pairs = [("y", "y")] * 45 + [("y", "n")] * 15 + [("n", "y")] * 25 + [("n", "n")] * 15
    assert f.kappa(pairs) == pytest.approx(0.1304, abs=1e-4)


def test_draw_keeps_the_quota_and_one_finding_per_bug() -> None:
    judged = {f"b{i}": [{"run": f"V8-{m}-r1", "verdict": v, "note": ""} for m in ("opus", "sonnet") for v in f.QUOTA]
              for i in range(60)}
    rows = f.draw(judged)
    assert len({r["bug"] for r in rows}) == len(rows) == 50
    assert Counter(r["verdict"] for r in rows) == f.QUOTA and rows == f.draw(judged)
    with pytest.raises(ValueError):
        f.draw({"b1": judged["b1"]})


def test_the_page_hides_the_version_and_the_grade(monkeypatch) -> None:
    monkeypatch.setattr(f, "parts_of", lambda bug: (Path("."), []))
    monkeypatch.setattr(f, "fix_diff", lambda *a: "-x<1\n+x<2")
    monkeypatch.setattr(f, "functions_text", lambda *a: "def f(): ...")
    row = {"bug": "bip_secreto_1", "run": "V8-opus-5-5-r1", "verdict": "related", "why": "motivo do juiz",
           "expression": "x < 1", "property": "wrong", "note": "nota"}
    page = f.item_html(1, row, {"defect": "d", "trigger": "t"})
    assert not any(word in page for word in ("V8-opus", "motivo do juiz", "bip_secreto", "checked")) and "x&lt;1" in page
