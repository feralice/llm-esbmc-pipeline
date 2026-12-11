from research_pipeline.verify.input_range import NARROWING_KINDS, narrowings


def driver(body: str) -> str:
    lines = "\n".join("    " + line for line in body.strip().splitlines())
    return f"def f(x, y):\n    pass\n\n\ndef _esbmc_main() -> None:\n{lines}\n\n\n_esbmc_main()\n"


def kinds(source: str) -> list[str]:
    return [n.kind for n in narrowings(source)]


def test_free_inputs_are_not_narrowed():
    assert narrowings(driver("x: int = nondet_int()\ny: str = nondet_str()\nf(x, y)")) == []


def test_constant_for_a_numeric_input_is_narrowing():
    found = narrowings(driver("x: int = 5\ny: int = nondet_int()\nf(x, y)"))
    assert [(n.kind, n.name) for n in found] == [("constante", "x")]


def test_constant_for_a_string_or_bool_input_is_narrowing():
    assert kinds(driver('x: str = "abc"\ny: bool = True\nf(x, y)')) == ["constante", "constante"]


def test_none_and_optional_are_structure_not_narrowing():
    src = driver("x: Optional[int] = None\nif nondet_bool():\n    x = nondet_int()\ny: int = nondet_int()\nf(x, y)")
    assert narrowings(src) == []


def test_assume_on_an_input_is_narrowing_and_keeps_its_text():
    found = narrowings(driver("x: int = nondet_int()\n__ESBMC_assume(x > 0)\nf(x, 1)"))
    assert [(n.kind, n.name, n.text) for n in found] == [("assume", "x", "x > 0")]


def test_assume_on_an_object_attribute_counts_for_the_object():
    found = narrowings(driver("arr = Obj()\n__ESBMC_assume(arr.ndim in (1, 2))\nf(arr, 1)"))
    assert [(n.kind, n.name) for n in found] == [("assume", "arr")]


def test_early_exit_before_the_call_is_narrowing():
    found = narrowings(driver("x: int = nondet_int()\nif x >= 16:\n    return\nf(x, 1)"))
    assert [(n.kind, n.name) for n in found] == [("saida_antecipada", "x")]


def test_assume_after_the_target_call_is_ignored():
    assert narrowings(driver("x: int = nondet_int()\nf(x, 1)\n__ESBMC_assume(x > 0)")) == []


def test_loop_counters_and_wiring_are_exempt():
    src = driver("n: int = 0\nfor i in range(3):\n    n += i\nx: int = nondet_int()\nf(x, 1)")
    assert narrowings(src) == []


def test_target_name_picks_the_call_when_the_result_is_assigned():
    src = driver("x: int = 5\nresult = f(x, 1)\n__ESBMC_assume(result > 0)")
    assert [(n.kind, n.name) for n in narrowings(src, target="f")] == [("constante", "x")]


def test_program_without_driver_has_nothing_to_check():
    assert narrowings("def f(x):\n    return x\n") == []


def test_kinds_are_the_documented_ones():
    assert set(NARROWING_KINDS) == {"constante", "assume", "saida_antecipada"}
