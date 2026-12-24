"""What ``codex exec --json`` says it did besides answering."""

from __future__ import annotations

import json

_TOOLS = {"command_execution", "file_change", "mcp_tool_call", "web_search"}


def refuse_tool_use(stdout: str) -> None:
    """An answer after a tool call may have read the repository, where the fixed version of a benchmark bug is."""
    used = set()
    for line in stdout.splitlines():
        try:
            event = json.loads(line)
        except json.JSONDecodeError:
            continue
        item = event.get("item") if isinstance(event, dict) else None
        if isinstance(item, dict) and item.get("type") in _TOOLS:
            used.add(item["type"])
    if used:
        raise RuntimeError(f"codex exec: resposta descartada, o agente tentou usar {sorted(used)}")
