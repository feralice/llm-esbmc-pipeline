"""Read an ESBMC run and combine it with the CPython replay into the final verdict."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from research_pipeline.models import ESBMCDirectResult
from .diagnose import diagnose_esbmc
from research_pipeline.verification.esbmc_runner import only_verifier_artifacts

from .except_match import handled
from .replay import ReplayVerdict

CONFIRMED = "CONFIRMED"
ESBMC_MISSED = "ESBMC_MISSED"
UNVALIDATED = "UNVALIDATED"
OTHER_FAILURE = "OTHER_FAILURE"
NOT_CONFIRMED = "NOT_CONFIRMED"
# ESBMC found the intact target safe, but no path of the harness reaches the suspect expression
# (__ESBMC_unreachable() probe): the "safe" examined nothing.
NOT_CONFIRMED_VACUOUS = "NOT_CONFIRMED_VACUOUS"
# ESBMC reported only unwinding assertions, even after the bound was raised: it said neither safe nor
# unsafe, so a replay that reproduces the failure is not ESBMC missing it.
BOUND_INCONCLUSIVE = "BOUND_INCONCLUSIVE"
GROUNDING_FAILED = "GROUNDING_FAILED"
MISSING_DEPENDENCY = "MISSING_DEPENDENCY"
UNSUPPORTED = "UNSUPPORTED"
SPEC_FAILED = "SPEC_FAILED"
ESBMC_TIMEOUT = "ESBMC_TIMEOUT"
ESBMC_ERROR = "ESBMC_ERROR"
# ESBMC was killed by the system (SIGKILL, in practice the out-of-memory killer) before printing a verdict: a limit of
# the machine, not an internal ESBMC error (idea B29; before 18/12 it was counted as ESBMC_ERROR).
ESBMC_OUT_OF_MEMORY = "ESBMC_OUT_OF_MEMORY"
PIPELINE_ERROR = "PIPELINE_ERROR"
NO_SOURCE = "NO_SOURCE"
# Wrong-result hypotheses (verify/value_oracle.py): ESBMC and the replay agree the original breaks the
# postcondition; the fixed version then keeps it (confirmed), also breaks it (property rejected), or
# could not tell (violation only).
VALUE_VIOLATION = "VALUE_VIOLATION"
VALUE_CONFIRMED = "VALUE_CONFIRMED"
PROPERTY_REJECTED = "PROPERTY_REJECTED"
HANDLED_BY_CALLER = "HANDLED_BY_CALLER"
# Self-healing (verify/healing.py) ran out of rounds before ESBMC reached a verdict: the LLM's finding stands
# unverified, reported apart from the confirmed ones.
LLM_ONLY = "LLM_ONLY"
# ESBMC and the replay agree, but the failing subscript reads a dict that a stub of a library call returned with
# free keys: the harness invented the response, so the project is not shown to be at fault.
DEPENDS_ON_LIBRARY = "DEPENDS_ON_LIBRARY"
# ESBMC and the replay agree, but the operand that was None is an input the harness set to None with no sign in
# the code that it can be None (idea B28, marking form, verify/none_origin.py): a lead, not a bug of the project.
INVENTED_NONE = "INVENTED_NONE"
# The same for a KeyError: the dict is an input and the code never treats that key as possibly missing.
INVENTED_KEY = "INVENTED_KEY"
# The ladder (verify/ladder.py) simplified a program ESBMC refused, and ESBMC called the simplified one safe. That
# says nothing about the original: never a safety verdict, never counted as checked.
SIMPLIFIED_INCONCLUSIVE = "SIMPLIFIED_INCONCLUSIVE"
# Idea B30: ESBMC refused or failed to decide, so the harness was replayed in confined CPython and raised at the
# suspect expression. Kept strictly apart from ESBMC confirmations (never in CHECKED, always a lead).
REPRODUCED_CPYTHON = "REPRODUCED_CPYTHON"
# --verify-with cpython (no ESBMC at all): the harness ran and never raised at the suspect expression, or could not run.
# Trying inputs finds failures; it never shows the code is safe.
NOT_REPRODUCED_CPYTHON = "NOT_REPRODUCED_CPYTHON"

VERDICTS = (CONFIRMED, ESBMC_MISSED, UNVALIDATED, OTHER_FAILURE, NOT_CONFIRMED, GROUNDING_FAILED,
            MISSING_DEPENDENCY, UNSUPPORTED, SPEC_FAILED, ESBMC_TIMEOUT, ESBMC_ERROR, PIPELINE_ERROR, NO_SOURCE,
            VALUE_CONFIRMED, VALUE_VIOLATION, PROPERTY_REJECTED, LLM_ONLY, BOUND_INCONCLUSIVE, DEPENDS_ON_LIBRARY,
            HANDLED_BY_CALLER, SIMPLIFIED_INCONCLUSIVE, INVENTED_NONE, INVENTED_KEY, ESBMC_OUT_OF_MEMORY,
            REPRODUCED_CPYTHON, NOT_REPRODUCED_CPYTHON)
# Verdicts reached by a program ESBMC actually checked: the success@k numerator.
CHECKED = frozenset({CONFIRMED, ESBMC_MISSED, UNVALIDATED, OTHER_FAILURE, NOT_CONFIRMED,
                     VALUE_CONFIRMED, VALUE_VIOLATION, PROPERTY_REJECTED, DEPENDS_ON_LIBRARY, HANDLED_BY_CALLER,
                     INVENTED_NONE, INVENTED_KEY})

# "inconclusive" is VERIFICATION UNKNOWN or a crash without a verdict, never evidence of safety.
_SAFE_STATUSES = frozenset({"no_violation_found", "no_vcc_generated"})


@dataclass(frozen=True)
class EsbmcReading:
    # violation | artifact | safe | repairable | missing_dependency | timeout | error
    kind: str
    message: str
    # CPython exceptions the reported violations correspond to.
    exceptions: frozenset[str] = field(default_factory=frozenset)


def _python_exceptions(kind: str) -> set[str]:
    match = re.match(r"uncaught exception: ([A-Za-z_]\w*)", kind) or re.match(r"([A-Z]\w*(?:Error|Exception))\b", kind)
    if match:
        return {match.group(1)}
    lowered = kind.lower()
    if lowered.startswith("assertion "):
        # A failed `assert` of the program itself; "unwinding assertion" is a bound artefact.
        return {"AssertionError"}
    if "division by zero" in lowered:
        return {"ZeroDivisionError"}
    if "null pointer" in lowered:
        return {"AttributeError", "TypeError"}
    if "array bounds" in lowered or "out-of-bounds read in list" in lowered or "index out of bounds" in lowered:
        return {"IndexError"}
    return set()


def classify_esbmc(result: ESBMCDirectResult) -> EsbmcReading:
    status = result.status
    if status in {"tool_error", "inconclusive"} and (
        "ESBMC caught SIGSEGV" in f"{result.stdout}\n{result.stderr}" or result.returncode in {-11, 139}
    ):
        return EsbmcReading("error", "ESBMC caught SIGSEGV: internal verifier error")
    if status == "violation_found":
        if only_verifier_artifacts(result.details):
            return EsbmcReading("artifact", "; ".join(result.details.get("violated_properties") or []))
        kinds = [str(k) for k in result.details.get("violated_properties") or []]
        names = frozenset(name for kind in kinds for name in _python_exceptions(kind))
        return EsbmcReading("violation", "; ".join(kinds), names)
    if status in _SAFE_STATUSES:
        return EsbmcReading("safe", status)
    if status == "timeout":
        return EsbmcReading("timeout", result.summary)
    if status == "killed":
        return EsbmcReading("out_of_memory", result.summary)
    if status in {"tool_error", "unsupported_case"}:
        diagnostic = diagnose_esbmc(status, result.stdout, result.stderr, result.raw_log_path,
                                    summary=result.summary)
        if diagnostic.kind in {"import", "dependency"}:
            return EsbmcReading("missing_dependency", diagnostic.message)
        if diagnostic.kind == "timeout":
            return EsbmcReading("timeout", diagnostic.message)
        return EsbmcReading("repairable", diagnostic.message)
    return EsbmcReading("error", result.summary or status)


_TERMINAL = {"timeout": ESBMC_TIMEOUT, "out_of_memory": ESBMC_OUT_OF_MEMORY, "missing_dependency": MISSING_DEPENDENCY,
             "repairable": UNSUPPORTED, "error": ESBMC_ERROR}


def handles(exception: str, handlers: frozenset[str]) -> bool:
    """Whether the caught names (``ValueError``, ``Exception``, ``json.JSONDecodeError``...) catch ``exception``;
    one rule for the whole pipeline (``except_match``)."""
    return handled(exception, handlers)


def final_verdict(reading: EsbmcReading, replay: ReplayVerdict,
                  caught: tuple[frozenset[str], ...] = ()) -> str:
    """``caught``: per call site of the target, the exception names its caller catches. When every site
    catches the exception, the failure is not reachable as a crash: HANDLED_BY_CALLER, not CONFIRMED."""
    if reading.kind == "violation":
        if replay.status == "reproduced":
            # ESBMC must have seen the same failure the replay reproduced at the hypothesis.
            if replay.exception_type not in reading.exceptions:
                return UNVALIDATED
            if caught and all(handles(replay.exception_type, sites) for sites in caught):
                return HANDLED_BY_CALLER
            return CONFIRMED
        return OTHER_FAILURE if replay.status == "other_failure" else UNVALIDATED
    if reading.kind == "artifact":
        return BOUND_INCONCLUSIVE
    if reading.kind == "safe":
        return ESBMC_MISSED if replay.status == "reproduced" else NOT_CONFIRMED
    return _TERMINAL[reading.kind]
