from pathlib import Path

from research_pipeline.scan.pipeline import summary_markdown
from research_pipeline.scan.project_tests import find_test_mentions, project_test_files


def _repo(tmp_path: Path) -> Path:
    files = {
        "pkg/mod.py": "def flatten_rows(df):\n    return df\n",
        "tests/test_mod.py": "from pkg.mod import flatten_rows\n\n\ndef test_it():\n    assert flatten_rows(1) == 1\n",
        "tests/test_other.py": "def test_other():\n    assert 1\n",
        "pkg/test_inner.py": "flatten_rows(2)\n",
        ".venv/tests/test_dep.py": "flatten_rows(3)\n",
    }
    for name, text in files.items():
        path = tmp_path / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def test_project_test_files_are_found_by_the_scan_rules_and_skip_virtualenvs(tmp_path: Path) -> None:
    names = [p.relative_to(tmp_path).as_posix() for p in project_test_files(_repo(tmp_path))]
    assert names == ["pkg/test_inner.py", "tests/test_mod.py", "tests/test_other.py"]


def test_mentions_list_file_line_and_text_up_to_three(tmp_path: Path) -> None:
    hits = find_test_mentions(_repo(tmp_path), "Cls.flatten_rows")
    assert [(h["file"], h["line"]) for h in hits] == [("pkg/test_inner.py", 1), ("tests/test_mod.py", 1),
                                                       ("tests/test_mod.py", 5)]
    assert hits[2]["text"] == "assert flatten_rows(1) == 1"
    assert find_test_mentions(_repo(tmp_path), "flatten_rows")[0]["file"] == "pkg/test_inner.py"


def test_names_that_match_too_much_return_nothing(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    assert find_test_mentions(root, "get") == [] and find_test_mentions(root, "Cls.__init__") == []
    assert find_test_mentions(root, "absent_function") == []


def test_a_word_match_ignores_longer_names(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    (root / "tests" / "test_long.py").write_text("flatten_rows_extra(1)\n", encoding="utf-8")
    assert all(h["file"] != "tests/test_long.py" for h in find_test_mentions(root, "flatten_rows"))


def _report(mentions):
    entry = {"expression": "e", "explanation": "x", "test_mentions": mentions,
             "review": {"concrete": True, "valid_for_contract": True, "input": "i", "reason": "r"}}
    return {"config": {"root": "/r"}, "graph": {"functions": 1, "modules": 1, "resolved_calls": 0, "call_sites": 0},
            "detection": {"functions": 1, "failed": 0, "hypotheses": 0, "held": 1,
                          "functions_detail": [{"file": "a.py", "function": "f", "held": [entry]}]},
            "verification": {"by_verdict": {}}, "levels": {"summary": {"by_level": {}}}, "results": []}


def test_summary_lists_the_tests_that_name_the_function_or_says_there_are_none() -> None:
    with_tests = summary_markdown(_report([{"file": "tests/t.py", "line": 7, "text": "assert f(1) == 2"}]))
    without = summary_markdown(_report([]))
    unasked = summary_markdown(_report(None))
    assert "`tests/t.py:7` `assert f(1) == 2`" in with_tests
    assert "nenhum teste do projeto cita a função" in without
    assert "teste" not in unasked.split("## Retidas")[1].split("##")[0].replace("Retidas", "")
