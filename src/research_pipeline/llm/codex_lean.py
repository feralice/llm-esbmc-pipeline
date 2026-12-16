"""Lean ``codex exec`` calls, for scans that must spend little.

Measured on 15/12/2026 (codex-cli 0.177.0): an empty call cost about 15 thousand input tokens, almost all of it
Codex's own context (its agent instructions, skills list, multi-agent role, tool schemas and the AGENTS.md of the
working folder); the pipeline's own prompt is about 2.4 thousand. With these options the fixed part drops to about
6.3 thousand. The answer is the same kind of text, but the model no longer sees Codex's agent instructions, so a
run with them is a different configuration from one without: the choice is recorded with the run.

Off unless ``LLM_ESBMC_CODEX_LEAN=1`` (``--codex-lean``).
"""

from __future__ import annotations

import os
import tempfile
from pathlib import Path

ENV = "LLM_ESBMC_CODEX_LEAN"
INSTRUCTIONS = ("You answer the request in the prompt directly, in text only. Do not run commands, read files or "
                "use tools: everything you need is in the prompt.")
# Tools and context the pipeline never uses in a one-shot answer. code_mode_host stays: disabling it makes the CLI
# emit an error item on every call.
_DISABLED = ("multi_agent", "plugins", "apps", "shell_tool", "unified_exec", "browser_use", "image_generation",
             "view_image", "tool_suggest")


def enabled(env: dict | None = None) -> bool:
    return (os.environ if env is None else env).get(ENV) == "1"


def _folder() -> Path:
    """An empty folder of our own: no AGENTS.md and no git repository for Codex to read."""
    folder = Path(tempfile.gettempdir()) / f"llm_esbmc_codex_lean_{os.getuid() if hasattr(os, 'getuid') else 0}"
    folder.mkdir(exist_ok=True)
    instructions = folder / "instructions.txt"
    if not instructions.exists() or instructions.read_text(encoding="utf-8") != INSTRUCTIONS:
        instructions.write_text(INSTRUCTIONS, encoding="utf-8")
    return folder


def lean_args(env: dict | None = None) -> list[str]:
    """Options to put right after ``codex exec``; empty when lean mode is off."""
    if not enabled(env):
        return []
    folder = _folder()
    args = ["--ephemeral", "--skip-git-repo-check", "-C", str(folder),
            "-c", f'model_instructions_file="{folder / "instructions.txt"}"', "-c", "skills.include_instructions=false"]
    for feature in _DISABLED:
        args += ["--disable", feature]
    return args
