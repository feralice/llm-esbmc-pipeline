"""The simplification ladder, as the verification loop uses it (ideas B3 and B12).

When ESBMC refuses to convert a program, or runs out of time, the same program is simplified and checked
again: level A turns the functions the target calls into typed stubs, level B cuts the target down to the
suspect expression. At most these two tries, in this order; the first one ESBMC gives a verdict on wins.

What the result may claim is decided by the caller (``loop.verify_hypothesis``): a "safe" on a simplified
program is only inconclusive, and a violation still has to be reproduced in CPython on the original code.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from research_pipeline.models import ESBMCDirectResult

from .callee_stubs import stub_callees
from .esbmc_run import VERDICT_KINDS, check
from .outcome import EsbmcReading
from .suspect_slice import slice_to_suspect

LEVEL_A, LEVEL_B = "A", "B"
# Why a level was not run, recorded so a count of "tried" is never mistaken for "ran".
NO_CHANGE, NOT_APPLICABLE = "no_change", "not_applicable"


@dataclass
class LadderOutcome:
    level: str = ""  # "A", "B", or "" when no level gave an ESBMC verdict
    tried: list[dict] = field(default_factory=list)
    esbmc: ESBMCDirectResult | None = None
    reading: EsbmcReading | None = None
    how: dict = field(default_factory=dict)
    program_path: str = ""

    def record(self) -> dict:
        return {"level": self.level or "none", "tried": self.tried}


def _candidates(source: str, target: str, suspect: str):
    stubbed, report = stub_callees(source, target)
    yield LEVEL_A, stubbed, {"stubbed": len(report.stubbed), "no_return_type": len(report.no_return_type),
                              "unsupported_type": len(report.unsupported_type)}, bool(report.stubbed)
    sliced = slice_to_suspect(source, target, suspect) if suspect.strip() else None
    if sliced is None:
        yield LEVEL_B, source, {}, None
    else:
        yield LEVEL_B, sliced[0], {"kept": sliced[1].kept, "dropped": sliced[1].dropped}, True


def run_ladder(source: str, target: str, suspect: str, *, path: Path, esbmc_command: list[str] | None,
               bound: int, timeout_seconds: int, work_dir: Path) -> LadderOutcome:
    """``path`` is the program already refused; each simplified copy is written beside it and checked."""
    outcome = LadderOutcome()
    for level, text, detail, changed in _candidates(source, target, suspect):
        if changed is None or (changed is False):
            outcome.tried.append({"level": level, "ran": False,
                                  "why": NOT_APPLICABLE if changed is None else NO_CHANGE, **detail})
            continue
        copy_path = path.with_name(f"{path.stem}_ladder{level}.py")
        copy_path.write_text(text, encoding="utf-8")
        esbmc, reading, how = check(copy_path, esbmc_command=esbmc_command, bound=bound,
                                    timeout_seconds=timeout_seconds, work_dir=work_dir / f"ladder{level}")
        outcome.tried.append({"level": level, "ran": True, "reading": reading.kind, "message": reading.message,
                              "esbmc_status": esbmc.status, **detail})
        if reading.kind in VERDICT_KINDS:
            outcome.level, outcome.esbmc, outcome.reading, outcome.how = level, esbmc, reading, how
            outcome.program_path = str(copy_path)
            return outcome
    return outcome
