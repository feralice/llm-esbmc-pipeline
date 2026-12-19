from pathlib import Path

from research_pipeline.scan.callgraph import build_callgraph
from research_pipeline.verify.caller_handlers import (CAUGHT, ESCAPES_HANDLER, NO_CALLER, NO_HANDLER, PARTLY_CAUGHT,
                                                      caller_handlers, catches)


def _graph(tmp_path: Path, text: str):
    (tmp_path / "m.py").write_text(text, encoding="utf-8")
    return build_callgraph(tmp_path)


# botocore#3917, shortened: the caller expects a bad token but catches ValueError and TypeError only.
TOKEN = """
class Decoder:
    def decode(self, t):
        return self._get(t, ['k'])

    def _get(self, d, path):
        for step in path:
            d = d[step]
        return d

class Pages:
    def __init__(self):
        self._dec = Decoder()

    def parse(self, t):
        try:
            return self._dec.decode(t)
        except (ValueError, TypeError):
            return None
"""


def test_an_exception_the_callers_handler_misses_is_flagged(tmp_path: Path) -> None:
    record = caller_handlers(_graph(tmp_path, TOKEN), "m:Decoder._get", "KeyError")
    assert record["status"] == ESCAPES_HANDLER
    assert record["sites"][0]["caller"] == "Pages.parse"
    assert record["sites"][0]["handlers"] == ["ValueError", "TypeError"]


def test_a_handler_for_a_base_class_catches_it(tmp_path: Path) -> None:
    graph = _graph(tmp_path, TOKEN.replace("(ValueError, TypeError)", "LookupError"))
    assert caller_handlers(graph, "m:Decoder._get", "KeyError")["status"] == CAUGHT
    graph = _graph(tmp_path, TOKEN.replace("(ValueError, TypeError)", "Exception"))
    assert caller_handlers(graph, "m:Decoder._get", "KeyError")["status"] == CAUGHT


def test_no_try_around_any_call(tmp_path: Path) -> None:
    graph = _graph(tmp_path, "def f(d):\n    return d['k']\n\ndef g():\n    return f({})\n")
    assert caller_handlers(graph, "m:f", "KeyError")["status"] == NO_HANDLER


def test_no_caller_in_the_graph(tmp_path: Path) -> None:
    assert caller_handlers(_graph(tmp_path, "def f(d):\n    return d['k']\n"), "m:f", "KeyError")["status"] == NO_CALLER


def test_one_path_caught_and_another_not(tmp_path: Path) -> None:
    graph = _graph(tmp_path, "def f(d):\n    return d['k']\n\n"
                             "def safe():\n    try:\n        return f({})\n    except KeyError:\n        return 0\n\n"
                             "def bare():\n    return f({})\n")
    assert caller_handlers(graph, "m:f", "KeyError")["status"] == PARTLY_CAUGHT


def test_a_call_in_the_handler_or_finally_is_not_protected(tmp_path: Path) -> None:
    graph = _graph(tmp_path, "def f(d):\n    return d['k']\n\n"
                             "def g():\n    try:\n        pass\n    except KeyError:\n        f({})\n    finally:\n"
                             "        f({})\n")
    assert caller_handlers(graph, "m:f", "KeyError")["status"] == NO_HANDLER


def test_catches_follows_the_builtin_hierarchy_and_unknown_names() -> None:
    assert catches("KeyError", ["LookupError"]) is True
    assert catches("KeyError", []) is True  # bare except
    assert catches("KeyError", ["ValueError"]) is False
    assert catches("KeyError", ["botocore.exceptions.ParamError"]) is False  # a project class never catches it
    assert catches("ParamError", ["ParamError"]) is True
    assert catches("ParamError", ["Exception"]) is None  # a project exception: its base is not known here


def test_the_report_names_the_handler_the_exception_escapes() -> None:
    from research_pipeline.verify.run_report import evidence, handler_text
    result = {"verdict": "CONFIRMED", "caller_handlers": {
        "checked": True, "status": ESCAPES_HANDLER,
        "sites": [{"caller": "Pages.parse", "line": 17, "outcome": "escapes", "handlers": ["ValueError", "TypeError"]}]}}
    assert "não captura esta exceção" in handler_text(result)
    assert "Pages.parse (linha 17: except ValueError, TypeError)" in handler_text(result)
    assert "escapa do try do chamador" in evidence(result)
    assert handler_text({"verdict": "CONFIRMED"}) == ""


def test_a_library_class_named_like_a_builtin_does_not_catch_the_builtin() -> None:
    """requests.ConnectionError derives from IOError: it does not catch a built-in ConnectionError. Before 18/12 the
    name was cut to ConnectionError and taken for the built-in class."""
    assert catches("ConnectionError", ["requests.ConnectionError"]) is False
    assert catches("ConnectionError", ["ConnectionError"]) is True
    assert catches("TimeoutError", ["socket.timeout"]) is True  # a standard-library alias of the built-in class
    assert catches("OSError", ["os.error"]) is True


def test_a_project_exception_is_caught_by_its_own_name_or_a_bare_except() -> None:
    """Idea B1: before 18/12 a non-built-in exception never counted as handled, whatever the except said."""
    from research_pipeline.verify.outcome import handles
    assert handles("JSONDecodeError", frozenset({"json.JSONDecodeError"}))
    assert handles("ParamError", frozenset({"BaseException"}))  # how caller_facts writes a bare except
    assert not handles("ParamError", frozenset({"Exception"}))  # base class unknown: not marked handled
    assert not handles("KeyError", frozenset())  # no try around the call
