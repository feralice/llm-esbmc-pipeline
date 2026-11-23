"""GitHub issues and pull requests, open or closed, that already mention a function the scan reports."""

from __future__ import annotations

import json
import re
import subprocess
from collections.abc import Callable
from pathlib import Path

_GITHUB_REMOTE = re.compile(r"github\.com[:/]+([^/\s]+)/([^/\s]+?)(?:\.git)?/?$")
_PER_QUERY = 5


def github_repository(root: Path, run: Callable = subprocess.run) -> str | None:
    """``owner/name`` of the checkout's ``origin`` when it is on GitHub."""
    try:
        done = run(["git", "-C", str(root), "remote", "get-url", "origin"], capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    match = _GITHUB_REMOTE.search(done.stdout.strip()) if done.returncode == 0 else None
    return _upstream(f"{match.group(1)}/{match.group(2)}", run) if match else None


def _upstream(repository: str, run: Callable) -> str:
    """A fork has no issues or pull requests of its own, so a search there always looks clean: use its parent."""
    try:
        done = run(["gh", "repo", "view", repository, "--json", "isFork,parent"], capture_output=True, text=True,
                   timeout=60)
        info = json.loads(done.stdout) if done.returncode == 0 else {}
        parent = info.get("parent") or {}
        if info.get("isFork") and parent.get("name") and (parent.get("owner") or {}).get("login"):
            return f"{parent['owner']['login']}/{parent['name']}"
    except (OSError, subprocess.SubprocessError, ValueError, AttributeError):
        pass
    return repository


def find_remote_duplicates(repository: str, function: str, run: Callable = subprocess.run) -> dict:
    """``{"checked": bool, "items": [...]}``: ``checked`` is False when ``gh`` could not answer, so a failed search is
    never read as "no duplicate"."""
    name = function.rsplit(".", 1)[-1]
    items: list[dict] = []
    for kind in ("issues", "prs"):
        for state in ("open", "closed"):
            command = ["gh", "search", kind, name, "--repo", repository, "--state", state,
                       "--limit", str(_PER_QUERY), "--json", "number,title,state,url"]
            try:
                done = run(command, capture_output=True, text=True, timeout=60)
                rows = json.loads(done.stdout) if done.returncode == 0 else None
            except (OSError, subprocess.SubprocessError, ValueError):
                rows = None
            if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
                return {"checked": False, "items": []}
            items += [{"kind": "pr" if kind == "prs" else "issue", **row} for row in rows]
    return {"checked": True, "items": items}
