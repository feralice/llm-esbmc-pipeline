"""Second pass over the detector's findings: another call tries to prove each one wrong and says how likely it is a bug.

It only orders and marks. Dropping what it refutes lost 10 of 40 correct findings in the 23/12/2026 triage.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path

from ..models import CodeUnit, Finding
from .prompts import _bounded_source, _source_for_llm
from .rate_limit import UsageLimitReached
from .telemetry import response_event

MAIN_LIST = 3  # likelihood from which a finding goes to the main list; chosen on the triage bugs
VERDICTS = ("real", "unclear", "refuted")
CHECK_SCHEMA = {
    "type": "object",
    "properties": {"checks": {"type": "array", "items": {
        "type": "object",
        "properties": {"number": {"type": "integer"}, "reason": {"type": "string"},
                       "verdict": {"type": "string", "enum": list(VERDICTS)},
                       "likelihood": {"type": "integer", "enum": [1, 2, 3, 4, 5]}},
        "required": ["number", "reason", "verdict", "likelihood"], "additionalProperties": False}}},
    "required": ["checks"], "additionalProperties": False}


def check_prompt() -> str:
    return (Path(__file__).resolve().parents[1] / "prompts/validacao_achados.txt").read_text(encoding="utf-8")


def check_request(code: str, context: str, findings: list[dict]) -> str:
    """What the validator reads. ``findings`` need ``expression``, ``violated_property`` and ``note``."""
    listed = "\n\n".join(f"### Report {n}\nExpression: {f['expression']}\nClaim: {f['violated_property']}\n"
                         f"Explanation: {f['note']}" for n, f in enumerate(findings, 1))
    related = f"<PROJECT_CODE>\n{context}\n</PROJECT_CODE>\n\n" if context else ""
    return (f"<FUNCTION>\n{code}\n</FUNCTION>\n\n{related}<REPORTS>\n{listed}\n</REPORTS>\n\n"
            f"Give one answer for each of the {len(findings)} reports.")


def check_findings(ask: Callable[[str, str, dict], dict], code: str, context: str, findings: list[dict]) -> list[dict]:
    """One check per finding, in order. Raises when an answer is missing or repeated, so none is guessed."""
    if not findings:
        return []
    checks = ask(check_prompt(), check_request(code, context, findings), CHECK_SCHEMA)["checks"]
    by_number = {c["number"]: c for c in checks}
    if len(checks) != len(findings) or set(by_number) != set(range(1, len(findings) + 1)):
        raise ValueError(f"respostas {sorted(c['number'] for c in checks)} para {len(findings)} achados")
    return [{k: by_number[n][k] for k in ("verdict", "likelihood", "reason")} for n in range(1, len(findings) + 1)]


class CheckingAnalyzer:
    """Runs the detection, then the check, and returns the same findings with the most likely first.

    A failed check keeps the detector's order and leaves the findings without a score. Other attributes are the inner's.
    """

    checks_findings = True

    def __init__(self, inner, backend: str, log: Path) -> None:
        if not hasattr(inner, "_run_cli"):
            raise ValueError("--check-findings só existe nos backends claude_cli, agy_cli e codex")
        self._inner, self._backend, self._log = inner, backend, log

    def _ask(self, system: str, user: str, schema: dict) -> dict:
        started = time.monotonic()
        event: dict = {}
        try:
            event["response"] = self._inner._run_cli(system, user, schema=schema)
            return event["response"]["payload"]
        except Exception as exc:
            event["error"] = exc
            raise
        finally:
            self._inner.telemetry_events.append(response_event(
                provider=self._backend, requested_model=self._inner.model,
                duration_seconds=time.monotonic() - started, **event))

    def analyze(self, unit: CodeUnit) -> list[Finding]:
        findings = self._inner.analyze(unit)
        rows = [{"expression": str(f.metadata.get("expression", "")), "note": f.explanation,
                 "violated_property": str(f.metadata.get("violated_property", ""))} for f in findings]
        try:
            checks = check_findings(self._ask, _bounded_source(_source_for_llm(unit)), unit.requested_context, rows)
        except UsageLimitReached:
            raise
        except Exception as exc:  # noqa: BLE001 - the findings are worth more than their order
            checks = [{"verdict": "", "likelihood": 0, "reason": f"sem conferência: {exc}"} for _ in findings]
        for finding, check in zip(findings, checks, strict=True):
            finding.metadata["check"] = check
        with self._log.open("a", encoding="utf-8") as log:
            for row, check in zip(rows, checks, strict=True):
                log.write(json.dumps({"file": str(unit.path), "function": unit.qualname, **row, **check},
                                     ensure_ascii=False) + "\n")
        return sorted(findings, key=lambda f: -f.metadata["check"]["likelihood"])  # type: ignore[index]

    def __getattr__(self, name: str):
        return getattr(self._inner, name)

    def __setattr__(self, name: str, value) -> None:
        if name in ("_inner", "_backend", "_log"):
            object.__setattr__(self, name, value)
        else:  # routing changes ``v2_variants`` between functions
            setattr(self._inner, name, value)


def render_checked(log: Path) -> str:
    """The findings of a run as Markdown: the main list, then the less likely ones and those without a score."""
    rows = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    rows = list({(r["file"], r["function"], r["expression"], r["note"]): r for r in rows}.values())
    rows.sort(key=lambda r: -r["likelihood"])
    out = ["# Achados da LLM, do mais provável ao menos provável", "",
           "A chance (1 a 5) é a opinião de outra chamada da LLM. Não é confirmação e nenhum achado foi apagado."]
    for title, chosen in ((f"Lista principal (chance {MAIN_LIST} ou mais)", [r for r in rows if r["likelihood"] >= MAIN_LIST]),
                          ("Menos prováveis", [r for r in rows if 0 < r["likelihood"] < MAIN_LIST]),
                          ("Sem conferência", [r for r in rows if not r["likelihood"]])):
        if not chosen:
            continue
        out += ["", f"## {title}: {len(chosen)}"]
        for r in chosen:
            expression = " ".join(r["expression"].split()).replace("`", "'")
            out += ["", f"### {Path(r['file']).name}, `{r['function']}`, chance {r['likelihood'] or 'não medida'}", "",
                    f"- Expressão: `{expression}`", f"- Problema: {r['violated_property']}", f"- Explicação: {r['note']}",
                    f"- Conferência: {r['reason']}"]
    return "\n".join(out) + "\n"
