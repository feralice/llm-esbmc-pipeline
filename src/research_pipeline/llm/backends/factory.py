from __future__ import annotations

import os
from typing import Literal

from ...llm.protocols import LLMAnalyzer
from .agy_cli import AgyCliAnalyzer
from .anthropic import AnthropicAnalyzer
from .chat_completions import ChatCompletionsAnalyzer
from .claude_cli import ClaudeCliAnalyzer
from .codex import CodexAnalyzer
from .openai import OpenAIResponsesAnalyzer

Backend = Literal["openai", "anthropic", "ollama", "google", "codex", "claude_cli", "agy_cli", "openai_compat"]

_DEFAULT_MODEL: dict[str, str] = {
    "openai":        "gpt-5.5",
    "anthropic":     "claude-opus-4-8",
    "ollama":        "deepseek-r1:7b",
    "google":        "gemini-2.5-flash",
    "codex":         "",
    "claude_cli":    "",
    "agy_cli":       "",
    "openai_compat": "",
}

_DEFAULT_OLLAMA_URL = "http://localhost:11434/v1"
_GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai/"


def build_analyzer(
    backend: Backend = "openai",
    llm_model: str | None = None,
    openai_api_key: str | None = None,
    anthropic_api_key: str | None = None,
    ollama_base_url: str | None = None,
    google_api_key: str | None = None,
    base_url: str | None = None,
    api_key: str | None = None,
    timeout_seconds: int = 300,
    include_smells: bool = True,
    v2_detection: bool = False,
    v2_variants: tuple[str, ...] = (),
    claude_isolated: bool = False,
    claude_effort: str = "",
) -> LLMAnalyzer:
    if backend not in _DEFAULT_MODEL:
        raise ValueError(
            f"Backend desconhecido: {backend!r}. "
            "Use 'openai', 'anthropic', 'ollama', 'google', 'codex', 'claude_cli', 'agy_cli' ou 'openai_compat'."
        )
    model = llm_model or _DEFAULT_MODEL[backend]
    if backend == "openai":
        return OpenAIResponsesAnalyzer(
            api_key=openai_api_key,
            model=model,
            timeout_seconds=timeout_seconds,
            include_smells=include_smells,
            v2_detection=v2_detection, v2_variants=v2_variants,
        )
    if backend == "anthropic":
        return AnthropicAnalyzer(
            api_key=anthropic_api_key,
            model=model,
            timeout_seconds=timeout_seconds,
            include_smells=include_smells,
            v2_detection=v2_detection, v2_variants=v2_variants,
        )
    if backend == "ollama":
        resolved_ollama = ollama_base_url or base_url or os.environ.get("OLLAMA_BASE_URL") or _DEFAULT_OLLAMA_URL
        return ChatCompletionsAnalyzer(
            base_url=resolved_ollama,
            model=model,
            timeout_seconds=timeout_seconds,
            include_smells=include_smells,
            v2_detection=v2_detection, v2_variants=v2_variants,
        )
    if backend == "openai_compat":
        resolved_url = base_url or os.environ.get("LLM_BASE_URL")
        if not resolved_url:
            raise ValueError(
                "URL não configurada para 'openai_compat'. Passe --base-url ou defina LLM_BASE_URL "
                "(ex.: http://localhost:1234/v1, http://localhost:8000/v1 ou https://openrouter.ai/api/v1)."
            )
        if not model:
            raise ValueError("Informe --model ao usar --backend openai_compat.")
        resolved_key = api_key or os.environ.get("LLM_API_KEY") or "not-needed"
        return ChatCompletionsAnalyzer(
            base_url=resolved_url,
            model=model,
            api_key=resolved_key,
            timeout_seconds=timeout_seconds,
            include_smells=include_smells,
            v2_detection=v2_detection, v2_variants=v2_variants,
        )
    if backend == "google":
        return ChatCompletionsAnalyzer(
            base_url=_GEMINI_OPENAI_BASE_URL,
            model=model,
            api_key=google_api_key or "",
            timeout_seconds=timeout_seconds,
            request_delay=4.0,
            include_smells=include_smells,
            v2_detection=v2_detection, v2_variants=v2_variants,
        )
    if backend == "codex":
        return CodexAnalyzer(model=model, timeout_seconds=timeout_seconds, include_smells=include_smells, v2_detection=v2_detection, v2_variants=v2_variants)
    if backend == "claude_cli":
        return ClaudeCliAnalyzer(model=model, timeout_seconds=timeout_seconds, include_smells=include_smells,
                                 v2_detection=v2_detection, v2_variants=v2_variants, isolated=claude_isolated, effort=claude_effort)
    if backend == "agy_cli":
        return AgyCliAnalyzer(model=model, timeout_seconds=timeout_seconds, include_smells=include_smells,
                              v2_detection=v2_detection, v2_variants=v2_variants)
    raise AssertionError(f"unreachable: {backend!r} passed the _DEFAULT_MODEL membership check above")
