from __future__ import annotations

from pathlib import Path

from research_pipeline.verify.rejection_origin import (
    ORIGINS,
    blank_function,
    blank_real_code,
    esbmc_converter,
    locate_origin,
)

REAL = "def helper(x: int) -> int:\n    return x.bad\n\ndef target(x: int) -> int:\n    return helper(x)\n"
STUB = "class logging:\n    @staticmethod\n    def getLogger(a0=None) -> int:\n        _stub_value: int = nondet_int()\n        return _stub_value\n"
DRIVER = "def _esbmc_main() -> None:\n    target(nondet_int())\n\n_esbmc_main()\n"


def fails_when(text):
    return lambda source: "ERR" if text in source else None


def test_blank_function_finds_method_of_nested_class():
    src = "class Outer:\n    class Inner:\n        def m(self) -> int:\n            return 1\n"
    assert "return 1" not in blank_function(src, "Outer.Inner.m")


def test_blank_function_returns_none_when_missing():
    assert blank_function(REAL, "nope") is None


def test_generated_stub_is_not_blanked_even_with_a_real_name():
    out = blank_real_code(STUB + REAL + DRIVER, also_driver=False)
    assert "_stub_value: int = nondet_int()" in out and "x.bad" not in out and "target(nondet_int())" in out


def test_blank_real_code_blanks_the_driver_only_when_asked():
    assert "target(nondet_int())" in blank_real_code(REAL + DRIVER, also_driver=False)
    assert "target(nondet_int())" not in blank_real_code(REAL + DRIVER, also_driver=True)


def test_origin_target_body():
    assert locate_origin(STUB + REAL + DRIVER, "target", fails_when("helper(x)")) == "target_body"


def test_origin_real_dependency():
    assert locate_origin(STUB + REAL + DRIVER, "target", fails_when("x.bad")) == "real_dependency"


def test_origin_driver():
    assert locate_origin(STUB + REAL + DRIVER, "target", fails_when("target(nondet_int())")) == "driver"


def test_origin_generated():
    assert locate_origin(STUB + REAL + DRIVER, "target", fails_when("_stub_value")) == "generated_or_declarations"


def test_origin_converts_and_missing_target():
    assert locate_origin(REAL, "target", lambda s: None) == "converts"
    assert locate_origin(REAL, "nope", lambda s: "ERR") == "target_not_found"


def test_every_origin_the_function_returns_is_listed():
    assert set(ORIGINS) == {"converts", "target_body", "real_dependency", "driver",
                            "generated_or_declarations", "target_not_found"}


def test_converter_returns_the_text_after_error(tmp_path: Path):
    convert = esbmc_converter(["sh", "-c", "echo 'ERROR: Class attribute not found'; exit 1", "_"], tmp_path)
    assert convert("x = 1\n") == "Class attribute not found"


def test_converter_returns_none_when_esbmc_accepts(tmp_path: Path):
    assert esbmc_converter(["sh", "-c", "echo ok", "_"], tmp_path)("x = 1\n") is None


def test_converter_reports_timeout_and_crash(tmp_path: Path):
    assert esbmc_converter(["sh", "-c", "sleep 5", "_"], tmp_path, timeout=1)("x = 1\n") == "TIMEOUT"
    assert esbmc_converter(["sh", "-c", "kill -9 $$", "_"], tmp_path)("x = 1\n") == "CRASH"
