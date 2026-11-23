import json
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

from research_pipeline.scan.pipeline import summary_markdown
from research_pipeline.scan.remote_duplicates import find_remote_duplicates, github_repository


def _run(stdout: str = "", code: int = 0):
    return lambda *args, **kwargs: SimpleNamespace(stdout=stdout, returncode=code)


@pytest.mark.parametrize("url", ["https://github.com/boto/botocore.git", "git@github.com:boto/botocore.git",
                                 "https://github.com/boto/botocore"])
def test_github_repository_reads_owner_and_name_from_origin(url: str) -> None:
    assert github_repository(Path("."), run=_run(url + "\n")) == "boto/botocore"


def test_github_repository_is_none_off_github_or_without_a_remote() -> None:
    assert github_repository(Path("."), run=_run("https://gitlab.com/a/b.git")) is None
    assert github_repository(Path("."), run=_run("", code=128)) is None


def test_find_searches_issues_and_prs_open_and_closed_with_the_bare_function_name() -> None:
    commands = []

    def run(command, **kwargs):
        commands.append(command)
        kind = command[2]
        rows = [{"number": 7 if kind == "prs" else 3, "title": "t", "state": command[command.index("--state") + 1],
                 "url": "u"}]
        return SimpleNamespace(stdout=json.dumps(rows), returncode=0)
    found = find_remote_duplicates("boto/botocore", "Cls.merge_dicts", run=run)
    assert found["checked"] and len(commands) == 4
    assert {(c[2], c[c.index("--state") + 1]) for c in commands} == {
        ("issues", "open"), ("issues", "closed"), ("prs", "open"), ("prs", "closed")}
    assert all(c[3] == "merge_dicts" and c[c.index("--repo") + 1] == "boto/botocore" for c in commands)
    assert {(i["kind"], i["number"]) for i in found["items"]} == {("issue", 3), ("pr", 7)}


@pytest.mark.parametrize("run", [_run("not json"), _run("[]", code=1), lambda *a, **k: (_ for _ in ()).throw(OSError())])
def test_a_failed_search_is_reported_as_not_checked_never_as_no_duplicate(run) -> None:
    assert find_remote_duplicates("o/r", "f", run=run) == {"checked": False, "items": []}


def test_a_failed_search_raising_a_subprocess_error_is_also_not_checked() -> None:
    def run(*args, **kwargs):
        raise subprocess.TimeoutExpired("gh", 1)
    assert find_remote_duplicates("o/r", "f", run=run)["checked"] is False


def _report(held_duplicates, confirmed_duplicates):
    entry = {"expression": "e", "explanation": "x", "remote_duplicates": held_duplicates,
             "review": {"concrete": True, "valid_for_contract": True, "input": "i", "reason": "r"}}
    result = {"verdict": "CONFIRMED", "reason": "", "replay": {"exception_type": "KeyError"},
              "remote_duplicates": confirmed_duplicates,
              "hypothesis": {"file": "/r/a.py", "function": "g", "suspect_expression": "d[k]"}}
    return {"config": {"root": "/r"}, "graph": {"functions": 1, "modules": 1, "resolved_calls": 0, "call_sites": 0},
            "detection": {"functions": 1, "failed": 0, "hypotheses": 1, "held": 1,
                          "functions_detail": [{"file": "a.py", "function": "f", "held": [entry]}]},
            "verification": {"by_verdict": {"CONFIRMED": 1}}, "levels": {"summary": {"by_level": {}}},
            "results": [result]}


def test_summary_shows_a_possible_duplicate_for_held_and_confirmed_entries() -> None:
    pr = {"checked": True, "items": [{"kind": "pr", "number": 3883, "state": "open", "title": "Pass append_lists", "url": "u"}]}
    text = summary_markdown(_report(pr, pr))
    assert text.count("possível duplicata: pr #3883 (open) Pass append_lists") == 2


def test_summary_tells_apart_no_duplicate_found_and_search_not_done() -> None:
    clean = summary_markdown(_report({"checked": True, "items": []}, {"checked": True, "items": []}))
    failed = summary_markdown(_report({"checked": False, "items": []}, {"checked": False, "items": []}))
    unasked = summary_markdown(_report(None, None))
    assert "nenhuma issue ou PR com o nome da função na busca" in clean
    assert "duplicatas não conferidas" in failed
    assert "duplicata" not in unasked.replace("duplicatas", "") and "nenhuma issue ou PR" not in unasked


def _runner(*answers):
    calls = iter(answers)

    def run(command, **kwargs):
        stdout, code = next(calls)
        return SimpleNamespace(stdout=stdout, returncode=code)
    return run


def test_github_repository_searches_the_upstream_of_a_fork_not_the_fork() -> None:
    info = json.dumps({"isFork": True, "parent": {"name": "botocore", "owner": {"login": "boto"}}})
    run = _runner(("https://github.com/me/botocore.git\n", 0), (info, 0))
    assert github_repository(Path("."), run=run) == "boto/botocore"


@pytest.mark.parametrize("second", [(json.dumps({"isFork": False, "parent": None}), 0), ("not json", 0), ("", 1)])
def test_github_repository_keeps_origin_when_it_is_not_a_fork_or_gh_cannot_tell(second) -> None:
    run = _runner(("https://github.com/me/proj.git\n", 0), second)
    assert github_repository(Path("."), run=run) == "me/proj"


@pytest.mark.parametrize("payload", ["{}", "null", "[1, 2]", '"text"'])
def test_find_treats_a_json_answer_that_is_not_a_list_of_objects_as_not_checked(payload: str) -> None:
    assert find_remote_duplicates("o/r", "f", run=_run(payload)) == {"checked": False, "items": []}


def test_find_treats_undecodable_output_as_not_checked() -> None:
    def run(*args, **kwargs):
        raise UnicodeDecodeError("utf-8", b"\xff", 0, 1, "bad")
    assert find_remote_duplicates("o/r", "f", run=run) == {"checked": False, "items": []}
