from __future__ import annotations

import ast

from research_pipeline.verify.callee_stubs import stub_callees

STUB = "class logging:\n    @staticmethod\n    def getLogger(a0=None) -> int:\n        _stub_value: int = nondet_int()\n        return _stub_value\n"
SRC = (
    "def typed(x: int) -> int:\n    return x.bad\n\n"
    "def nothing(x: int) -> None:\n    x.bad\n\n"
    "def untyped(x):\n    return x.bad\n\n"
    "def weird(x: int) -> 'Callable[..., int]':\n    return x.bad\n\n"
    "def target(x: int) -> int:\n    return typed(x) + untyped(x)\n"
)


def test_typed_callee_becomes_nondet_stub():
    out, report = stub_callees(SRC, "target")
    assert "typed" in report.stubbed and "nondet_int()" in out
    assert "return typed(x) + untyped(x)" in out


def test_none_callee_becomes_pass():
    out, report = stub_callees(SRC, "target")
    assert "nothing" in report.stubbed
    assert "x.bad\n" not in out.split("def nothing")[1].split("def ")[0]


def test_untyped_and_unsupported_are_left_and_reported():
    out, report = stub_callees(SRC, "target")
    assert report.no_return_type == ("untyped",) and report.unsupported_type == ("weird",)
    assert out.count("x.bad") == 2


def test_generated_stub_and_init_are_untouched():
    src = STUB + "class C:\n    def __init__(self) -> None:\n        self.v: int = 1\n" + SRC
    out, _ = stub_callees(src, "target")
    assert "self.v: int = 1" in out and "_stub_value: int = nondet_int()" in out


def test_result_is_valid_python():
    ast.parse(stub_callees(SRC, "target")[0])


def test_method_of_a_class_is_stubbed_and_named_with_its_class():
    src = "class C:\n    def get(self) -> str:\n        return self.x.bad\n\n    def run(self) -> int:\n        return len(self.get())\n"
    out, report = stub_callees(src, "C.run")
    assert report.stubbed == ("C.get",) and "nondet_str()" in out and "self.x.bad" not in out
    assert "return len(self.get())" in out


def test_generator_is_left_alone():
    src = "def gen(x: int) -> list[int]:\n    yield x.bad\n\ndef target(x: int) -> int:\n    return 1\n"
    out, report = stub_callees(src, "target")
    assert report.unsupported_type == ("gen",) and "yield x.bad" in out
