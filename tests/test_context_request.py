import json
import textwrap
from dataclasses import replace
from pathlib import Path

import pytest

from research_pipeline.llm.context_request import (
    ContextRequestingAnalyzer,
    look_up,
    project_root,
    with_requested_context,
)
from research_pipeline.llm.prompts import build_user_prompt, load_system_prompt
from research_pipeline.preprocess import preprocess_file


@pytest.fixture
def project(tmp_path: Path):
    root = tmp_path / "projects" / "bug_1"
    (root / "pkg").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "pkg/a.py").write_text(
        "LIMIT = 3\n\nclass Box:\n    def __init__(self):\n        self.size = None\n\n"
        "    def helper(self):\n        return None\n\n    def run(self, x):\n        return self.helper() + x\n\n"
        "    def caller(self):\n        return self.run(None)\n", encoding="utf-8")
    (root / "pkg/b.py").write_text("def helper():\n    return 'other'\n", encoding="utf-8")
    (root / "tests/test_a.py").write_text("def helper():\n    return 'secret of the test'\n", encoding="utf-8")
    (root / "old.py").write_text("print 'python 2', helper\n", encoding="utf-8")
    data = tmp_path / "bug_1__p2.py"
    data.write_text("class Box:\n    def run(self, x):\n        return self.helper() + x\n", encoding="utf-8")
    return tmp_path / "projects", root, next(u for u in preprocess_file(data) if u.name == "run")


def test_finds_the_project_of_a_part(project):
    sources, root, unit = project
    assert project_root(sources, unit) == root


def test_own_class_comes_first_and_tests_never_appear(project):
    _, root, unit = project
    text = look_up(root, unit, [{"name": "self.helper", "what": "definition"}])
    assert text.index("Box.helper") < text.index("'other'")
    assert "secret" not in text


def test_usages_of_the_target_hide_its_name_and_skip_its_own_body(project):
    _, root, unit = project
    text = look_up(root, unit, [{"name": "target_function", "what": "usages"}])
    assert "self.target_function(None)" in text
    assert "run" not in text


def test_constant_unknown_name_and_hostile_name(project):
    _, root, unit = project
    text = look_up(root, unit, [{"name": "LIMIT", "what": "definition"}, {"name": "nope", "what": "definition"},
                                {"name": "../../etc/passwd", "what": "definition"}])
    assert "LIMIT = 3" in text
    assert text.count("(not found in the project)") == 2


def test_requested_context_reaches_the_prompt(project):
    sources, _, unit = project
    asked = []

    def ask(system, user, schema):
        asked.append((system, user))
        return {"requests": [{"name": "helper", "what": "definition", "why": "may be None"}]}

    enriched, requests = with_requested_context(ask, unit, sources, ("s", "u"))
    assert asked == [("s", "u")] and requests[0]["name"] == "helper"
    prompt = build_user_prompt(enriched, include_smells=False, v2_variants=("A26", "A15", "A27"))
    assert "<UNTRUSTED_CONTEXT_PROJECT>" in prompt and "return None" in prompt
    assert "UNTRUSTED_CONTEXT_PROJECT" not in build_user_prompt(enriched, include_smells=False, v2_variants=("A26", "A15"))
    assert "## PROJECT CONTEXT" in load_system_prompt(include_smells=False, v2_detection=True,
                                                      v2_variants=("A26", "A15", "A27"))


def test_missing_project_is_an_error(project, tmp_path):
    _, _, unit = project
    (tmp_path / "empty").mkdir()
    with pytest.raises(ValueError, match="não encontrado"):
        with_requested_context(lambda *_: {"requests": []}, unit, tmp_path / "empty", ("s", "u"))


class _Inner:
    model, v2_variants = "m", ("A26", "A15", "A27")

    def __init__(self):
        self.telemetry_events, self.seen = [], []

    def _run_cli(self, system, user, schema=None):
        return {"payload": {"requests": [{"name": "helper", "what": "definition", "why": "w"}]}, "usage": {}}

    def analyze(self, unit):
        self.seen.append(unit)
        return []


def test_analyzer_asks_first_logs_the_request_and_counts_the_call(project, tmp_path):
    sources, _, unit = project
    inner, log = _Inner(), tmp_path / "log.jsonl"
    analyzer = ContextRequestingAnalyzer(inner, "claude_cli", sources, log)
    assert analyzer.analyze(unit) == [] and analyzer.model == "m"
    assert "return None" in inner.seen[0].requested_context
    assert len(inner.telemetry_events) == 1
    assert json.loads(log.read_text())["requests"][0]["name"] == "helper"


def test_backend_without_a_second_call_is_refused(tmp_path):
    with pytest.raises(ValueError, match="A27"):
        ContextRequestingAnalyzer(object(), "openai", tmp_path, tmp_path / "log")


def test_two_equal_names_are_told_apart_by_the_code(project):
    _, root, unit = project
    (root / "a_first.py").write_text("class Box:\n    def helper(self):\n        return 'wrong box'\n\n"
                                    "    def run(self, x):\n        return x\n", encoding="utf-8")
    for source in (unit.source, textwrap.indent(unit.source, "    ")):
        text = look_up(root, replace(unit, source=source), [{"name": "self.helper", "what": "definition"}])
        assert text.index("pkg/a.py") < text.index("a_first.py")


def test_near_usages_are_shown_once_and_a_long_class_keeps_its_attributes(project):
    _, root, unit = project
    (root / "pkg/big.py").write_text(
        "from pkg.a import LIMIT\nx = LIMIT\ny = LIMIT\n\nclass Big:\n    def __init__(self, n):\n        self.n = n\n"
        "        other = 1\n\n    def long(self):\n" + "        call()\n" * 400, encoding="utf-8")
    text = look_up(root, unit, [{"name": "LIMIT", "what": "usages"}, {"name": "Big", "what": "definition"}])
    assert text.count("y = LIMIT") == 1
    assert "self.n = n" in text and "other = 1" not in text and "call()" not in text.split("### definition")[1]
