from __future__ import annotations

import json
import os
import subprocess
import tempfile
import time

from ...models import CodeUnit, Finding
from ..findings import coerce_findings_payload, finding_from_dict, normalize_findings, strip_markdown_json
from ..prompts import build_user_prompt, load_system_prompt
from ..rate_limit import UsageLimitReached, call_failure
from ..schema import FINDINGS_JSON_SCHEMA, v2_findings_schema
from ..telemetry import response_event

# In print mode the agent reads files outside its folder, even with --sandbox (tested on 1.6.2), so it could open the
# fixed version of a benchmark bug. Every action the CLI documents is denied for the call.
_DENY = ["read_file(*)", "write_file(*)", "command(*)", "read_url(*)", "execute_url(*)", "download_url(*)", "mcp(*)"]
_SETTINGS = json.dumps({"permissions": {"deny": _DENY}})
_KEYS = ("ANTHROPIC_API_KEY", "GEMINI_API_KEY", "GOOGLE_API_KEY", "OPENAI_API_KEY")


class AgyCliAnalyzer:
    """LLM analyzer backed by the local Antigravity CLI (``agy --print``), billed to its plan.

    The reasoning effort is part of the model name (``gemini-4-neon-medium``). The CLI has no option to replace its own
    system prompt, so each call carries about 18 thousand tokens of it: compare models with that in mind.
    """

    def __init__(self, model: str = "", timeout_seconds: int = 300, agy_command: str = "agy",
                 include_smells: bool = True, v2_detection: bool = False, v2_variants: tuple[str, ...] = ()) -> None:
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.agy_command = agy_command
        self.include_smells = include_smells
        self.v2_detection = v2_detection
        self.v2_variants = v2_variants
        self.telemetry_events: list[dict] = []

    def analyze(self, unit: CodeUnit) -> list[Finding]:
        started = time.monotonic()
        try:
            response = self._run_cli(
                load_system_prompt(include_smells=self.include_smells, v2_detection=self.v2_detection,
                                   v2_variants=self.v2_variants),
                build_user_prompt(unit, include_smells=self.include_smells, v2_variants=self.v2_variants),
            )
            findings = [finding_from_dict(item) for item in coerce_findings_payload(response["payload"])]
            result = normalize_findings(unit, findings, v2_detection=self.v2_detection)
        except Exception as exc:
            self.telemetry_events.append(response_event(
                provider="agy_cli", requested_model=self.model, duration_seconds=time.monotonic() - started, error=exc))
            raise
        self.telemetry_events.append(response_event(
            provider="agy_cli", requested_model=self.model, duration_seconds=time.monotonic() - started,
            response=response))
        return result

    def _run_cli(self, system_prompt: str, user_prompt: str, schema: dict | None = None) -> dict:
        schema = schema or (v2_findings_schema(self.v2_variants) if self.v2_detection else FINDINGS_JSON_SCHEMA)["schema"]
        command = [self.agy_command, "--print", f"{system_prompt}\n\n{user_prompt}", "--output-format", "stream-json",
                   "--json-schema", json.dumps(schema), "--disable-slash-commands", "--new-project", "--sandbox",
                   "--settings", _SETTINGS]
        if self.model:
            command += ["--model", self.model]
        env = {key: value for key, value in os.environ.items() if key not in _KEYS}  # the plan's login, not a .env key
        try:
            with tempfile.TemporaryDirectory(prefix="agy_isolated_") as directory:
                completed = subprocess.run(command, check=False, capture_output=True, text=True, env=env,
                                           timeout=self.timeout_seconds, stdin=subprocess.DEVNULL, cwd=directory)
        except subprocess.TimeoutExpired as exc:
            raise TimeoutError(f"Timeout ao chamar {self.agy_command} --print.") from exc
        except FileNotFoundError as exc:
            raise RuntimeError(f"Comando {self.agy_command!r} não encontrado no PATH.") from exc
        return self._read_stream(completed)

    def _read_stream(self, completed: subprocess.CompletedProcess) -> dict:
        result: dict | None = None
        tools: list[str] = []
        for line in completed.stdout.splitlines():
            try:
                event = json.loads(line)
            except json.JSONDecodeError:
                continue
            if not isinstance(event, dict):
                continue
            step = event.get("step_update") or {}
            if step.get("tool_name") and step["tool_name"] != "finish":
                tools.append(step["tool_name"])
            if event.get("event") == "result":
                result = event.get("result") or {}
        if completed.returncode != 0 or result is None or result.get("status") != "SUCCESS":
            detail = json.dumps(result, ensure_ascii=False) if result else (completed.stderr or completed.stdout).strip()
            message = f"{self.agy_command} --print falhou (código {completed.returncode}): {detail[:500]}"
            if any(mark in detail.lower() for mark in ("quota", "resource_exhausted", "limit reached")):
                raise UsageLimitReached(message)
            raise call_failure(message, detail)
        if tools:
            raise RuntimeError(f"{self.agy_command}: resposta descartada, o agente tentou usar {sorted(set(tools))}")
        payload = result.get("structured_output")
        if payload is None:
            payload = json.loads(strip_markdown_json(result.get("response") or ""))
        usage = result.get("usage") or {}
        cached = usage.get("cache_read_tokens")
        return {"payload": payload, "model": self.model, "usage": {
            "input_tokens": usage.get("input_tokens"), "output_tokens": usage.get("output_tokens"),
            "input_tokens_details": {"cached_tokens": cached}}}
