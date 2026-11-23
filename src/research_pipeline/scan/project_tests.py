"""Where a project's own tests mention a function the scan reports: a test that asserts the reported behaviour
means the behaviour is intended, so the finding is read against it before anything is reported."""

from __future__ import annotations

import re
from pathlib import Path

from .callgraph import SKIP_DIRS, _is_test_path

_MAX_HITS = 3
_MIN_NAME = 4


def project_test_files(root: Path) -> list[Path]:
    found = []
    for path in sorted(Path(root).rglob("*.py")):
        parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS or part.endswith(".egg-info") for part in parts[:-1]):
            continue
        if _is_test_path(parts):
            found.append(path)
    return found


def find_test_mentions(root: Path, function: str, files: list[Path] | None = None) -> list[dict]:
    """Up to three ``{"file", "line", "text"}`` where a test file names the function; dunder and very short names
    match too much to be evidence, so they return nothing."""
    name = function.rsplit(".", 1)[-1]
    if len(name) < _MIN_NAME or (name.startswith("__") and name.endswith("__")):
        return []
    pattern = re.compile(rf"\b{re.escape(name)}\b")
    hits: list[dict] = []
    for path in project_test_files(root) if files is None else files:
        try:
            lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for number, line in enumerate(lines, 1):
            if pattern.search(line):
                hits.append({"file": str(path.relative_to(root)), "line": number, "text": line.strip()[:110]})
                if len(hits) == _MAX_HITS:
                    return hits
    return hits
