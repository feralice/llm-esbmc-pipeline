from __future__ import annotations

import json
import subprocess
import tempfile
import time
from pathlib import Path

from ..codex_lean import lean_args
from ...models import CodeUnit, Finding
from ..findings import (
    coerce_findings_payload,
    finding_from_dict,
    normalize_findings,
    strip_markdown_json,
)
from ..prompts import build_user_prompt, load_system_prompt
from ..rate_limit import call_failure
from ..codex_events import refuse_tool_use
from ..telemetry import response_event


class CodexAnalyzer:
    """LLM analyzer backed by the local ``codex exec`` CLI.

    The CLI returns plain text in the output file. The deterministic findings
    parser and AST grounding step remain the same as the API backends.
    """

    def __init__(
        self,
        model: str = "",
        timeout_seconds: int = 300,
        codex_command: str = "codex",
        include_smells: bool = True,
        v2_detection: bool = False,
        v2_variants: tuple[str, ...] = (),
    ) -> None:
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.codex_command = codex_command
        self.include_smells = include_smells
        self.v2_detection = v2_detection
        self.v2_variants = v2_variants
        self.telemetry_events: list[dict] = []

    def analyze(self, unit: CodeUnit) -> list[Finding]:
        started = time.monotonic()
        try:
            response = self._run_cli(
                load_system_prompt(include_smells=self.include_smells, v2_detection=self.v2_detection, v2_variants=self.v2_variants),
                build_user_prompt(unit, include_smells=self.include_smells, v2_variants=self.v2_variants),
            )
            payload = json.loads(strip_markdown_json(response["output_text"]))
            findings = [finding_from_dict(item) for item in coerce_findings_payload(payload)]
            result = normalize_findings(unit, findings, v2_detection=self.v2_detection)
        except Exception as exc:
            self.telemetry_events.append(response_event(
                provider="codex",
                requested_model=self.model,
                duration_seconds=time.monotonic() - started,
                error=exc,
            ))
            raise
        self.telemetry_events.append(response_event(
            provider="codex",
            requested_model=self.model,
            duration_seconds=time.monotonic() - started,
            response=response,
        ))
        return result


    def _run_cli(self, system_prompt: str, user_prompt: str, schema: dict | None = None) -> dict:
        """With ``schema`` (the A27 request and --check-findings) the answer also comes parsed, in ``payload``."""
        if schema is not None:
            user_prompt = f"{user_prompt}\n\nJSON schema of the answer:\n{json.dumps(schema)}"
        with tempfile.NamedTemporaryFile(
            mode="r", suffix=".txt", delete=False, encoding="utf-8"
        ) as handle:
            output_path = Path(handle.name)
        try:
            command = [
                self.codex_command,
                "exec",
                *lean_args(),
                "--sandbox",
                "read-only",
                "--json",
                "-o",
                str(output_path),
            ]
            if self.model:
                command.extend(["-m", self.model])
            command.append(
                f"{system_prompt}\n\n{user_prompt}\n\n"
                "Return only the JSON object required by the schema."
            )
            try:
                completed = subprocess.run(
                    command,
                    check=False,
                    capture_output=True,
                    text=True,
                    timeout=self.timeout_seconds,
                    stdin=subprocess.DEVNULL,
                )
            except subprocess.TimeoutExpired as exc:
                raise TimeoutError(f"Timeout ao chamar {self.codex_command} exec.") from exc
            except FileNotFoundError as exc:
                raise RuntimeError(f"Comando {self.codex_command!r} não encontrado no PATH.") from exc

            usage: dict[str, int] = {}
            returned_model = None
            for line in completed.stdout.splitlines():
                line = line.strip()
                if not line.startswith("{"):
                    continue
                try:
                    event = json.loads(line)
                except json.JSONDecodeError:
                    continue
                if event.get("type") == "turn.completed":
                    usage = event.get("usage") or {}
                elif event.get("type") == "turn.failed":
                    detail = json.dumps(event.get("error") or event, ensure_ascii=False)
                    raise call_failure(f"codex exec: turno falhou: {detail}", detail)
                if isinstance(event.get("model"), str):
                    returned_model = event["model"]

            if completed.returncode != 0 or not output_path.exists():
                raise RuntimeError(
                    f"codex exec saiu com código {completed.returncode}: "
                    f"{completed.stderr.strip()[:500]}"
                )
            refuse_tool_use(completed.stdout)
            output_text = output_path.read_text(encoding="utf-8")
            return {
                "output_text": output_text,
                **({} if schema is None else {"payload": json.loads(strip_markdown_json(output_text))}),
                "model": returned_model or self.model,
                "usage": {
                    "input_tokens": usage.get("input_tokens"),
                    "output_tokens": usage.get("output_tokens"),
                },
            }
        finally:
            output_path.unlink(missing_ok=True)
