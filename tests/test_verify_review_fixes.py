"""Regressions for the whole-branch review findings and for library stubs."""

import ast
import sys

import pytest

from research_pipeline.models import ESBMCDirectResult
from research_pipeline.verify.grounding import Grounded, GroundingFailure, ground
from research_pipeline.verify.hypothesis import BugHypothesis
from research_pipeline.verify.loop import precheck
from research_pipeline.verify.outcome import (
    CONFIRMED,
    ESBMC_ERROR,
    UNVALIDATED,
    classify_esbmc,
    final_verdict,
)
from research_pipeline.verify.render import render_program
from research_pipeline.verify.slicing import CallShape
from research_pipeline.verify.replay import ReplayVerdict, concrete_replay
from research_pipeline.verify.spec import InputSpec, spec_problems


def _ground(source, function, expression):
    result = ground(BugHypothesis("x.py", function, expression), source)
    assert isinstance(result, Grounded), result
    return result


# C1: ESBMC UNKNOWN / crash is not "safe".
def test_inconclusive_is_an_error_not_safe():
    result = ESBMCDirectResult(source_file="p.py", status="inconclusive", command=["esbmc"], returncode=139,
                               summary="segfault")
    assert classify_esbmc(result).kind == "error"
    assert final_verdict(classify_esbmc(result), ReplayVerdict("reproduced", "TypeError", 2)) == ESBMC_ERROR


# C2: class constants keep their real value.
def test_class_constant_is_not_a_nondet_receiver_attribute():
    source = "class A:\n    SIZE = 4\n\n    def go(self, n: int) -> int:\n        return n // self.SIZE\n"
    grounded = _ground(source, "A.go", "n // self.SIZE")
    assert grounded.receiver_attrs == ()
    program = render_program(grounded, InputSpec({}, {}, ()))
    assert "    SIZE = 4\n" in program.source


def test_declared_class_annotation_without_value_is_still_an_attribute():
    source = "class A:\n    size: int\n\n    def go(self, n: int) -> int:\n        return n // self.size\n"
    assert _ground(source, "A.go", "n // self.size").receiver_attrs == ("size",)


def test_inherited_members_are_copied_into_the_receiver_class():
    source = ("class Base:\n    LIMIT = 3\n\n    def helper(self):\n        return self.LIMIT - 3\n\n\n"
              "class A(Base):\n    def go(self, n: int) -> int:\n        return n // self.helper()\n")
    grounded = _ground(source, "A.go", "n // self.helper()")
    assert grounded.unsupported == ""
    assert grounded.transforms[0] == "inherited_members_inlined:helper"
    program = render_program(grounded, InputSpec({"n": "int"}, {}, ()))
    body = program.source.split("class A(Base):")[1].split("def _esbmc_main")[0]
    assert "    def helper(self):" in body and "    LIMIT = 3" in body
    assert concrete_replay(program, "go").status == "reproduced"


# I1: a dunder target would be replaced by the shell.


# I2: ESBMC and the replay must see the same exception.
@pytest.mark.parametrize(
    ("kinds", "replayed", "verdict"),
    [
        (["uncaught exception: ZeroDivisionError"], "ZeroDivisionError", CONFIRMED),
        (["IndexError: pop from empty list"], "ZeroDivisionError", UNVALIDATED),
        (["IndexError: pop from empty list"], "IndexError", CONFIRMED),
        (["dereference failure: NULL pointer"], "AttributeError", CONFIRMED),
        (["dereference failure: invalid pointer"], "IndexError", UNVALIDATED),
    ],
)
def test_confirmation_requires_matching_exception(kinds, replayed, verdict):
    reading = classify_esbmc(ESBMCDirectResult(
        source_file="p.py", status="violation_found", command=["esbmc"], returncode=1, summary="",
        details={"violated_properties": kinds, "violated_files": [""] * len(kinds)}))
    assert final_verdict(reading, ReplayVerdict("reproduced", replayed, 3)) == verdict


def test_assumptions_cannot_divide():
    grounded = _ground("def f(a, b):\n    return 1 // b\n", "f", "1 // b")
    problems = spec_problems(InputSpec({"a": "int", "b": "int"}, {}, ("a % b == 0",)), grounded)
    assert problems


def test_self_is_not_an_input_of_a_plain_function():
    grounded = _ground("def f(a):\n    return 1 // a\n", "f", "1 // a")
    assert spec_problems(InputSpec({"a": "int"}, {}, ("self > 0",)), grounded)


# I3: a same-named method of another class raising is not the target.
def test_frame_match_uses_the_target_line_range():
    source = '''class B:
    def run(self, n):
        return [][0]


class A:
    def __init__(self) -> None:
        pass

    def run(self, n):
        return B().run(n)


def _esbmc_main() -> None:
    n: int = nondet_int()
    A().run(n)


_esbmc_main()
'''
    grounded = _ground(source, "A.run", "B().run(n)")
    program = render_program(grounded, InputSpec({"n": "int"}, {}, ()))
    assert concrete_replay(program, "run").status == "reproduced"


# Driver name cannot collide with a target called main.
def test_target_named_main_is_supported():
    grounded = _ground("def main(a):\n    return 1 // a\n", "main", "1 // a")
    program = render_program(grounded, InputSpec({"a": "int"}, {}, ()))
    assert "def _esbmc_main() -> None:" in program.source
    assert concrete_replay(program, "main").status == "reproduced"


def test_an_async_method_is_grounded_through_its_sequential_copy():
    result = ground(BugHypothesis("x.py", "C.f", "1 // a"), "class C:\n    async def f(self, a):\n        return 1 // a\n")
    assert not isinstance(result, GroundingFailure) and "async_to_sync:1" in result.transforms


def test_an_async_method_with_async_for_stays_unsupported():
    source = "class C:\n    async def f(self, a):\n        async for x in a:\n            return 1 // x\n"
    result = ground(BugHypothesis("x.py", "C.f", "1 // x"), source)
    assert isinstance(result, GroundingFailure) and result.unsupported


# Library stubs.
LIB = '''import math
from compat import to_bytes, CompatError
import numpy as np
from helpers import unused_thing


def target(text, n):
    k = to_bytes(text, encoding="utf8")
    m = np.count(text)
    if n < 0:
        raise CompatError("neg")
    return n // (k - m) + math.floor(1.5)
'''


def test_unmodeled_imports_become_declared_stubs():
    grounded = _ground(LIB, "target", "n // (k - m)")
    assert grounded.stub_keys == ("np.count", "to_bytes")
    assert "from compat import" not in grounded.module and "import numpy" not in grounded.module
    assert "import math" in grounded.module
    assert "unused_thing" not in grounded.module
    assert any(t.startswith("stubbed_imports:") for t in grounded.transforms)
    spec = InputSpec({"text": "str", "n": "int"}, {}, (), {"to_bytes": "int", "np.count": "int"})
    program = render_program(grounded, spec)
    tree = ast.parse(program.source)
    names = {n.name for n in tree.body if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert {"to_bytes", "np", "CompatError", "target"} <= names
    assert "def to_bytes(a0=None, encoding=None) -> int:" in program.source
    assert "class CompatError(Exception):" in program.source
    assert concrete_replay(program, "target").status == "reproduced"


def test_missing_stub_type_is_a_spec_problem():
    grounded = _ground(LIB, "target", "n // (k - m)")
    problems = spec_problems(InputSpec({"text": "str", "n": "int"}, {}, ()), grounded)
    assert "stub 'to_bytes': missing return type" in problems


def test_external_base_class_becomes_an_opaque_stub():
    source = "from lib import Base\n\n\nclass A(Base):\n    def go(self, n: int):\n        return 1 // n\n"
    grounded = _ground(source, "A.go", "1 // n")
    assert grounded.unsupported == "" and grounded.externals.classes == {"Base"}


def test_pruned_methods_imports_are_dropped():
    source = ("import json\nfrom lib import heavy\n\n\nclass A:\n    def __init__(self, cfg):\n        self.cfg = heavy(cfg)\n\n"
              "    def unused(self):\n        return json.dumps(self.cfg)\n\n"
              "    def go(self, n: int):\n        return 1 // n\n")
    grounded = _ground(source, "A.go", "1 // n")
    assert "json" not in grounded.module and "heavy" not in grounded.module
    assert grounded.stub_keys == ()


VALUES = '''import six
from compat import compat_os_name, StringMethods, Base, ScrapyDeprecationWarning
import warnings


class Holder(Base):
    def go(self, x, n):
        if isinstance(x, StringMethods) or compat_os_name == "nt":
            warnings.warn("old", category=ScrapyDeprecationWarning)
        return n // six.PY3
'''


def test_external_values_classes_and_warnings_get_stubs():
    grounded = _ground(VALUES, "Holder.go", "n // six.PY3")
    assert grounded.unsupported == ""
    assert grounded.stub_keys == ("compat_os_name", "six.PY3", "warnings.warn")
    spec = InputSpec({"x": "str", "n": "int"}, {}, (),
                     {"compat_os_name": "str", "six.PY3": "int", "warnings.warn": "None"})
    program = render_program(grounded, spec)
    assert "class StringMethods:\n    pass" in program.source
    assert "class Base:\n    pass" in program.source
    assert "class ScrapyDeprecationWarning(Exception):" in program.source
    assert "compat_os_name: str = nondet_str()" in program.source
    assert "class _ns_six:" in program.source and "six: _ns_six = _ns_six()" in program.source
    assert concrete_replay(program, "go").status == "reproduced"


def test_external_decorator_is_blanked_and_the_function_stands_as_written():
    source = ("from lib import deco\n\n\nclass A:\n    @deco(**OPTIONS)\n    def helper(self):\n        return 1\n\n"
              "    def go(self, n: int):\n        return self.helper() // n\n")
    grounded = _ground(source, "A.go", "self.helper() // n")
    assert grounded.unsupported == ""
    assert "external_decorators_removed:deco" in grounded.transforms
    assert "@deco" not in grounded.module
    assert "    def helper(self):" in grounded.module


def test_spread_arguments_to_a_stub_become_keywords_that_are_still_evaluated():
    source = ("import lib\n\n\ndef go(parts: list[str], opts: dict[str, int], n: int):\n"
              "    lib.make(1, *parts, key=2, **opts)\n    return 10 // n\n")
    grounded = _ground(source, "go", "10 // n")
    assert grounded.unsupported == ""
    assert "    lib.make(1, _star0=parts, key=2, _kw0=opts)\n" in grounded.module
    assert grounded.externals.namespaces["lib"]["make"] == CallShape(1, ("_star0", "key", "_kw0"))


def test_dunder_other_than_init_can_be_a_target():
    source = "class A:\n    def __init__(self, xs):\n        self.xs = xs\n\n    def __getitem__(self, i: int):\n        return self.xs[i]\n"
    assert _ground(source, "A.__getitem__", "self.xs[i]").unsupported == ""


# Richer input types (probed on ESBMC 8.5 on 2026-09-29: nested list, dict, bytes, object all convert).
def test_nested_list_dict_and_bytes_render_and_replay():
    source = "def pick(rows, table, raw, i: int, k: str):\n    return rows[0][i] + table[k] + raw[i]\n"
    grounded = _ground(source, "pick", "rows[0][i]")
    spec = InputSpec({"rows": "list[list[int]]", "table": "dict[str, int]", "raw": "bytes"}, {}, ())
    program = render_program(grounded, spec)
    ast.parse(program.source)
    assert "rows: list[list[int]] = []" in program.source
    assert "table: dict[str, int] = {}" in program.source
    assert 'raw: bytes = b"ab"' in program.source
    assert concrete_replay(program, "pick").status == "reproduced"


CRON = '''class HashExpander:
    def __init__(self, cron):
        self.cron = cron

    def do(self, idx: int, text):
        size = len(self.cron.RANGES)
        return self.cron.RANGES[idx] + text.count(self.cron.label()) // size
'''


def test_object_inputs_collect_members_and_become_generated_classes():
    grounded = _ground(CRON, "HashExpander.do", "self.cron.RANGES[idx]")
    assert set(grounded.object_members["self.cron"]) == {"RANGES", "label"}
    assert grounded.object_members["self.cron"]["RANGES"] is None
    assert set(grounded.object_members["text"]) == {"count"}
    spec = InputSpec({"text": "object"}, {"cron": "object"}, (),
                     {"self.cron.RANGES": "list[int]", "self.cron.label": "str", "text.count": "int"})
    assert spec_problems(spec, grounded) == []
    program = render_program(grounded, spec)
    ast.parse(program.source)
    assert "class _Obj_self_cron:" in program.source and "class _Obj_text:" in program.source
    assert "    def label(self) -> str:" in program.source
    assert "self.cron: _Obj_self_cron = _attr_cron" in program.source
    assert concrete_replay(program, "do").status == "reproduced"


def test_object_member_types_are_required_only_when_object_is_chosen():
    grounded = _ground(CRON, "HashExpander.do", "self.cron.RANGES[idx]")
    problems = spec_problems(InputSpec({"text": "str"}, {"cron": "object"}, ()), grounded)
    assert "stub 'self.cron.RANGES': missing return type" in problems
    assert not any("text." in p for p in problems)


def test_tuples_parse_render_and_replay():
    from research_pipeline.verify.spec import TypeShape, parse_type
    assert parse_type("tuple[int, str]") == TypeShape("tuple", items=(TypeShape("int"), TypeShape("str")))
    assert parse_type("tuple[int, list[int]]") is None
    source = "def span(ranges, i: int):\n    lo, hi = ranges[i]\n    return lo // hi\n"
    grounded = _ground(source, "span", "lo // hi")
    program = render_program(grounded, InputSpec({"ranges": "list[tuple[int, int]]"}, {}, ()))
    assert "_v1: tuple[int, int] = (nondet_int(), nondet_int())" in program.source
    assert concrete_replay(program, "span").status == "reproduced"


def test_insisting_on_an_unrepresentable_type_is_unsupported_not_spec_failed(tmp_path, monkeypatch):
    import json

    from research_pipeline.verify import loop
    from research_pipeline.verify.llm_client import SynthResult
    from research_pipeline.verify.outcome import SPEC_FAILED, UNSUPPORTED

    class Insists:
        model = "fake"

        def __init__(self, reply):
            self.reply = reply

        def complete(self, system_prompt, user_prompt, *, json_mode=False):
            return SynthResult(harness=self.reply, raw_response="", model="fake", telemetry={})

    source = "def f(rows, i: int):\n    return rows[i]\n"
    h = BugHypothesis("f.py", "f", "rows[i]")
    kwargs = dict(source=source, esbmc_command=["esbmc"], bound=5, timeout_seconds=30, work_dir=tmp_path)
    typed = loop.verify_hypothesis(h, llm=Insists(json.dumps({"params": {"rows": "list[Callable[[int], int]]"}})), **kwargs)
    assert typed.verdict == UNSUPPORTED and "outside the supported" in typed.reason
    broken = loop.verify_hypothesis(h, llm=Insists("not json"), **kwargs)
    assert broken.verdict == SPEC_FAILED


def test_duplicate_class_names_use_the_class_that_contains_the_target():
    source = ("class K:\n    def other(self):\n        return 1\n\n\n"
              "class K:\n    def __ne__(self, o):\n        return self.xs[0] != o\n")
    grounded = _ground(source, "K.__ne__", "self.xs[0]")
    assert grounded.receiver_attrs == ("xs",)


def test_internal_error_in_one_hypothesis_does_not_stop_the_run(tmp_path, monkeypatch):
    from research_pipeline.verify import loop
    from research_pipeline.verify.outcome import PIPELINE_ERROR

    (tmp_path / "a.py").write_text("def f(a):\n    return 1 // a\n", encoding="utf-8")

    def boom(*args, **kwargs):
        raise KeyError("__ne__")

    monkeypatch.setattr(loop, "verify_hypothesis", boom)
    hypotheses = [BugHypothesis(str(tmp_path / "a.py"), "f", "1 // a")] * 2
    results = loop.run_verify(hypotheses, llm=None, output_dir=tmp_path)
    assert [r["verdict"] for r in results] == [PIPELINE_ERROR, PIPELINE_ERROR]
    assert "KeyError" in results[0]["reason"]


def test_object_anywhere_is_an_opaque_value():
    from research_pipeline.verify.spec import TypeShape, parse_type
    assert parse_type("dict[str, object]") == TypeShape("dict", TypeShape("object"), key="str")
    assert parse_type("list[Optional[object]]") == TypeShape("list", TypeShape("object", optional=True))
    assert parse_type("Any") == TypeShape("object")
    assert parse_type("tuple[str]") == TypeShape("tuple", items=(TypeShape("str"),))
    source = "from lib import load\n\n\ndef f(meta, i: int):\n    rows = load(meta)\n    return [meta][i]\n"
    grounded = _ground(source, "f", "[meta][i]")
    spec = InputSpec({"meta": "dict[str, object]"}, {}, (), {"load": "object"})
    program = render_program(grounded, spec)
    assert "class _Opaque:" in program.source
    assert "_Opaque()" in program.source
    assert concrete_replay(program, "f").status == "reproduced"


def test_esbmc_python_traceback_error_is_preferred_over_mypy_noise():
    from research_pipeline.verify.diagnose import diagnose_esbmc
    out = ("p.py:1: error: Function is missing a type annotation  [no-untyped-def]\n"
           "Traceback (most recent call last):\n  File \"x.py\", line 3\n"
           "TypeError: __init__() takes 1 positional argument but 2 were given\n")
    assert diagnose_esbmc("tool_error", out, "").message.startswith("TypeError: __init__()")


def test_library_chains_are_flattened_to_one_level():
    source = ("import email.utils\nimport http\nimport tornado.web\n\n\n"
              "class H(tornado.web.RequestHandler):\n    pass\n\n\n"
              "def f(s, status: int):\n    t = email.utils.parsedate_tz(s)\n"
              "    return 1 // len(http.RESPONSES.get(status))\n")
    grounded = _ground(source, "f", "1 // len(http.RESPONSES.get(status))")
    assert grounded.unsupported == ""
    assert grounded.stub_keys == ("email_utils.parsedate_tz", "http_RESPONSES.get")
    assert "    t = email_utils.parsedate_tz(s)\n" in grounded.module
    assert any(t.startswith("external_chains_flattened:") for t in grounded.transforms)
    spec = InputSpec({"s": "str"}, {}, (), {"email_utils.parsedate_tz": "object", "http_RESPONSES.get": "str"})
    program = render_program(grounded, spec)
    lines = program.source.splitlines()
    assert [lines[a - 1].strip() for a, _ in program.target_spans] == ["return 1 // len(http_RESPONSES.esbmc_get(status))"]
    assert concrete_replay(program, "f").status == "reproduced"


def test_chain_used_as_base_class_becomes_one_opaque_class():
    source = "import tornado.web\n\n\nclass H(tornado.web.RequestHandler):\n    def go(self, n: int):\n        return 1 // n\n"
    grounded = _ground(source, "H.go", "1 // n")
    assert grounded.unsupported == ""
    assert "class H(tornado_web_RequestHandler):" in grounded.module
    assert grounded.externals.classes == {"tornado_web_RequestHandler"}


def test_class_called_as_constructor_gets_an_init():
    source = "from pandas import MultiIndex\n\n\ndef f(x, n: int):\n    if isinstance(x, MultiIndex):\n        return 0\n    m = MultiIndex(x, names=None)\n    return n // 0\n"
    grounded = _ground(source, "f", "n // 0")
    assert grounded.unsupported == "" and grounded.stub_keys == ()
    program = render_program(grounded, InputSpec({"x": "str"}, {}, ()))
    assert "class MultiIndex:\n    def __init__(self, a0=None, names=None) -> None:\n        pass" in program.source
    assert concrete_replay(program, "f").status == "reproduced"


def test_name_used_as_type_and_namespace_is_a_class_with_static_methods():
    source = "from pandas import MultiIndex\n\n\ndef f(x, n: int):\n    if isinstance(x, MultiIndex):\n        return 0\n    m = MultiIndex.from_tuples(x)\n    return n // m\n"
    grounded = _ground(source, "f", "n // m")
    assert grounded.unsupported == ""
    program = render_program(grounded, InputSpec({"x": "str"}, {}, (), {"MultiIndex.from_tuples": "int"}))
    assert "class MultiIndex:\n    @staticmethod\n    def from_tuples(a0=None) -> int:" in program.source
    assert concrete_replay(program, "f").status == "reproduced"


def test_classmethod_target_is_called_on_the_class():
    source = "class K:\n    LIMIT = 0\n\n    @classmethod\n    def make(cls, a: int):\n        return a // cls.LIMIT\n"
    grounded = _ground(source, "K.make", "a // cls.LIMIT")
    assert grounded.unsupported == ""
    program = render_program(grounded, InputSpec({}, {}, ()))
    assert "    K.make(a)\n" in program.source and "LIMIT = 0" in program.source
    assert concrete_replay(program, "make").status == "reproduced"


def test_init_target_runs_the_real_constructor():
    source = "class A:\n    def __init__(self, x: int, y: int):\n        self.r = x // y\n\n    def other(self):\n        return 1\n"
    grounded = _ground(source, "A.__init__", "x // y")
    assert grounded.unsupported == ""
    program = render_program(grounded, InputSpec({}, {}, ()))
    assert "        self.r = x // y\n" in program.source
    assert "    A(x, y)\n" in program.source
    assert concrete_replay(program, "__init__").status == "reproduced"


def test_failed_original_assert_maps_to_assertion_error():
    kinds = ["assertion ISINSTANCE(param, 0)", "unwinding assertion loop 131"]
    reading = classify_esbmc(ESBMCDirectResult(
        source_file="p.py", status="violation_found", command=["esbmc"], returncode=1, summary="",
        details={"violated_properties": kinds, "violated_files": ["", "x.c"]}))
    assert final_verdict(reading, ReplayVerdict("reproduced", "AssertionError", 14)) == CONFIRMED
    unwinding = classify_esbmc(ESBMCDirectResult(
        source_file="p.py", status="violation_found", command=["esbmc"], returncode=1, summary="",
        details={"violated_properties": ["unwinding assertion loop 3", "dereference failure: invalid pointer"],
                 "violated_files": ["", ""]}))
    assert "AssertionError" not in unwinding.exceptions


def test_replay_ignores_annotations_the_host_does_not_know():
    source = ("def isqrt(n: uint64) -> uint64:\n    return 10 // n\n\n\n"
              "def _esbmc_main() -> None:\n    n: int = nondet_int()\n    isqrt(n)\n\n\n_esbmc_main()\n")
    from research_pipeline.verify.render import Program
    program = Program(source, 5, ((2, 2),), (), (1, 2))
    verdict = concrete_replay(program, "isqrt")
    assert (verdict.status, verdict.exception_type) == ("reproduced", "ZeroDivisionError")


def test_two_level_library_base_class_becomes_one_opaque_class():
    source = "from tornado import httputil\n\n\nclass C(httputil.HTTPConnection):\n    def go(self, n: int):\n        return 1 // n\n"
    grounded = _ground(source, "C.go", "1 // n")
    assert grounded.unsupported == ""
    assert "class C(httputil_HTTPConnection):" in grounded.module
    assert "httputil_HTTPConnection" in grounded.externals.classes


def test_two_level_library_type_in_isinstance_becomes_a_class_not_a_value():
    source = "import six\n\n\ndef f(url, n: int):\n    if not isinstance(url, six.string_types):\n        return 0\n    return 1 // n\n"
    grounded = _ground(source, "f", "1 // n")
    assert grounded.unsupported == ""
    assert "isinstance(url, six_string_types)" in grounded.module
    assert "six_string_types" in grounded.externals.classes
    assert "six.string_types" not in grounded.stub_keys


def test_two_level_value_reads_stay_namespace_stubs():
    source = "import six\n\n\ndef f(n: int):\n    return six.MAXSIZE // n\n"
    grounded = _ground(source, "f", "six.MAXSIZE // n")
    assert grounded.stub_keys == ("six.MAXSIZE",)


def test_sys_is_stubbed_because_esbmc_8_5_cannot_load_it():
    source = "import sys\n\n\ndef f(n: int):\n    return sys.getsizeof(n) // n\n"
    grounded = _ground(source, "f", "sys.getsizeof(n) // n")
    assert grounded.stub_keys == ("sys.getsizeof",)
    assert "stubbed_imports:sys" in grounded.transforms


def test_py2_import_fallback_in_try_block_is_stubbed():
    source = ("try:\n    import Cookie\nexcept ImportError:\n    import http.cookies as Cookie\n\n\n"
              "def f(n: int):\n    c = Cookie.SimpleCookie()\n    return 1 // n\n")
    grounded = _ground(source, "f", "1 // n")
    assert grounded.unsupported == ""
    assert grounded.stub_keys == ("Cookie.SimpleCookie",)
    assert "import Cookie" not in grounded.module and "import http" not in grounded.module
    compile(grounded.module, "m.py", "exec")


def test_import_on_a_compound_line_keeps_the_header():
    source = ("try:\n    import simplejson as json\nexcept ImportError: import ujson as json\n\n\n"
              "def f(s, n: int):\n    json.loads(s)\n    return 1 // n\n")
    grounded = _ground(source, "f", "1 // n")
    assert "except ImportError: pass" in grounded.module
    compile(grounded.module, "m.py", "exec")


def test_import_sharing_a_line_keeps_the_other_statement():
    source = "import six; LIMIT = 3\n\n\ndef f(n: int):\n    return LIMIT // n\n"
    grounded = _ground(source, "f", "LIMIT // n")
    assert "pass; LIMIT = 3" in grounded.module


def test_sys_exit_ends_the_path_and_known_sys_values_are_fixed():
    source = ("import sys\n\n\ndef f(args: list[int]):\n    major = sys.version_info[0]\n    if major < 3:\n        return 0\n"
              "    if not args:\n        sys.exit(1)\n    return args[0] + sys.maxsize\n")
    grounded = _ground(source, "f", "args[0]")
    assert grounded.stub_keys == ()
    program = render_program(grounded, InputSpec({}, {}, ()))
    assert "_esbmc_end_path()" in program.source and "    __ESBMC_assume(False)" in program.source
    assert "version_info: tuple[int, int, int] = ({}, {}, {})".format(*sys.version_info[:3]) in program.source
    replay = concrete_replay(program, "f")
    assert replay.status == "not_reproduced" and replay.exception_type == "", replay
    verdict, _, reason = precheck(BugHypothesis("x.py", "f", "args[0]"), source)
    assert verdict is not None, reason


def test_two_level_value_indexing_is_not_mistaken_for_a_type():
    source = "import six\n\n\ndef f(n: int):\n    return six.TABLE[0] // n\n"
    grounded = _ground(source, "f", "six.TABLE[0] // n")
    assert grounded.stub_keys == ("six.TABLE",)


def test_library_type_also_constructed_is_one_class_so_isinstance_holds():
    source = ("from app import lib\n\n\ndef f(n: int):\n    m = lib.Model(n)\n"
              "    if not isinstance(m, lib.Model):\n        raise TypeError('model')\n    return 1 // n\n")
    grounded = _ground(source, "f", "1 // n")
    assert "m = lib_Model(n)" in grounded.module and "isinstance(m, lib_Model)" in grounded.module
    assert "lib_Model" in grounded.externals.constructors
    program = render_program(grounded, InputSpec({}, {}, ()))
    assert concrete_replay(program, "f").exception_type == "ZeroDivisionError"


def test_an_import_inside_the_function_is_stubbed_like_a_top_level_one():
    source = ("def target(n: int) -> int:\n"
              "    import pandas.core.computation.expressions as expressions\n"
              "    from ..layers import deserialize\n"
              "    expressions.evaluate(n)\n"
              "    deserialize(n)\n"
              "    return 10 // n\n")
    grounded = _ground(source, "target", "10 // n")
    assert "import pandas" not in grounded.module and "from ..layers" not in grounded.module
    assert set(grounded.stub_keys) == {"expressions.evaluate", "deserialize"}
    spec = InputSpec({"n": "int"}, {}, (), {"expressions.evaluate": "None", "deserialize": "None"})
    assert concrete_replay(render_program(grounded, spec), "target").status == "reproduced"


def test_a_stub_returning_bytes_gives_a_statically_sized_value() -> None:
    from research_pipeline.verify.render import _Declarer, _stub_function
    from research_pipeline.verify.slicing import CallShape

    lines = _stub_function("pickle_model", CallShape(positional=1, keywords=()), "bytes", _Declarer())
    assert lines[-1].strip() == "return nondet_bytes(2)"


def test_a_class_the_target_also_builds_with_arguments_keeps_its_constructor() -> None:
    source = ("class Schema:\n    def __init__(self, schema, error=None):\n        self._schema = schema\n"
              "        self._error = error\n\n    def validate(self, data):\n"
              "        if data:\n            return Schema(data, error=self._error).validate(None)\n"
              "        return len(self._schema)\n")
    grounded = _ground(source, "Schema.validate", "len(self._schema)")
    program = render_program(grounded, InputSpec({"data": "int"}, {"_schema": "str", "_error": "Optional[str]"}, ()))
    assert "    def __init__(self, schema, error=None):\n" in program.source
    assert "class _Receiver(Schema):\n    def __init__(self) -> None:\n" in program.source
    assert "    _receiver = _Receiver()\n" in program.source
    assert "receiver_subclass" in program.transforms
    # The inner Schema(data) runs the real constructor, so len() sees the int it was given.
    with pytest.raises(TypeError, match="has no len"):
        exec(compile(program.replay_source, "p.py", "exec"),
             {"nondet_bool": lambda: False, "nondet_int": lambda: 1, "nondet_str": lambda: "ab"})


def test_a_bytes_stub_replays_in_cpython() -> None:
    source = "from codec import encode\n\n\ndef target(n: int) -> int:\n    return encode(n)[2]\n"
    grounded = _ground(source, "target", "encode(n)[2]")
    program = render_program(grounded, InputSpec({"n": "int"}, {}, (), {"encode": "bytes"}))
    verdict = concrete_replay(program, "target")
    assert (verdict.status, verdict.exception_type) == ("reproduced", "IndexError")


def test_the_kept_constructor_keeps_the_methods_it_calls() -> None:
    source = ("class S:\n    def __init__(self, d, e=None):\n        self._setup(d)\n\n"
              "    def _setup(self, d):\n        self.d = d\n\n"
              "    def go(self, n: int) -> int:\n        return S(n, e=1).d // n\n")
    grounded = _ground(source, "S.go", "S(n, e=1).d // n")
    assert "def _setup(self, d):" in grounded.module
    program = render_program(grounded, InputSpec({"n": "int"}, {}, ()))
    verdict = concrete_replay(program, "go")
    assert (verdict.status, verdict.exception_type) == ("reproduced", "ZeroDivisionError")


def test_a_class_with_new_that_builds_itself_is_unsupported() -> None:
    source = ("class S:\n    def __new__(cls, d):\n        return object.__new__(cls)\n\n"
              "    def __init__(self, d):\n        self.d = d\n\n"
              "    def go(self, n: int) -> int:\n        return S(n).d // n\n")
    assert "__new__" in _ground(source, "S.go", "S(n).d // n").unsupported


def test_members_a_helper_uses_on_a_forwarded_input_belong_to_that_input() -> None:
    source = ("def reset(t):\n    t.count = 0\n\n\nclass State:\n    def re_enable(self, task, config=None):\n"
              "        task.failures.clear()\n        reset(task)\n\n"
              "    def set_status(self, task, status):\n        self.re_enable(task)\n"
              "        return 10 // len(task.failures) + status\n")
    grounded = _ground(source, "State.set_status", "10 // len(task.failures)")
    assert {"failures", "count"} <= set(grounded.object_members["task"])


def test_a_helper_parameter_that_receives_an_input_gets_its_type() -> None:
    source = ("class State:\n    def re_enable(self, task, config=None):\n        task.failures.clear()\n\n"
              "    def set_status(self, task, status):\n        self.re_enable(task)\n        return 10 // status\n")
    grounded = _ground(source, "State.set_status", "10 // status")
    program = render_program(grounded, InputSpec({"task": "object", "status": "int"}, {}, (),
                                                 {"task.failures": "list[int]"}))
    assert "def re_enable(self, task: _Obj_task, config=None):" in program.source
    assert "def set_status(self, task: _Obj_task, status: int):" in program.source
    verdict = concrete_replay(program, "set_status")
    assert (verdict.status, verdict.exception_type) == ("reproduced", "ZeroDivisionError")


NESTED = '''class Handler:
    def __init__(self, sched):
        self.sched = sched

    def get(self, n: int):
        data = self.sched.state.collector.latest()
        return data[n]
'''


def test_members_of_an_attribute_chain_become_nested_objects():
    grounded = ground(BugHypothesis("x.py", "Handler.get", "data[n]"), NESTED)
    assert grounded.object_members["self.sched"] == {"state": None}
    assert grounded.object_members["self.sched.state"] == {"collector": None}
    assert set(grounded.object_members["self.sched.state.collector"]) == {"latest"}
    spec = InputSpec({"n": "int"}, {"sched": "object"}, (),
                     stubs={"self.sched.state.collector.latest": "list[int]"})
    assert spec_problems(spec, grounded) == []
    program = render_program(grounded, spec)
    ast.parse(program.source)
    assert program.source.index("class _Obj_self_sched_state_collector:") \
        < program.source.index("class _Obj_self_sched_state:") < program.source.index("class _Obj_self_sched:")
    namespace = {"nondet_int": lambda: 0, "nondet_list": lambda n, elem_type=None: [], "__ESBMC_assume": lambda c: None}
    with pytest.raises(IndexError):
        exec(program.replay_source, namespace)


def test_a_receiver_attribute_only_called_becomes_a_stub_method():
    source = ("from web import RequestHandler\n\n\nclass H(RequestHandler):\n"
              "    def get(self, n: int):\n        page = self.fetch(n)\n        self.write(page)\n"
              "        return 10 // n\n")
    grounded = ground(BugHypothesis("x.py", "H.get", "10 // n"), source)
    program = render_program(grounded, InputSpec({}, {"fetch": "str", "write": "None"}, ()))
    assert "    def fetch(self, a0=None) -> str:" in program.source
    assert "    def write(self, a0=None) -> None:" in program.source
    assert "self.fetch: str" not in program.source


def test_members_of_a_chain_on_a_non_object_input_get_no_class():
    grounded = ground(BugHypothesis("x.py", "Handler.get", "data[n]"), NESTED)
    program = render_program(grounded, InputSpec({"n": "int"}, {"sched": "int"}, ()))
    assert "class _Obj_" not in program.source


def test_a_nested_container_holds_one_item_and_the_outer_two():
    from research_pipeline.verify.render import _Declarer
    lines = _Declarer().declare("rows", "list[dict[str, int]]", "")
    assert sum(line.strip() == "if nondet_bool():" for line in lines) == 2 + 2 * 1


CLOSURE = '''def outer(scale: int):
    limit = 10

    def inner(xs: list[int]):
        return xs[limit] // scale

    def again(n: int):
        return again(n - 1) if n else 0

    return inner
'''


def test_a_function_nested_in_another_is_hoisted_with_its_free_names_as_parameters():
    grounded = ground(BugHypothesis("n.py", "outer.inner", "xs[limit] // scale", line=5), CLOSURE)
    assert isinstance(grounded, Grounded)
    assert [p.name for p in grounded.params] == ["xs", "limit", "scale"]
    assert grounded.transforms[0] == "nested_entry_hoisted:outer.inner"
    program = render_program(grounded, InputSpec({"xs": "list[int]", "limit": "int", "scale": "int"}, {}, ()))
    lines = program.source.splitlines()
    assert [lines[a - 1].strip() for a, _ in program.target_spans] == ["return xs[limit] // scale"]
    namespace = {}
    exec(program.replay_source.split("def _esbmc_main")[0], namespace)
    assert namespace["inner"]([1, 2, 3], limit=1, scale=2) == 1


def test_a_recursive_nested_function_does_not_take_itself_as_a_parameter():
    grounded = ground(BugHypothesis("n.py", "outer.again", "again(n - 1)"), CLOSURE)
    assert isinstance(grounded, Grounded)
    assert [p.name for p in grounded.params] == ["n"]


def test_nested_code_using_nonlocal_stays_unsupported():
    source = "def outer():\n    n = 0\n\n    def bump(k: int):\n        nonlocal n\n        n += 10 // k\n    return bump\n"
    grounded = ground(BugHypothesis("n.py", "outer.bump", "10 // k"), source)
    assert isinstance(grounded, GroundingFailure) and grounded.unsupported


def test_a_member_of_a_stub_result_gets_its_own_stub():
    source = ("import numpy as np\n\n\ndef go(scale: float, xs: list[int]):\n"
              "    tiny = np.finfo(float).tiny\n    np.asarray(xs).sort()\n    return scale / tiny\n")
    grounded = _ground(source, "go", "scale / tiny")
    assert "    tiny = np.finfo__tiny(float)\n" in grounded.module
    assert "    np.asarray(xs).sort()\n" in grounded.module
    assert "external_result_members_flattened:np.finfo__tiny" in grounded.transforms


def test_a_member_of_an_imported_class_result_gets_a_stub_the_precheck_accepts():
    # PyAthena S3Core.call: `raise S3ClientError(e).os_error from e`, S3ClientError imported from the repo.
    from research_pipeline.verify.loop import precheck
    source = ("from helper import Err\n\n\ndef f(e, d: dict):\n    code = Err(e).code\n    return d[code]\n")
    grounded, verdict, reason = precheck(BugHypothesis("n.py", "f", "d[code]"), source)
    assert (verdict, reason) == ("", "") and "Err__code" in grounded.stub_keys


def test_an_opaque_value_accepts_logger_calls():
    source = ("import logging\nlog = logging.getLogger('x')\n\n\ndef f(x):\n"
              "    log.debug('fmt %s', x)\n    log.exception('a')\n    return 1 // x\n")
    grounded = _ground(source, "f", "1 // x")
    program = render_program(grounded, InputSpec({"x": "int"}, {}, (), {"logging.getLogger": "object"}))
    assert "def debug(self" in program.source and "def exception(self" in program.source
    assert concrete_replay(program, "f").status == "reproduced"
