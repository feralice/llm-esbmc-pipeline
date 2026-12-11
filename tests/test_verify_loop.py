import json
from dataclasses import dataclass, field
from pathlib import Path

import pytest

from research_pipeline.verify import esbmc_run
from research_pipeline.models import ESBMCDirectResult
from research_pipeline.verify import loop
from research_pipeline.verify.hypothesis import BugHypothesis
from research_pipeline.verify.llm_client import SynthResult
from research_pipeline.verify.outcome import (
    CONFIRMED,
    ESBMC_TIMEOUT,
    GROUNDING_FAILED,
    MISSING_DEPENDENCY,
    NOT_CONFIRMED,
    SPEC_FAILED,
    UNSUPPORTED,
)
from research_pipeline.verify.replay import ReplayVerdict

SOURCE = "def ratio(total, count):\n    return total // count\n"
REPRODUCED = ReplayVerdict("reproduced", "ZeroDivisionError", 2)
GOOD = json.dumps({"params": {"total": "int", "count": "int"}, "attributes": {}, "assumptions": []})


@dataclass
class FakeLLM:
    replies: list[str]
    model: str = "fake"
    prompts: list[str] = field(default_factory=list)

    def complete(self, system_prompt, user_prompt, *, json_mode=False):
        self.prompts.append(user_prompt)
        return SynthResult(harness=self.replies.pop(0), raw_response="", model=self.model,
                           telemetry={"total_tokens": 10})


def _esbmc(*statuses, stdout=""):
    calls = []

    def run(path, esbmc_command=None, bound=5, timeout_seconds=30, output_dir=None, bound_flags=None, **_):
        assert bound_flags == ["--unwind", str(bound)]
        calls.append(Path(path).read_text())
        status = statuses[len(calls) - 1]
        kinds = ["uncaught exception: ZeroDivisionError"] if status == "violation_found" else []
        return ESBMCDirectResult(source_file=str(path), status=status, command=["esbmc"], returncode=1,
                                 summary=status, stdout=stdout,
                                 details={"violated_properties": kinds, "violated_files": [""] * len(kinds)})
    run.calls = calls
    return run


def _run(tmp_path, monkeypatch, llm, esbmc, replay=REPRODUCED, source=SOURCE,
         expression="total // count"):
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", esbmc)
    monkeypatch.setattr(loop, "concrete_replay", lambda program, function, **_: replay)
    hypothesis = BugHypothesis("r.py", "ratio", expression, category="division_by_zero")
    return loop.verify_hypothesis(hypothesis, llm=llm, source=source, esbmc_command=["esbmc"], bound=5,
                                  timeout_seconds=30, work_dir=tmp_path)


def test_first_attempt_confirmed(tmp_path, monkeypatch):
    esbmc = _esbmc("violation_found")
    result = _run(tmp_path, monkeypatch, FakeLLM([GOOD]), esbmc)
    assert result.verdict == CONFIRMED
    assert len(result.attempts) == 1
    assert "ratio(total, count)" in esbmc.calls[0]


def test_result_records_receiver_fields_constructed_by_harness(tmp_path, monkeypatch):
    source = "class A:\n    def read(self):\n        return self.options['control']\n"
    spec = json.dumps({"params": {}, "attributes": {"options": "dict[str, int]"}, "assumptions": []})
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", _esbmc("violation_found"))
    monkeypatch.setattr(loop, "concrete_replay", lambda *args, **kwargs: REPRODUCED)
    result = loop.verify_hypothesis(BugHypothesis("r.py", "A.read", "self.options['control']"),
        llm=FakeLLM([spec]), source=source, esbmc_command=["esbmc"], bound=5,
        timeout_seconds=30, work_dir=tmp_path)
    assert result.to_dict()["harness_state"]["generated_attributes"] == {"options": "dict[str, int]"}


def test_result_records_literal_dict_assignment_as_evidence_not_a_precondition(tmp_path, monkeypatch):
    source = ("class A:\n    def open(self):\n        self.options = {'control': 1, 'purge': 2}\n"
              "    def read(self):\n        return self.options['control']\n")
    spec = json.dumps({"params": {}, "attributes": {"options": "dict[str, int]"}, "assumptions": []})
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", _esbmc("violation_found"))
    monkeypatch.setattr(loop, "concrete_replay", lambda *args, **kwargs: REPRODUCED)
    result = loop.verify_hypothesis(BugHypothesis("r.py", "A.read", "self.options['control']"),
        llm=FakeLLM([spec]), source=source, esbmc_command=["esbmc"], bound=5,
        timeout_seconds=30, work_dir=tmp_path)
    evidence = result.to_dict()["harness_state"]["dict_assignments"]
    assert evidence == [{"attribute": "options", "method": "open", "line": 3, "keys": ["control", "purge"]}]
    assert "self.options['control'] =" not in Path(result.program_path).read_text()


def test_evidence_skips_other_attributes_and_nested_functions():
    source = ("class A:\n    def open(self):\n        self.other = {'x': 1}\n"
              "        def later():\n            self.options = {'wrong': 2}\n"
              "        if True:\n            self.options: dict = {'right': 1}\n"
              "    def read(self):\n        return self.options['right']\n")
    grounded = loop.ground(BugHypothesis("r.py", "A.read", "self.options['right']"), source)
    assert grounded.dict_assignments == ({"attribute": "options", "method": "open", "line": 7,
                                          "keys": ["right"]},)


def test_invalid_spec_is_repaired_with_the_problem_list(tmp_path, monkeypatch):
    llm = FakeLLM([json.dumps({"params": {"total": "dict"}}), GOOD])
    result = _run(tmp_path, monkeypatch, llm, _esbmc("violation_found"))
    assert result.verdict == CONFIRMED
    assert len(result.attempts) == 2
    assert "unsupported type 'dict'" in llm.prompts[1]
    assert "parameter 'count': missing type" in llm.prompts[1]


def test_conversion_error_is_repaired_with_esbmc_message(tmp_path, monkeypatch):
    llm = FakeLLM([GOOD, GOOD])
    esbmc = _esbmc("tool_error", "no_violation_found", stdout="ERROR: Type inference failed for total")
    result = _run(tmp_path, monkeypatch, llm, esbmc, replay=ReplayVerdict("not_reproduced"))
    assert result.verdict == NOT_CONFIRMED
    assert "Type inference failed" in llm.prompts[1]


def test_safe_result_is_never_retried(tmp_path, monkeypatch):
    llm = FakeLLM([GOOD, GOOD, GOOD])
    esbmc = _esbmc("no_violation_found")
    result = _run(tmp_path, monkeypatch, llm, esbmc, replay=ReplayVerdict("not_reproduced"))
    assert result.verdict == NOT_CONFIRMED
    assert len(esbmc.calls) == 1 and len(llm.prompts) == 1


def test_three_invalid_specs_give_spec_failed(tmp_path, monkeypatch):
    llm = FakeLLM(["nope", "nope", "nope"])
    result = _run(tmp_path, monkeypatch, llm, _esbmc())
    assert result.verdict == SPEC_FAILED
    assert len(result.attempts) == 3


def test_repairs_exhausted_on_conversion_error_give_unsupported(tmp_path, monkeypatch):
    llm = FakeLLM([GOOD, GOOD, GOOD])
    esbmc = _esbmc("tool_error", "tool_error", "tool_error", stdout="ERROR: unsupported: GeneratorExp")
    assert _run(tmp_path, monkeypatch, llm, esbmc).verdict == UNSUPPORTED


def test_missing_expression_costs_no_llm_call(tmp_path, monkeypatch):
    llm = FakeLLM([])
    result = _run(tmp_path, monkeypatch, llm, _esbmc(), expression="total / count")
    assert result.verdict == GROUNDING_FAILED
    assert llm.prompts == []


def test_undefined_helper_is_missing_dependency_before_llm(tmp_path, monkeypatch):
    llm = FakeLLM([])
    source = "def ratio(total, count):\n    return helper(total) // count\n"
    result = _run(tmp_path, monkeypatch, llm, _esbmc(), source=source, expression="helper(total) // count")
    assert result.verdict == MISSING_DEPENDENCY
    assert "helper" in result.reason
    assert llm.prompts == []


def test_hypothesis_is_identical_in_every_attempt(tmp_path, monkeypatch):
    llm = FakeLLM(["nope", GOOD])
    result = _run(tmp_path, monkeypatch, llm, _esbmc("violation_found"))
    assert result.to_dict()["hypothesis"]["hypothesis_id"] == BugHypothesis(
        "r.py", "ratio", "total // count", category="division_by_zero").hypothesis_id
    assert all("total // count" in prompt for prompt in llm.prompts)


def test_resample_strategy_never_shows_the_previous_error(tmp_path, monkeypatch):
    llm = FakeLLM([json.dumps({"params": {"total": "dict"}}), GOOD])
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", _esbmc("violation_found"))
    monkeypatch.setattr(loop, "concrete_replay", lambda program, function, **_: REPRODUCED)
    hypothesis = BugHypothesis("r.py", "ratio", "total // count", category="division_by_zero")
    result = loop.verify_hypothesis(hypothesis, llm=llm, source=SOURCE, esbmc_command=["esbmc"], bound=5,
                                    timeout_seconds=30, work_dir=tmp_path, strategy="resample")
    assert result.verdict == CONFIRMED
    assert len(llm.prompts) == 2
    assert llm.prompts[0] == llm.prompts[1]
    assert "rejected" not in llm.prompts[1]


def test_extra_spec_keys_are_recorded_and_cost_no_repair(tmp_path, monkeypatch):
    extra = json.dumps({"params": {"total": "int", "count": "int", "ghost": "int"},
                        "stubs": {"lib.nope": "int"}, "attributes": {}, "assumptions": []})
    result = _run(tmp_path, monkeypatch, FakeLLM([extra]), _esbmc("violation_found"))
    assert result.verdict == CONFIRMED and len(result.attempts) == 1
    assert result.attempts[0]["ignored"] == ["param ghost", "stub lib.nope"]


def test_rules_reach_grounding_and_both_renders(tmp_path, monkeypatch):
    rules = frozenset({"compat_percent_format"})
    seen = []
    real_ground, real_render = loop.ground, loop.render_program

    class Stop(Exception):
        pass

    def spy_ground(h, source, refused=frozenset(), rules=None):
        seen.append(("ground", rules))
        return real_ground(h, source, refused, rules)

    def spy_render(grounded, spec, rules=None):
        seen.append(("render", rules))
        if sum(1 for step, _ in seen if step == "render") == 2:
            raise Stop
        return real_render(grounded, spec, rules)

    monkeypatch.setattr(loop, "ground", spy_ground)
    monkeypatch.setattr(loop, "render_program", spy_render)
    hypothesis = BugHypothesis("r.py", "ratio", "total // count")
    with pytest.raises(Stop):
        loop.verify_hypothesis(hypothesis, llm=FakeLLM([GOOD]), source=SOURCE, esbmc_command=None, bound=5,
                               timeout_seconds=30, work_dir=tmp_path, rules=rules)
    assert seen == [("ground", rules), ("render", rules), ("render", rules)]


CALLED = SOURCE + "\n\ndef mean(xs):\n    return ratio(sum(xs), len(xs))\n"
FIRST = "def first(rows, k):\n    return rows[k] // 1\n\n\ndef top(rows):\n    return first(rows, 0)\n"
FIRST_GOOD = json.dumps({"params": {"rows": "list[int]", "k": "int"}, "attributes": {}, "assumptions": []})


def _run_context(tmp_path, monkeypatch, llm, source, function, expression, **kwargs):
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", _esbmc("violation_found"))
    monkeypatch.setattr(loop, "concrete_replay", lambda program, function, **_: REPRODUCED)
    hypothesis = BugHypothesis("r.py", function, expression)
    return loop.verify_hypothesis(hypothesis, llm=llm, source=source, esbmc_command=["esbmc"], bound=5,
                                  timeout_seconds=30, work_dir=tmp_path, **kwargs)


def test_callers_context_reaches_every_prompt_and_is_recorded(tmp_path, monkeypatch):
    llm = FakeLLM([json.dumps({"params": {"total": "dict"}}), GOOD])
    result = _run_context(tmp_path, monkeypatch, llm, CALLED, "ratio", "total // count", spec_context="callers")
    assert result.verdict == CONFIRMED
    assert all("return ratio(sum(xs), len(xs))" in prompt for prompt in llm.prompts)
    assert result.to_dict()["spec_context"]["call_sites"] == 1


def test_without_context_the_prompt_is_unchanged(tmp_path, monkeypatch):
    llm = FakeLLM([GOOD])
    result = _run_context(tmp_path, monkeypatch, llm, CALLED, "ratio", "total // count")
    grounded, _, _ = loop.precheck(result.hypothesis, CALLED)
    assert llm.prompts == [loop._user_prompt(grounded, "", "")]
    assert "Call sites" not in llm.prompts[0] and "spec_context" not in result.to_dict()


def test_spec_contradicted_by_usage_is_sent_back_with_the_reason(tmp_path, monkeypatch):
    llm = FakeLLM([json.dumps({"params": {"rows": "int", "k": "int"}}), FIRST_GOOD])
    result = _run_context(tmp_path, monkeypatch, llm, FIRST, "first", "rows[k] // 1", spec_context="callers")
    assert result.verdict == CONFIRMED and len(result.attempts) == 2
    assert result.attempts[0]["problems"] == ["input 'rows': typed 'int', but the code subscripts it (rows[...])"]
    assert "but the code subscripts it" in llm.prompts[1]


def test_usage_rejections_until_the_budget_ends_give_spec_failed(tmp_path, monkeypatch):
    bad = json.dumps({"params": {"rows": "int", "k": "int"}})
    result = _run_context(tmp_path, monkeypatch, FakeLLM([bad, bad, bad]), FIRST, "first", "rows[k] // 1",
                          spec_context="callers")
    assert result.verdict == SPEC_FAILED and len(result.attempts) == 3


def test_unknown_spec_context_is_refused(tmp_path, monkeypatch):
    import pytest

    with pytest.raises(ValueError, match="spec_context"):
        _run_context(tmp_path, monkeypatch, FakeLLM([GOOD]), SOURCE, "ratio", "total // count", spec_context="all")


# sha256 of input_spec_prompt.txt at ffc40ef, before item 3: the "none" arm must send exactly that.
PRE_ITEM_3_SYSTEM_PROMPT = "89d7838d5cbedada6d55ebd6783667f0b3d2cc21c4dc8d2eb0bcca060fdb4990"


@dataclass
class SystemRecordingLLM(FakeLLM):
    systems: list[str] = field(default_factory=list)

    def complete(self, system_prompt, user_prompt, *, json_mode=False):
        self.systems.append(system_prompt)
        return super().complete(system_prompt, user_prompt, json_mode=json_mode)


def test_without_context_the_system_prompt_is_the_pre_item_3_one(tmp_path, monkeypatch):
    import hashlib

    llm = SystemRecordingLLM([GOOD])
    _run_context(tmp_path, monkeypatch, llm, CALLED, "ratio", "total // count")
    assert hashlib.sha256(llm.systems[0].encode("utf-8")).hexdigest() == PRE_ITEM_3_SYSTEM_PROMPT


def test_the_caller_context_rule_reaches_only_the_callers_arm(tmp_path, monkeypatch):
    rule = "a spec that contradicts that use is rejected"
    callers = SystemRecordingLLM([GOOD])
    _run_context(tmp_path, monkeypatch, callers, CALLED, "ratio", "total // count", spec_context="callers")
    assert rule in callers.prompts[0] and rule not in callers.systems[0]
    none = SystemRecordingLLM([GOOD])
    _run_context(tmp_path / "none", monkeypatch, none, CALLED, "ratio", "total // count")
    assert rule not in none.prompts[0] and rule not in none.systems[0]


def _partial_timeout_esbmc():
    def run(path, esbmc_command=None, bound=5, timeout_seconds=30, output_dir=None, bound_flags=None, **_):
        record = {"kind": "uncaught exception: ZeroDivisionError", "file": Path(path).name}
        return ESBMCDirectResult(source_file=str(path), status="timeout", command=["esbmc"], returncode=None,
                                 summary="timeout", stdout="[Counterexample]\n\nViolated property:\n  x\n",
                                 details={"violated_property_records": [record]})
    return run


def test_partial_timeout_counterexample_reproduced_in_cpython_is_confirmed(tmp_path, monkeypatch):
    result = _run(tmp_path, monkeypatch, FakeLLM([GOOD]), _partial_timeout_esbmc())
    assert result.verdict == CONFIRMED
    assert "contraexemplo parcial" in result.reason


@pytest.mark.parametrize("replay", [ReplayVerdict("not_reproduced"), ReplayVerdict("reproduced", "ValueError", 2)])
def test_partial_timeout_counterexample_not_reproduced_stays_a_timeout(tmp_path, monkeypatch, replay):
    result = _run(tmp_path, monkeypatch, FakeLLM([GOOD]), _partial_timeout_esbmc(), replay=replay)
    assert result.verdict == ESBMC_TIMEOUT


EARLIER_LINE = ReplayVerdict("other_failure", "IndexError", 2, message="index out of range", target_range=(1, 3))


def _replays(*verdicts):
    queue = list(verdicts)
    return lambda program, function, **_: queue.pop(0)


def test_a_failure_before_the_target_is_refined_with_an_assumption(tmp_path, monkeypatch):
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", _esbmc("violation_found", "violation_found"))
    monkeypatch.setattr(loop, "concrete_replay", _replays(EARLIER_LINE, REPRODUCED))
    llm = FakeLLM([GOOD, GOOD])
    h = BugHypothesis("r.py", "ratio", "total // count", category="division_by_zero")
    result = loop.verify_hypothesis(h, llm=llm, source=SOURCE, esbmc_command=["esbmc"], bound=5,
                                    timeout_seconds=30, work_dir=tmp_path, max_repairs=0)
    assert result.verdict == CONFIRMED and len(result.attempts) == 2
    assert "IndexError" in llm.prompts[1] and "add an assumption" in llm.prompts[1]
    assert "refinement" in result.attempts[0]


def test_a_refinement_that_gets_worse_keeps_the_other_failure(tmp_path, monkeypatch):
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", _esbmc("violation_found"))
    monkeypatch.setattr(loop, "concrete_replay", _replays(EARLIER_LINE))
    llm = FakeLLM([GOOD, json.dumps({"params": {"total": "dict"}})])
    h = BugHypothesis("r.py", "ratio", "total // count", category="division_by_zero")
    result = loop.verify_hypothesis(h, llm=llm, source=SOURCE, esbmc_command=["esbmc"], bound=5,
                                    timeout_seconds=30, work_dir=tmp_path, max_repairs=0)
    assert result.verdict == "OTHER_FAILURE" and result.replay["exception_type"] == "IndexError"


def test_refinement_stops_after_two_rounds(tmp_path, monkeypatch):
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", _esbmc(*["violation_found"] * 3))
    monkeypatch.setattr(loop, "concrete_replay", _replays(EARLIER_LINE, EARLIER_LINE, EARLIER_LINE))
    llm = FakeLLM([GOOD, GOOD, GOOD])
    h = BugHypothesis("r.py", "ratio", "total // count", category="division_by_zero")
    result = loop.verify_hypothesis(h, llm=llm, source=SOURCE, esbmc_command=["esbmc"], bound=5,
                                    timeout_seconds=30, work_dir=tmp_path, max_repairs=0)
    assert result.verdict == "OTHER_FAILURE" and len(result.attempts) == 3
    assert result.program_path == str(tmp_path / f"{h.hypothesis_id}_a0.py")


def test_a_rejected_last_spec_does_not_hide_that_an_earlier_attempt_reached_esbmc(tmp_path, monkeypatch):
    refused = ESBMCDirectResult(source_file="p.py", status="tool_error", command=["esbmc"], returncode=1,
                                summary="ERROR: bytearray is not supported", stdout="ERROR: bytearray is not supported")
    monkeypatch.setattr(esbmc_run, "run_esbmc_direct", lambda *a, **k: refused)
    monkeypatch.setattr(loop, "concrete_replay", lambda program, function, **_: REPRODUCED)
    llm = FakeLLM([GOOD, json.dumps({"params": {"total": "dict"}}), json.dumps({"params": {"total": "dict"}})])
    h = BugHypothesis("r.py", "ratio", "total // count", category="division_by_zero")
    result = loop.verify_hypothesis(h, llm=llm, source=SOURCE, esbmc_command=["esbmc"], bound=5,
                                    timeout_seconds=30, work_dir=tmp_path)
    assert result.verdict == UNSUPPORTED and "bytearray" in result.reason


def test_a_missing_inherited_member_gives_no_replay():
    from research_pipeline.verify.grounding import ground
    source = "class C(Base):\n    def f(self, x):\n        self._fire_events()\n        return 1 // x\n"
    grounded = ground(BugHypothesis("m.py", "C.f", "self._fire_events()"), source)
    missing = ReplayVerdict("reproduced", "AttributeError", 3,
                            message="'C' object has no attribute '_fire_events'", target_range=(2, 4))
    assert loop._without_missing_member(missing, grounded).status == "unavailable"
    other = ReplayVerdict("reproduced", "AttributeError", 3, message="'C' object has no attribute 'zzz'")
    assert loop._without_missing_member(other, grounded).status == "reproduced"


GUARDED = SOURCE + "\n\ndef mean(total, count):\n    if count > 0:\n        return ratio(total, count)\n    return 0\n"


def test_public_function_gets_no_caller_assumption_only_when_asked(tmp_path, monkeypatch):
    kept = _run_context(tmp_path / "a", monkeypatch, FakeLLM([GOOD]), GUARDED, "ratio", "total // count",
                        spec_context="callers")
    assert kept.attempts[-1].get("caller_assumptions") == ["count > 0"]
    dropped = _run_context(tmp_path / "b", monkeypatch, FakeLLM([GOOD]), GUARDED, "ratio", "total // count",
                           spec_context="callers", guards_for_public=False)
    assert "caller_assumptions" not in dropped.attempts[-1]
