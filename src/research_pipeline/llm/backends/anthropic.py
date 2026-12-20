from __future__ import annotations

import json
import os
import time
from urllib import error, request

from ...models import CodeUnit, Finding
from ..findings import (
    coerce_findings_payload,
    finding_from_dict,
    normalize_findings,
    strip_markdown_json,
)
from ..prompts import build_user_prompt, load_system_prompt
from ..rate_limit import UsageLimitReached, call_failure
from ..telemetry import response_event


class AnthropicAnalyzer:
    """LLM analyzer backed by the Anthropic Messages API."""

    _API_URL = "https://api.anthropic.com/v1/messages"
    _API_VERSION = "2023-06-01"

    def __init__(
        self,
        api_key: str | None = None,
        model: str = "claude-opus-4-8",
        timeout_seconds: int = 60,
        include_smells: bool = True,
        v2_detection: bool = False,
        v2_variants: tuple[str, ...] = (),
    ) -> None:
        resolved_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
        self.model = model
        self.timeout_seconds = timeout_seconds
        self.include_smells = include_smells
        self.v2_detection = v2_detection
        self.v2_variants = v2_variants
        if not resolved_key:
            raise ValueError(
                "ANTHROPIC_API_KEY não configurada. Defina a variável de ambiente ou passe api_key."
            )
        self.api_key: str = resolved_key
        self.telemetry_events: list[dict] = []
        self.last_attempts = 1

    def analyze(self, unit: CodeUnit) -> list[Finding]:
        system_prompt = load_system_prompt(
            include_smells=self.include_smells, v2_detection=self.v2_detection, v2_variants=self.v2_variants,
        )
        payload = {
            "model": self.model,
            "max_tokens": 4096,
            "system": [{"type": "text", "text": system_prompt, "cache_control": {"type": "ephemeral"}}],
            "messages": [
                {"role": "user", "content": build_user_prompt(unit, include_smells=self.include_smells, v2_variants=self.v2_variants)},
            ],
        }

        started = time.monotonic()
        try:
            raw_response = self._post_json(payload)
        except Exception as exc:
            self.telemetry_events.append(response_event(
                provider="anthropic", requested_model=self.model,
                duration_seconds=time.monotonic() - started, error=exc, attempts=self.last_attempts,
            ))
            raise
        self.telemetry_events.append(response_event(
            provider="anthropic", requested_model=self.model,
            duration_seconds=time.monotonic() - started, response=raw_response, attempts=self.last_attempts,
        ))
        findings_data = self._extract_findings_payload(raw_response)
        findings = [finding_from_dict(item) for item in findings_data]
        return normalize_findings(unit, findings, v2_detection=self.v2_detection)


    def _post_json(self, payload: dict, _retries: int = 3) -> dict:
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "x-api-key": self.api_key,
            "anthropic-version": self._API_VERSION,
            "Content-Type": "application/json",
        }
        for attempt in range(_retries):
            self.last_attempts = attempt + 1
            req = request.Request(self._API_URL, data=body, headers=headers, method="POST")
            try:
                with request.urlopen(req, timeout=self.timeout_seconds) as response:
                    return json.loads(response.read().decode("utf-8"))
            except error.HTTPError as exc:
                details = exc.read().decode("utf-8", errors="replace")
                if exc.code in (429, 500, 502, 503, 504, 529) and attempt < _retries - 1:
                    time.sleep(30 if exc.code == 429 else 2 ** (attempt + 2))
                    continue
                message = f"Falha ao chamar Anthropic API: {exc.code} {details}"
                if exc.code in (429, 529):
                    raise UsageLimitReached(message) from exc
                raise call_failure(message, details) from exc
            except (error.URLError, TimeoutError) as exc:
                if attempt < _retries - 1:
                    time.sleep(2 ** attempt)
                    continue
                raise RuntimeError(f"Falha de rede ao chamar Anthropic API: {exc}") from exc
        raise RuntimeError("Anthropic API falhou após todas as tentativas.")

    def _extract_findings_payload(self, response_data: dict) -> list[dict]:
        return coerce_findings_payload(self._extract_json_payload(response_data))

    def _extract_json_payload(self, response_data: dict) -> dict:
        for block in response_data.get("content", []):
            if block.get("type") == "text":
                return json.loads(strip_markdown_json(block["text"]))
        raise RuntimeError("A resposta da Anthropic não contém texto JSON analisável.")
