from __future__ import annotations

import ast

from research_pipeline.verify.suspect_slice import slice_to_suspect


def test_drops_unrelated_and_later_statements():
    src = "def target(a: int, b: int) -> int:\n    log = a + 1\n    d = b - 1\n    r = a // d\n    print(r)\n    return r\n"
    out, report = slice_to_suspect(src, "target", "a // d")
    assert "d = b - 1" in out and "log = a + 1" not in out and "print(r)" not in out
    assert (report.kept, report.dropped) == (2, 3)


def test_keeps_enclosing_loop_and_guard():
    src = ("def target(xs: list[int]) -> int:\n    t = 0\n    for x in xs:\n        if x > 0:\n"
           "            t = 10 // x\n        else:\n            t = 1\n    return t\n")
    out, _ = slice_to_suspect(src, "target", "10 // x")
    lines = [line.strip() for line in out.splitlines()]
    assert "for x in xs:" in lines and "if x > 0:" in lines and "t = 1" not in lines


def test_keeps_try_handlers():
    src = "def target(d: dict[str, int]) -> int:\n    try:\n        v = d['k']\n    except KeyError:\n        v = 0\n    return v\n"
    out, _ = slice_to_suspect(src, "target", "d['k']")
    assert "except KeyError:" in out


def test_keeps_early_return_that_guards_the_suspect():
    src = "def target(x: int) -> int:\n    if x == 0:\n        return 0\n    return 10 // x\n"
    out, _ = slice_to_suspect(src, "target", "10 // x")
    assert "if x == 0:" in out and "return 0" in out


def test_keeps_mutation_of_needed_name():
    src = "def target(n: int) -> int:\n    xs: list[int] = []\n    xs.append(n)\n    y = 3\n    return xs[1]\n"
    out, _ = slice_to_suspect(src, "target", "xs[1]")
    assert "xs.append(n)" in out and "y = 3" not in out


def test_suspect_not_found_returns_none():
    assert slice_to_suspect("def target() -> int:\n    return 1\n", "target", "a // b") is None


def test_target_not_found_returns_none():
    assert slice_to_suspect("def other() -> int:\n    return 1 // 0\n", "target", "1 // 0") is None


def test_other_functions_are_not_touched():
    src = "def helper(x: int) -> int:\n    return x + 1\n\ndef target(x: int) -> int:\n    y = 5\n    return 10 // x\n"
    out, _ = slice_to_suspect(src, "target", "10 // x")
    assert "return x + 1" in out and "y = 5" not in out


def test_suspect_in_else_branch_keeps_the_if_header():
    src = "def target(x: int) -> int:\n    if x > 0:\n        return 1\n    else:\n        return 10 // x\n"
    out, _ = slice_to_suspect(src, "target", "10 // x")
    lines = [line.strip() for line in out.splitlines()]
    assert "if x > 0:" in lines and "return 1" not in lines and "return 10 // x" in lines


def test_try_finally_is_kept_when_suspect_is_in_the_body():
    src = "def target(d: dict[str, int]) -> int:\n    try:\n        v = d['k']\n        w = v + 1\n    finally:\n        d.clear()\n    return 0\n"
    out, _ = slice_to_suspect(src, "target", "d['k']")
    assert "finally:" in out and "d.clear()" in out and "w = v + 1" not in out


def test_end_path_marker_is_added_only_when_the_program_defines_it():
    plain = "def target(x: int) -> int:\n    return 10 // x\n"
    marked = "def _esbmc_end_path() -> None:\n    pass\n\n" + plain
    assert "_esbmc_end_path()" not in slice_to_suspect(plain, "target", "10 // x")[0]
    assert slice_to_suspect(marked, "target", "10 // x")[0].rstrip().endswith("_esbmc_end_path()")


def test_suspect_in_a_compound_header_keeps_the_header_only():
    src = "def target(x: int) -> int:\n    if 10 // x > 1:\n        print(x)\n    return 0\n"
    out, _ = slice_to_suspect(src, "target", "10 // x")
    assert "if 10 // x > 1:" in out and "print(x)" not in out


def test_result_is_valid_python():
    src = "def target(xs: list[int]) -> int:\n    for x in xs:\n        try:\n            y = 1 // x\n        except ZeroDivisionError:\n            y = 0\n    return y\n"
    ast.parse(slice_to_suspect(src, "target", "1 // x")[0])


def test_suspect_given_as_a_whole_statement():
    src = "def target(a: int, b: int) -> int:\n    log = a + 1\n    r = a // b\n    print(r)\n    return r\n"
    out, report = slice_to_suspect(src, "target", "r = a // b")
    assert "r = a // b" in out and "log = a + 1" not in out and "print(r)" not in out
    assert report.kept == 1


def test_statement_suspect_falls_back_to_its_right_hand_side():
    src = "def target(a: int, b: int) -> int:\n    r: int = a // b\n    return r\n"
    assert slice_to_suspect(src, "target", "r = a // b") is not None


def test_indented_multiline_suspect_is_accepted():
    src = "def target(a: int, b: int) -> int:\n    r = (a //\n         b)\n    return r\n"
    assert slice_to_suspect(src, "target", "        r = (a //\n             b)") is not None


def test_unparseable_suspect_returns_none():
    assert slice_to_suspect("def target() -> int:\n    return 1\n", "target", "if (") is None
