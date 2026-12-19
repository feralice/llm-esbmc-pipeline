"""B29: an ESBMC killed by the system (SIGKILL, the out-of-memory killer under a memory cap) is a limit of the
machine. Before 18/12/2026 it was read as 'inconclusive' and ended as ESBMC_ERROR, an internal ESBMC error."""
import stat
from pathlib import Path

from research_pipeline.verification.esbmc_runner import run_esbmc_direct
from research_pipeline.verify.outcome import ESBMC_OUT_OF_MEMORY, classify_esbmc, final_verdict
from research_pipeline.verify.replay import ReplayVerdict
from research_pipeline.verify.verdict_groups import NOT_VERIFIED, group_of


def _esbmc(tmp_path: Path, body: str) -> list[str]:
    script = tmp_path / "esbmc"
    script.write_text("#!/bin/sh\n" + body, encoding="utf-8")
    script.chmod(script.stat().st_mode | stat.S_IEXEC)
    return [str(script)]


def test_a_sigkilled_esbmc_is_out_of_memory_not_an_esbmc_error(tmp_path: Path) -> None:
    program = tmp_path / "p.py"
    program.write_text("x: int = 1\n", encoding="utf-8")
    result = run_esbmc_direct(program, esbmc_command=_esbmc(tmp_path, "echo Parsing; kill -9 $$\n"),
                              output_dir=tmp_path)
    assert result.status == "killed" and "memória" in result.summary
    reading = classify_esbmc(result)
    verdict = final_verdict(reading, ReplayVerdict("not_reproduced"))
    assert verdict == ESBMC_OUT_OF_MEMORY and group_of(verdict) == NOT_VERIFIED


def test_a_verdict_printed_before_the_kill_still_counts(tmp_path: Path) -> None:
    program = tmp_path / "p.py"
    program.write_text("x: int = 1\n", encoding="utf-8")
    result = run_esbmc_direct(program, esbmc_command=_esbmc(tmp_path, "echo VERIFICATION SUCCESSFUL; kill -9 $$\n"),
                              output_dir=tmp_path)
    assert result.status != "killed"


def test_the_report_counts_it_apart_from_esbmc_crashes() -> None:
    from research_pipeline.verify.levels import MEMORY, limit_group
    assert limit_group(ESBMC_OUT_OF_MEMORY, "ESBMC morto pelo sistema") == MEMORY
