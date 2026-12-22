from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
import time
from hashlib import sha256
from pathlib import Path

from ..models import ESBMCDirectResult
from ..verify.procs import run_command

# The newest ESBMC is the default (Fernanda, 05/11 and 21/12/2026): the ~/esbmc-master checkout, behind a wrapper
# adding --no-pointer-check --no-align-check, the flags of every run since phase 13; without them 8.6 times out on
# small list programs (measured 16/10/2026). The scans of 12/2026 used the official v8.8. LLM_ESBMC overrides.
def default_esbmc(env: dict | None = None, home: Path | None = None) -> str:
    """LLM_ESBMC, else the master checkout (newest ESBMC), else the official release v8.8 wrapper, else ESBMC on PATH."""
    env = os.environ if env is None else env
    home = home or Path.home()
    if env.get("LLM_ESBMC"):
        return env["LLM_ESBMC"]
    master = home / "esbmc-master" / "esbmc.sh"
    if master.exists():
        return str(master)
    release = home / "esbmc-oficial-v8.8" / "esbmc.sh"
    if release.exists():
        return str(release)
    on_path = shutil.which("esbmc", path=env["PATH"]) if env.get("PATH") else None
    return on_path or str(master)


DEFAULT_ESBMC = default_esbmc()


def _bounded_incremental_flags(bound: int) -> list[str]:
    """Return the ESBMC flags that make the configured incremental bound real."""
    if isinstance(bound, bool) or bound < 1:
        raise ValueError("bound deve ser um inteiro maior ou igual a 1")
    return ["--incremental-bmc", "--max-k-step", str(bound)]


def _artifact_stem(file_path: Path) -> str:
    """Return a readable stem with a path hash to avoid cross-directory clashes."""
    digest = sha256(str(file_path.resolve()).encode("utf-8")).hexdigest()[:10]
    return f"{file_path.stem}_{digest}"


def _timeout_text(value: str | bytes | None) -> str:
    if isinstance(value, bytes):
        return value.decode("utf-8", errors="replace")
    return value or ""


def run_esbmc_direct(
    file_path: str | Path,
    esbmc_command: list[str] | None = None,
    bound: int = 5,
    timeout_seconds: int = 30,
    output_dir: str | Path | None = None,
    extra_flags: list[str] | None = None,
    multi_property: bool = True,
    bound_flags: list[str] | None = None,
) -> ESBMCDirectResult:
    """Run ESBMC directly; disable multi-property only for exact native witnesses.

    ``bound_flags`` replaces the default incremental-BMC bound flags.
    """
    file_path = Path(file_path)
    base_command = list(esbmc_command or ["esbmc"])

    # --multi-property: without it, ESBMC's __ESBMC_cover (implemented internally
    # as an inverted assert) can shadow the harness's own marked assert when both
    # trip on the same input, so "Violated property" reports the cover's own text
    # instead of the marker. With it, both are reported separately (verified
    # empirically 2026-09-04 during the ESBMC probe EXP-01).
    command = [
        *base_command, *(bound_flags if bound_flags is not None else _bounded_incremental_flags(bound)),
        *(["--multi-property"] if multi_property else []),
        *(extra_flags or []), str(file_path),
    ]

    executable = shutil.which(command[0])
    if executable is None:
        return ESBMCDirectResult(
            source_file=str(file_path),
            status="skipped",
            command=command,
            returncode=None,
            summary="ESBMC não encontrado no PATH. Verificação direta não executada.",
            details=_verification_metadata("skipped", bound, timeout_seconds),
        )

    start = time.monotonic()
    try:
        completed = run_command(command, timeout=timeout_seconds)
        elapsed = time.monotonic() - start
    except subprocess.TimeoutExpired as exc:
        partial_stdout = _timeout_text(exc.stdout)
        partial_stderr = _timeout_text(exc.stderr)
        partial_output = f"{partial_stdout}\n{partial_stderr}"
        raw_log_path = _write_direct_log(
            file_path, partial_output.strip(), output_dir
        )
        details = _verification_metadata("timeout", bound, timeout_seconds)
        details["partial_output_available"] = bool(partial_stdout or partial_stderr)
        details.update(_extract_esbmc_details(partial_output, file_path))
        return ESBMCDirectResult(
            source_file=str(file_path),
            status="timeout",
            command=command,
            returncode=None,
            summary=f"ESBMC direto excedeu o tempo limite de {timeout_seconds}s.",
            time_seconds=float(timeout_seconds),
            stdout=partial_stdout,
            stderr=partial_stderr,
            details=details,
            raw_log_path=str(raw_log_path),
        )

    stdout = completed.stdout or ""
    stderr = completed.stderr or ""
    combined = f"{stdout}\n{stderr}"

    status = _classify_esbmc_direct_result(combined, completed.returncode)

    details = _extract_esbmc_details(combined, file_path)
    details["bound"] = bound
    details["generated_vcc_count"] = _extract_generated_vcc_count(combined)
    details["zero_vccs"] = details["generated_vcc_count"] == 0

    # ESBMC returned SUCCESSFUL but issued no verification conditions — not a proof of safety
    if status == "no_violation_found" and details["zero_vccs"]:
        status = "no_vcc_generated"

    details.update(_verification_metadata(status, bound, timeout_seconds))

    raw_log_path = _write_direct_log(file_path, combined, output_dir)

    return ESBMCDirectResult(
        source_file=str(file_path),
        status=status,
        command=command,
        returncode=completed.returncode,
        summary=_summarize_direct(status, details, timeout_seconds),
        time_seconds=round(elapsed, 3),
        stdout=stdout,
        stderr=stderr,
        details=details,
        raw_log_path=str(raw_log_path),
    )


def _classify_esbmc_direct_result(output: str, returncode: int | None) -> str:
    """Classify ESBMC output into one of the five canonical statuses for Flow A."""
    # SIGKILL with no verdict printed: the kernel's out-of-memory killer (a memory cap on the run), not a bug of
    # ESBMC; our own timeout raises TimeoutExpired instead (idea B29).
    if returncode in {-9, 137} and "VERIFICATION" not in output:
        return "killed"
    if "ESBMC caught SIGSEGV" in output or returncode in {-11, 139}:
        return "tool_error"
    if re.search(
        r"Undefined function .*replacing with assert\(false\)", output, re.IGNORECASE
    ):
        return "unsupported_case"
    if "VERIFICATION" not in output and re.search(r"(?:ERROR:\s*)?TypeError:", output):
        return "tool_error"
    if "ERROR:" in output and "VERIFICATION" not in output:
        # Distinguish "unsupported" (missing module/feature) from generic crash
        if "Cannot open file" in output or "not supported" in output.lower():
            return "unsupported_case"
        return "tool_error"
    return _classify_esbmc_result(output, returncode)


def _extract_generated_vcc_count(output: str) -> int | None:
    match = re.search(r"Generated\s+(\d+)\s+VCC(?:\(s\)|s)?", output, re.IGNORECASE)
    if match is None:
        return None
    return int(match.group(1))


def _summarize_direct(status: str, details: dict, timeout_seconds: int = 30) -> str:
    prop_kind = str(details.get("property_kind", "")).strip()
    location  = str(details.get("location", "")).strip()
    zero_vccs = details.get("zero_vccs", False)

    if status == "violation_found":
        base = f"ESBMC direto encontrou violação: {prop_kind}." if prop_kind else "ESBMC direto encontrou violação."
        return f"{base} Local: {location}." if location else base
    if status == "no_violation_found":
        if zero_vccs:
            return (
                "ESBMC direto: sem violação, mas 0 VCCs geradas — prova pode ser vazia "
                "(nenhuma computação relevante sobreviveu ao slicer)."
            )
        bound = details.get("bound")
        if bound is not None:
            return f"ESBMC direto: sem violação até o bound analisado (k={bound})."
        return "ESBMC direto: sem violação no bound analisado."
    if status == "no_vcc_generated":
        return "ESBMC direto: 0 VCCs geradas — arquivo sem chamadas verificáveis no nível de módulo."
    if status == "timeout":
        return f"ESBMC direto excedeu o tempo limite de {timeout_seconds}s."
    if status == "killed":
        return "ESBMC morto pelo sistema (SIGKILL) sem veredito; provável falta de memória."
    if status == "tool_error":
        return "ESBMC direto encontrou erro interno (tipo não suportado, annotation ausente, etc.)."
    if status == "unsupported_case":
        return "ESBMC direto: arquivo não suportado (módulo Python ausente ou feature não implementada)."
    return "ESBMC direto: resultado inconclusivo."


def _write_direct_log(file_path: Path, combined: str, output_dir: str | Path | None = None) -> Path:
    if output_dir is not None:
        logs_dir = Path(output_dir) / "esbmc_outputs"
    else:
        # Resolve relative to project root, not CWD
        logs_dir = Path(tempfile.gettempdir()) / "llm-esbmc" / "esbmc_outputs"
    logs_dir.mkdir(parents=True, exist_ok=True)
    target = logs_dir / f"{_artifact_stem(file_path)}_direct.log"
    target.write_text(combined, encoding="utf-8")
    return target


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

def _classify_esbmc_result(output: str, returncode: int | None) -> str:
    # --incremental-bmc prints a verdict per k-step; only the last one is final.
    verdicts = re.findall(r"^VERIFICATION (FAILED|SUCCESSFUL|UNKNOWN)\b", output, re.MULTILINE)
    if verdicts and verdicts[-1] == "FAILED" and _only_unsupported_function_failed(output):
        return "unsupported_case"
    if verdicts:
        return {
            "FAILED": "violation_found",
            "SUCCESSFUL": "no_violation_found",
            "UNKNOWN": "inconclusive",
        }[verdicts[-1]]
    if returncode == 0:
        return "no_violation_found"
    return "inconclusive"


def _only_unsupported_function_failed(output: str) -> bool:
    """ESBMC-Python turns a call it cannot model into a failing property
    ("Unsupported function 'X' is reached"); that is a frontend limit, not a bug."""
    kinds = [
        match.group(1).strip()
        for match in re.finditer(
            r"Violated property:\n(?:[ \t]+file .*\n)?(?:[ \t]+called from .*\n)*[ \t]+(.*)\n", output
        )
    ]
    return bool(kinds) and all(k.startswith("Unsupported function") for k in kinds)


def _extract_esbmc_details(
    output: str,
    source_path: Path | None = None,
) -> dict[str, object]:
    normalized_lines = output.splitlines()
    warnings: list[str] = []
    counterexample: list[str] = []
    property_kind = ""
    property_text = ""
    location = ""
    function_name = ""

    path_text = str(source_path).replace("\\", "/") if source_path else ""

    for raw_line in normalized_lines:
        if "SyntaxWarning:" in raw_line:
            warning_text = raw_line.split("SyntaxWarning:", 1)[1].strip()
            if warning_text and warning_text not in warnings:
                warnings.append(warning_text)

        if raw_line.startswith("State ") and (not path_text or path_text in raw_line):
            function_match = re.search(r"function ([^ ]+) thread", raw_line)
            line_match     = re.search(r" line (\d+) column ", raw_line)
            if function_match:
                function_name = function_match.group(1)
            if line_match:
                location = f"linha {line_match.group(1)}"
                if function_name:
                    location = f"{function_name}, {location}"

        assignment_match = re.match(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*=\s*([^\(\n]+)", raw_line)
        if assignment_match:
            variable = assignment_match.group(1).strip()
            value    = assignment_match.group(2).strip()
            if variable not in {"l", "item"}:
                rendered = f"{variable} = {value}"
                if rendered not in counterexample:
                    counterexample.append(rendered)

    # --multi-property makes ESBMC print one "Violated property:" block per
    # failed property (e.g. one for a __ESBMC_cover reachability goal, another
    # for the harness's own marked assert) instead of stopping at the first.
    # Each block is "Violated property:\n" followed by consecutive indented
    # lines, ending at the next blank line.
    violated_properties: list[dict[str, str]] = []
    property_records: list[dict[str, object]] = []
    previous_block_end = 0
    for block_match in re.finditer(r"Violated property:\n((?:[ \t]+.*\n)+)", output):
        trace = output[previous_block_end:block_match.start()]
        previous_block_end = block_match.end()
        # Each property owns its trace; never replay the six-line display summary.
        trace = trace.rsplit("[Counterexample]", 1)[-1]
        assignments = []
        frames = []
        state_function = ""
        state_line = None
        for raw in trace.splitlines():
            state = re.match(r"State \d+ .*? line (\d+) column \d+(?: function ([^ ]+))? thread", raw)
            if state:
                state_line = int(state.group(1))
                state_function = state.group(2) or ""
                continue
            match = re.fullmatch(r"\s+([A-Za-z_]\w*)\s*=\s*(.*?)\s*", raw)
            if match:
                value = re.sub(r"\s+\([01 ]+\)$", "", match.group(2))
                assignments.append(f"{match.group(1)} = {value}")
                frames.append({
                    "function": state_function, "line": state_line,
                    "name": match.group(1), "value": value,
                })
        block_lines = [ln.strip() for ln in block_match.group(1).splitlines() if ln.strip()]
        block_kind = ""
        block_text = ""
        block_location = ""
        block_function = ""
        block_file = ""
        block_line = None
        block_column = None
        for ln in block_lines:
            # A module-level violation has a location line with no " function ".
            if ln.startswith("file ") and " line " in ln:
                fm = re.search(r"function ([^ ]+)", ln)
                lm = re.search(r" line (\d+)", ln)
                block_file = ln[len("file "):ln.index(" line ")]
                if fm:
                    block_function = fm.group(1)
                cm = re.search(r" column (\d+)", ln)
                block_column = int(cm.group(1)) if cm else None
                if lm:
                    block_line = int(lm.group(1))
                    block_location = f"linha {lm.group(1)}"
                    if block_function:
                        block_location = f"{block_function}, {block_location}"
                continue
            # ESBMC 8.9+ prints caller-chain lines ("called from file ...") before the property kind.
            if ln.startswith("called from "):
                continue
            if not block_kind:
                block_kind = ln
                continue
            if not block_text:
                block_text = ln
                break
        if block_kind:
            record = {"kind": block_kind, "text": block_text, "location": block_location, "file": block_file}
            property_records.append({
                **record, "line": block_line, "column": block_column,
                "counterexample": assignments, "assignments": frames,
            })
            if block_kind not in {v["kind"] for v in violated_properties}:
                violated_properties.append(record)

    if violated_properties:
        property_kind = violated_properties[0]["kind"]
        property_text = violated_properties[0]["text"]
        location = violated_properties[0]["location"] or location
        function_name = function_name or (location.split(",")[0] if location else "")

    return {
        "warnings": warnings,
        "counterexample": counterexample[:6],
        "violated_property_records": property_records,
        "violated_properties": [v["kind"] for v in violated_properties],
        "violated_locations": [v["location"] for v in violated_properties],
        "violated_files": [v["file"] for v in violated_properties],
        "property_kind": property_kind,
        "property_text": property_text,
        "location": location,
        "function": function_name,
    }


_ESBMC_LIBRARY_PATHS = ("/esbmc-vfs/", "/c2goto/library/")
# Operational-model checks that mirror a real CPython exception on the same input.
_PYTHON_EXCEPTION_MESSAGE = re.compile(r"^([A-Z]\w*(Error|Exception)\b|invalid literal for int\(\))")


def _is_verifier_artifact(kind: str, file: str) -> bool:
    """A violation of the verifier itself, not of the program under test.

    Unwinding assertions are --unwind bound artefacts. Other failures raised
    inside ESBMC's own C library/operational models (e.g. strstr's "invalid
    pointer" on a symbolic str) have no CPython counterpart unless the model
    reports a Python exception.
    """
    if kind.startswith("unwinding assertion"):
        return True
    # A NULL pointer reaches a model only when the program passed None (``None.insert(x)``).
    if "null pointer" in kind.lower():
        return False
    return any(part in file for part in _ESBMC_LIBRARY_PATHS) and not _PYTHON_EXCEPTION_MESSAGE.match(kind)


def only_verifier_artifacts(details: dict[str, object]) -> bool:
    """True when every violated property ESBMC reported is a verifier artefact."""
    kinds = [str(kind) for kind in details.get("violated_properties") or []]
    files = [str(file) for file in details.get("violated_files") or []]
    files += [""] * (len(kinds) - len(files))
    return bool(kinds) and all(_is_verifier_artifact(k, f) for k, f in zip(kinds, files))


def _verification_metadata(
    status: str,
    bound: int,
    timeout_seconds: int,
    inconclusive_reason: str | None = None,
) -> dict[str, object]:
    """Return report-facing semantics without replacing ESBMC's raw status."""
    if status == "violation_found":
        outcome = "bug_confirmed"
    elif status == "no_violation_found":
        outcome = "not_confirmed_within_bound"
    else:
        outcome = "inconclusive"

    metadata: dict[str, object] = {
        "bound": bound,
        "timeout_seconds": timeout_seconds,
        "outcome": outcome,
    }
    if inconclusive_reason is not None:
        metadata["inconclusive_reason"] = inconclusive_reason
    elif outcome == "inconclusive":
        metadata["inconclusive_reason"] = status
    return metadata
