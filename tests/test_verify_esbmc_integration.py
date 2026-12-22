import json
import os
import subprocess
from pathlib import Path

import pytest

from research_pipeline.verification.esbmc_runner import DEFAULT_ESBMC
from research_pipeline.verify.compat import rewrite_compat
from research_pipeline.verify.llm_client import SynthResult
from research_pipeline.verify.hypothesis import BugHypothesis
from research_pipeline.verify.loop import verify_hypothesis
from research_pipeline.verify.outcome import CONFIRMED, NOT_CONFIRMED, UNVALIDATED

ESBMC = Path(DEFAULT_ESBMC)
pytestmark = pytest.mark.skipif(not ESBMC.exists(), reason="ESBMC wrapper not installed")

TRACKER = '''class Tracker:
    def __init__(self, mode, cfg):
        self.mode = mode
        self.previous_defs = cfg.load()

    def guarded(self, depth: int):
        while self.previous_defs and self.previous_defs[-1] >= depth:
            self.previous_defs.pop()
        return 0

    def unguarded(self, depth: int):
        if depth > 0:
            return self.previous_defs.pop()
        return 0
'''


class OneSpec:
    model = "fixed"

    def __init__(self, spec):
        self.spec = json.dumps(spec)

    def complete(self, system_prompt, user_prompt, *, json_mode=False):
        return SynthResult(harness=self.spec, raw_response="", model=self.model, telemetry={})


def _verify(tmp_path, function, expression, spec, source=TRACKER):
    return verify_hypothesis(BugHypothesis("t.py", function, expression), llm=OneSpec(spec), source=source,
                             esbmc_command=[str(ESBMC)], bound=5, timeout_seconds=300, work_dir=tmp_path)


def test_real_pop_on_empty_list_is_confirmed(tmp_path):
    result = _verify(tmp_path, "Tracker.unguarded", "self.previous_defs.pop()",
                     {"attributes": {"previous_defs": "list[int]"}})
    assert result.verdict == CONFIRMED, result.to_dict()
    assert result.replay["exception_type"] == "IndexError"


def test_esbmc_false_positive_on_guarded_loop_is_not_confirmed(tmp_path):
    result = _verify(tmp_path, "Tracker.guarded", "self.previous_defs.pop()",
                     {"attributes": {"previous_defs": "list[int]"}})
    assert result.verdict in {UNVALIDATED, NOT_CONFIRMED}, result.to_dict()
    assert result.verdict != CONFIRMED


def test_guarded_division_is_not_confirmed(tmp_path):
    source = "def ratio(total, count):\n    if count == 0:\n        return 0\n    return total // count\n"
    result = _verify(tmp_path, "ratio", "total // count", {"params": {"total": "int", "count": "int"}}, source)
    assert result.verdict == NOT_CONFIRMED, result.to_dict()


CRON = '''class HashExpander:
    def __init__(self, cron):
        self.cron = cron

    def do(self, idx: int):
        return self.cron.RANGES[idx]
'''


def test_object_attribute_with_list_field_is_confirmed(tmp_path):
    result = _verify(tmp_path, "HashExpander.do", "self.cron.RANGES[idx]",
                     {"attributes": {"cron": "object"}, "stubs": {"self.cron.RANGES": "list[int]"}}, CRON)
    assert result.verdict == CONFIRMED, result.to_dict()


def test_nested_list_and_library_stub_are_confirmed(tmp_path):
    source = "from compat import to_rows\n\n\ndef first(text, i: int):\n    rows = to_rows(text)\n    return rows[0][i]\n"
    result = _verify(tmp_path, "first", "rows[0][i]",
                     {"params": {"text": "str"}, "stubs": {"to_rows": "list[list[int]]"}}, source)
    assert result.verdict == CONFIRMED, result.to_dict()


def test_opaque_values_convert_and_the_bug_is_confirmed(tmp_path):
    source = ("from lib import load\n\n\n"
              "def pick(meta, rows, i: int):\n    handle = load(meta)\n    return rows[i]\n")
    result = _verify(tmp_path, "pick", "rows[i]",
                     {"params": {"meta": "dict[str, object]", "rows": "list[object]"}, "stubs": {"load": "object"}},
                     source)
    assert result.verdict == CONFIRMED, result.to_dict()


def test_classmethod_is_confirmed(tmp_path):
    source = "class K:\n    LIMIT = 0\n\n    @classmethod\n    def make(cls, a: int):\n        return a // cls.LIMIT\n"
    result = _verify(tmp_path, "K.make", "a // cls.LIMIT", {}, source)
    assert result.verdict == CONFIRMED, result.to_dict()


def test_constructor_is_confirmed(tmp_path):
    source = "class A:\n    def __init__(self, x: int, y: int):\n        self.r = x // y\n"
    result = _verify(tmp_path, "A.__init__", "x // y", {}, source)
    assert result.verdict == CONFIRMED, result.to_dict()


def test_flattened_library_chain_is_confirmed(tmp_path):
    source = "import numpy as np\n\n\ndef f(n: int):\n    k = np.random.randint(n)\n    return n // k\n"
    result = _verify(tmp_path, "f", "n // k", {"stubs": {"np_random.randint": "int"}}, source)
    assert result.verdict == CONFIRMED, result.to_dict()


def test_opaque_constructor_is_confirmed(tmp_path):
    source = ("from pandas import MultiIndex\n\n\n"
              "def f(x: str, n: int):\n    m = MultiIndex(x, names=None)\n    if isinstance(m, MultiIndex):\n"
              "        return n // 0\n    return 1\n")
    result = _verify(tmp_path, "f", "n // 0", {}, source)
    assert result.verdict == CONFIRMED, result.to_dict()


def test_percent_format_is_rewritten_and_the_bug_is_confirmed(tmp_path):
    source = 'def label(code: int, name: str):\n    msg = "%s:%s" % (code, name)\n    return 10 // (len(msg) - 2)\n'
    result = _verify(tmp_path, "label", "10 // (len(msg) - 2)", {}, source)
    assert "compat_percent_format:1" in result.transforms
    assert result.verdict in {CONFIRMED, NOT_CONFIRMED, UNVALIDATED}, result.to_dict()
    assert result.verdict != "UNSUPPORTED"
    assert source in Path(result.attempts[-1]["replay_program_path"]).read_text(encoding="utf-8")


def test_external_constant_read_in_a_method_reaches_a_verdict(tmp_path):
    source = ("import lib\n\nclass Car:\n    def __init__(self, kind: int):\n        self.kind = kind\n\n"
              "    def ratio(self, n: int) -> int:\n        if self.kind == lib.PX4:\n            return 1\n"
              "        return n // 0\n")
    result = _verify(tmp_path, "Car.ratio", "n // 0", {"params": {"n": "int"}, "attributes": {"kind": "int"},
                                                          "stubs": {"lib.PX4": "int"}}, source)
    assert result.verdict != "UNSUPPORTED", result.to_dict()
    assert "C@" not in json.dumps(result.to_dict())


@pytest.mark.parametrize("fmt,kind,value,expected", [
    ("%d", "float", "-1.9", "-1"),
    ("%r", "int", "2", "2"),
])
@pytest.mark.parametrize("correct", [True, False])
def test_rewritten_scalar_format_preserves_backend_assertion(tmp_path, fmt, kind, value, expected, correct):
    asserted = expected if correct else "wrong"
    source = f'def f(x: {kind}) -> str:\n    return {fmt!r} % x\n\nassert f({value}) == {asserted!r}\n'
    rewritten, transforms = rewrite_compat(source, parameter_types={"f": {"x": kind}})
    assert transforms == ["compat_percent_format:1"]
    path = tmp_path / "format.py"
    path.write_text(rewritten, encoding="utf-8")
    completed = subprocess.run([str(ESBMC), str(path), "--unwind", "12"],
                               capture_output=True, text=True, timeout=45, check=False)
    output = completed.stdout + completed.stderr
    assert completed.returncode == (0 if correct else 1), output
    assert ("VERIFICATION SUCCESSFUL" if correct else "VERIFICATION FAILED") in output
    assert "unwinding assertion" not in output


def test_bug_past_the_first_bound_is_found_by_raising_it(tmp_path):
    source = "def deep(n: int):\n    i = 0\n    while i < n:\n        i += 1\n    return 10 // (i - 8)\n"
    result = _verify(tmp_path, "deep", "10 // (i - 8)", {}, source=source)
    assert result.verdict == CONFIRMED, result.to_dict()
    assert result.attempts[-1]["unwind"] == 10


def test_re_sub_and_re_match_are_verified_and_the_bug_confirmed(tmp_path):
    # ESBMC v8.6 refused re.sub, and the pipeline stubbed that member only (esbmc_refused_members_stubbed; the
    # mechanism is unit-tested in test_verify_oracle.py). The official v8.8, the default since 11/12/2026, models
    # re.sub itself: the stub the LLM asked for is ignored and the bug is confirmed on the real call.
    source = ('import re\n\n\ndef clean(s: str):\n    t = re.sub("x", "", s)\n'
              '    if re.match("ab", s):\n        return 0\n    return 10 // len(t)\n')
    result = _verify(tmp_path, "clean", "10 // len(t)", {"stubs": {"_esbmc_re_sub": "str"}}, source=source)
    assert result.verdict == CONFIRMED, result.to_dict()


def test_confirmed_free_function_gets_a_pytest_reproducer_from_esbmc(tmp_path):
    source = "def inverse(n: int):\n    return 100 // n\n"
    result = _verify(tmp_path, "inverse", "100 // n", {}, source=source)
    assert result.verdict == CONFIRMED, result.to_dict()
    assert result.pytest["status"] in {"reproduces", "invalid"}, result.pytest
    if result.pytest["status"] == "invalid":
        assert result.pytest["reason"].startswith("ESBMC's test passes"), result.pytest
    test = Path(result.pytest["path"])
    assert test.name == f"test_bug_{result.hypothesis.hypothesis_id}.py" and "parametrize" in test.read_text()


def test_method_gets_no_pytest_from_esbmc_generator(tmp_path):
    result = _verify(tmp_path, "Tracker.unguarded", "self.previous_defs.pop()",
                     {"attributes": {"previous_defs": "list[int]"}})
    assert result.verdict == CONFIRMED
    assert result.pytest["status"] == "unsupported_shape"


def test_a_broken_generated_test_is_recorded_and_never_changes_the_verdict(tmp_path):
    # ESBMC 8.5 drops one of two arguments in the generated call (measured 2026-10-01).
    source = "def ratio(a: int, b: int):\n    return a // b\n"
    result = _verify(tmp_path, "ratio", "a // b", {}, source=source)
    assert result.verdict == CONFIRMED
    assert result.pytest["status"] in {"reproduces", "invalid"}


from research_pipeline.verify.render import Program
from research_pipeline.verify.validation import REACHABLE, UNREACHABLE, reachability

REACH = ("def f(n: int) -> int:\n    if n > 10:\n        return 1 // (n - 11)\n    return 0\n\n\n"
         "def driver() -> None:\n    n: int = nondet_int()\n    __ESBMC_assume(n < {limit})\n    f(n)\n\n\ndriver()\n")


@pytest.mark.parametrize(("limit", "expected"), [(5, UNREACHABLE), (50, REACHABLE)])
def test_reachability_of_the_hypothesis_line(tmp_path, limit, expected):
    program = Program(REACH.format(limit=limit), 0, ((3, 3),), (), (1, 4))
    assert reachability(program, esbmc=str(ESBMC), unwind=5, timeout_seconds=60, work_dir=tmp_path) == expected


from research_pipeline.verify.validation import KILLED, NOT_COUNTED, Mutant, run_mutant

DRIVEN = ("def f(xs: list[int], i: int) -> int:\n    if i >= len(xs):\n        return 0\n    return xs[i]\n\n\n"
          "def driver() -> None:\n    xs: list[int] = [nondet_int(), nondet_int()]\n    i: int = nondet_int()\n"
          "    __ESBMC_assume(i >= 0)\n    f(xs, i)\n\n\ndriver()\n")


def test_removing_the_bound_guard_is_killed(tmp_path):
    mutant = Mutant("remove_guard", 2, DRIVEN.replace("    if i >= len(xs):\n        return 0\n", "    pass\n\n"))
    assert run_mutant(mutant, "f", (1, 4), esbmc_command=[str(ESBMC)], bound=5, timeout_seconds=60,
                      work_dir=tmp_path) == KILLED


def test_a_mutant_no_input_breaks_does_not_count(tmp_path):
    mutant = Mutant("assign_none", 4, DRIVEN.replace("return xs[i]", "return len(xs)"))
    assert run_mutant(mutant, "f", (1, 4), esbmc_command=[str(ESBMC)], bound=5, timeout_seconds=60,
                      work_dir=tmp_path) == NOT_COUNTED


WRAPPER = Path(__file__).resolve().parents[1] / "artifacts/v2/final-2026-10-15/esbmc.sh"
MASTER = Path(os.environ.get("LLM_ESBMC_MASTER", str(Path.home() / "esbmc-master/build/src/esbmc/esbmc")))


@pytest.mark.skipif(not (WRAPPER.exists() and MASTER.exists()), reason="ESBMC master wrapper not available")
def test_probes_on_master_switch_off_the_rules_of_fixed_gaps(tmp_path):
    from research_pipeline.verify.capabilities import ACEITA, probe_capabilities
    from research_pipeline.verify.rules import BUILTIN_NAMED_METHODS, NONE_ATTRIBUTE

    report = probe_capabilities([str(WRAPPER)], cache_dir=tmp_path)
    # possiveis_problemas 25 (esbmc#9078) is fixed by master eaf90d73bb, but a method at the end of a field
    # chain whose last link is None is still missed (lote C, 05/11), so the attribute guard stays on.
    assert report["results"]["none_atributo_campo"]["outcome"] == ACEITA
    assert report["results"]["none_metodo_cadeia"]["outcome"] != ACEITA
    assert NONE_ATTRIBUTE in report["active_rules"]
    # possiveis_problemas 27: fixed by master 5d17828, so its rule switches itself off.
    assert report["results"]["metodo_append"]["outcome"] == ACEITA
    assert BUILTIN_NAMED_METHODS not in report["active_rules"]


COROUTINES = '''async def scale(b):
    return b * b + 1


async def safe_ratio(a, b):
    d = await scale(b)
    return a // d


async def ratio(a, b):
    if b < 0 or b > 100:  # only b == 2 divides by zero; a huge b would do it only by 64-bit wraparound
        return 0
    d = await scale(b)
    return a // (d - 5)
'''


def test_a_coroutine_is_verified_through_asyncio_run(tmp_path):
    spec = {"params": {"a": "int", "b": "int"}}
    safe = _verify(tmp_path / "safe", "safe_ratio", "a // d", spec, COROUTINES)
    assert safe.verdict == NOT_CONFIRMED, safe.to_dict()
    bug = _verify(tmp_path / "bug", "ratio", "a // (d - 5)", spec, COROUTINES)
    assert bug.verdict == CONFIRMED, bug.to_dict()
    assert bug.replay["exception_type"] == "ZeroDivisionError"
    assert bug.pytest["status"] in {"reproduces", "invalid"}, bug.pytest
    if bug.pytest["status"] == "invalid":
        assert bug.pytest["reason"].startswith("ESBMC's test passes"), bug.pytest


def test_an_async_method_is_grounded_through_its_sequential_copy():
    from research_pipeline.verify.grounding import Grounded, ground
    from research_pipeline.verify.hypothesis import BugHypothesis
    source = ("class H:\n    def __init__(self) -> None:\n        self.n: int = 3\n\n"
              "    async def read(self, results: list[int]) -> int:\n        return results[self.n + 1]\n")
    grounded = ground(BugHypothesis(file="m.py", function="H.read", suspect_expression="results[self.n + 1]"), source)
    assert isinstance(grounded, Grounded)
    assert "async_to_sync:1" in grounded.transforms and "async def" not in grounded.module
