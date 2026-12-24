"""Variant A27: the detector first says what it needs to read, and the pipeline looks it up in the project.

One extra LLM call per function returns names only. The lookup is plain AST search over the project's own non-test
files, bounded in size, so the model never opens files, runs commands or reaches the network.
"""

from __future__ import annotations

import ast
import json
import re
import time
from collections.abc import Iterator
from dataclasses import dataclass, replace
from functools import lru_cache
from pathlib import Path

from ..models import CodeUnit, Finding
from ..scan.callgraph import python_files
from .prompts import build_user_prompt
from .telemetry import response_event

MAX_REQUESTS, MAX_USAGES = 6, 4
MAX_ITEM_CHARS, MAX_TOTAL_CHARS = 3_000, 12_000

REQUEST_SCHEMA = {
    "type": "object",
    "properties": {"requests": {"type": "array", "items": {
        "type": "object",
        "properties": {"name": {"type": "string"}, "what": {"type": "string", "enum": ["definition", "usages"]},
                       "why": {"type": "string"}},
        "required": ["name", "what", "why"], "additionalProperties": False}}},
    "required": ["requests"], "additionalProperties": False}

_FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


@dataclass(frozen=True)
class _Definition:
    file: Path
    qualname: str
    node: ast.AST


def project_root(sources: Path, unit: CodeUnit) -> Path | None:
    """``sources/<bug>`` for a dataset file ``<bug>.py`` or ``<bug>__p2.py``; ``sources`` itself when it is one project."""
    own = sources / re.sub(r"__p\d+$", "", unit.path.stem)
    if own.is_dir():
        return own
    return sources if any(sources.glob("*.py")) or any(sources.glob("*/__init__.py")) else None


@lru_cache(maxsize=4)
def _texts(root: Path) -> dict[Path, str]:
    return {path: path.read_text(encoding="utf-8", errors="replace") for path in python_files(root)}


@lru_cache(maxsize=256)
def _tree(path: Path, text: str) -> ast.Module | None:
    try:
        return ast.parse(text)
    except (SyntaxError, ValueError, RecursionError):  # Python 2 files of older projects
        return None


def _definitions(node: ast.AST, scope: tuple[str, ...] = ()) -> Iterator[tuple[str, ast.AST]]:
    for child in ast.iter_child_nodes(node):
        if isinstance(child, (*_FUNCTIONS, ast.ClassDef)):
            yield ".".join((*scope, child.name)), child
            yield from _definitions(child, (*scope, child.name))
        elif isinstance(child, (ast.Assign, ast.AnnAssign)) and not isinstance(node, _FUNCTIONS):
            for target in child.targets if isinstance(child, ast.Assign) else [child.target]:
                if isinstance(target, ast.Name):
                    yield ".".join((*scope, target.id)), child
        elif isinstance(child, (ast.If, ast.Try)):
            yield from _definitions(child, scope)


def _files_with(root: Path, name: str) -> Iterator[tuple[Path, str, ast.Module]]:
    word = re.compile(rf"\b{re.escape(name)}\b")
    for path, text in _texts(root).items():
        if word.search(text) and (tree := _tree(path, text)) is not None:
            yield path, text, tree


def _home(root: Path, unit: CodeUnit) -> _Definition | None:
    """Where the unit lives in the project: same qualified name, and the same code when more than one has it."""
    found = [_Definition(path, name, node) for path, _, tree in _files_with(root, unit.name)
             for name, node in _definitions(tree) if name == unit.qualname and isinstance(node, _FUNCTIONS)]
    body = _body(unit.source)
    return next((d for d in found if body and _dump(d.node) == body), found[0] if len(found) == 1 else None)


def _dump(node: ast.AST) -> str:
    """The function's code without its decorators, which a unit keeps apart from its source."""
    return "".join(ast.dump(part) for part in (node.args, *node.body)) if isinstance(node, _FUNCTIONS) else ""


def _body(source: str) -> str:
    try:  # some methods keep their indentation, so they are parsed inside a block
        node = ast.parse(f"if 1:\n{source}" if source[:1].isspace() else source).body[0]
    except (SyntaxError, ValueError, IndexError):
        return ""
    return _dump(node.body[0] if isinstance(node, ast.If) else node)


def _find(root: Path, name: str, home: _Definition | None) -> list[_Definition]:
    """Definitions of ``name``; the unit's own class and file come first, then the shortest path."""
    parts = [p for p in name.split(".") if p not in ("self", "cls")]
    if not parts or not all(p.isidentifier() for p in parts):
        return []
    found = [_Definition(path, qualname, node) for path, _, tree in _files_with(root, parts[-1])
             for qualname, node in _definitions(tree) if qualname.split(".")[-1] == parts[-1]]
    exact = [d for d in found if len(parts) > 1 and d.qualname.split(".")[-len(parts):] == parts]
    found = [d for d in exact or found if home is None or (d.file, d.qualname) != (home.file, home.qualname)]
    owner = home.qualname.rpartition(".")[0] if home else ""

    def rank(d: _Definition) -> tuple:
        same_file = home is not None and d.file == home.file
        return (not (same_file and owner != "" and d.qualname.rpartition(".")[0] == owner), not same_file,
                len(d.file.parts), str(d.file), d.node.lineno)  # type: ignore[attr-defined]
    return sorted(found, key=rank)


def _class_text(text: str, node: ast.ClassDef) -> str:
    """A class too long to show: its header, docstring, attributes and method signatures."""
    out = [f"class {node.name}({', '.join(ast.unparse(b) for b in node.bases)}):"]
    if doc := ast.get_docstring(node):
        out.append(f'    """{doc[:600]}"""')
    for child in node.body:
        if isinstance(child, _FUNCTIONS):
            out.append(f"    def {child.name}({ast.unparse(child.args)}): ...")
            if child.name == "__init__":
                out += [f"        {ast.unparse(n)[:160]}" for n in ast.walk(child) if isinstance(n, (ast.Assign, ast.AnnAssign))
                        and ast.unparse(n).startswith("self.")]
        elif isinstance(child, (ast.Assign, ast.AnnAssign)):
            out.append(f"    {ast.unparse(child)[:160]}")
    return "\n".join(out)


def _definition_text(root: Path, d: _Definition) -> str:
    text = _texts(root)[d.file]
    source = ast.get_source_segment(text, d.node, padded=True) or ""
    if isinstance(d.node, ast.ClassDef) and len(source) > MAX_ITEM_CHARS:
        source = _class_text(text, d.node)
    if len(source) > MAX_ITEM_CHARS:
        source = source[:MAX_ITEM_CHARS] + "\n# [TRUNCATED]"
    return f"# {d.file.relative_to(root)}: {d.qualname}\n{source}"


def _usages_text(root: Path, name: str, home: _Definition | None) -> str:
    """Up to ``MAX_USAGES`` places that read or call ``name``, with the lines around, the unit's own file first."""
    last = name.split(".")[-1]
    sites = []
    for path, text, tree in _files_with(root, last):
        inside = range(home.node.lineno, (home.node.end_lineno or 0) + 1) if (  # type: ignore[attr-defined]
            home and home.file == path) else range(0)
        lines = {n.lineno for n in ast.walk(tree) if (isinstance(n, ast.Name) and n.id == last)
                 or (isinstance(n, ast.Attribute) and n.attr == last)}
        shown = 0
        for line in sorted(lines - set(inside)):
            if line > shown:  # the block of the previous site already shows the next few lines
                sites.append((not inside, len(path.parts), str(path), line, text))
                shown = line + 3
    blocks = []
    for _, _, path_name, line, text in sorted(sites)[:MAX_USAGES]:
        rows = text.splitlines()[max(0, line - 6):line + 4]
        blocks.append(f"# {Path(path_name).relative_to(root)}:{line}\n" + "\n".join(r[:200] for r in rows))
    return "\n...\n".join(blocks)


def look_up(root: Path, unit: CodeUnit, requests: list[dict], *, rename: bool = True) -> str:
    """The text of what was asked for, in the order asked, within the size limits."""
    home, parts, used, seen = _home(root, unit), [], 0, set()
    for request in requests[:MAX_REQUESTS]:
        name, what = str(request.get("name", "")).strip().rstrip("()"), request.get("what")
        name = unit.qualname if name.split(".")[-1] == "target_function" else name
        if (name, what) in seen:
            continue
        seen.add((name, what))
        if what == "usages":
            text = _usages_text(root, name, home) if name else ""
        else:
            text = "\n\n".join(_definition_text(root, d) for d in _find(root, name, home)[:2])
        text = text or "(not found in the project)"
        if used + len(text) > MAX_TOTAL_CHARS:
            continue
        used += len(text)
        parts.append(f"### {what} of {name}\n{text}")
    joined = "\n\n".join(parts)
    return re.sub(rf"\b{re.escape(unit.name)}\b", "target_function", joined) if rename else joined


def with_requested_context(ask, unit: CodeUnit, sources: Path, prompt: tuple[str, str], *,
                           rename: bool = True) -> tuple[CodeUnit, list[dict]]:
    """The unit carrying what the model asked to read, and the requests. ``ask(system, user, schema)`` calls the LLM."""
    root = project_root(sources, unit)
    if root is None:
        raise ValueError(f"projeto de {unit.path.name} não encontrado em {sources}")
    requests = ask(*prompt, REQUEST_SCHEMA)["requests"][:MAX_REQUESTS]
    return replace(unit, requested_context=look_up(root, unit, requests, rename=rename)), requests


class ContextRequestingAnalyzer:
    """Asks the model what to read, looks it up, and only then runs the detection. Other attributes are the inner's."""

    def __init__(self, inner, backend: str, sources: Path, log: Path) -> None:
        if not hasattr(inner, "_run_cli"):
            raise ValueError("a variante A27 só existe nos backends claude_cli, agy_cli e codex")
        self._inner, self._backend, self._sources, self._log = inner, backend, sources, log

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
        variants = tuple(self._inner.v2_variants)
        # The first call reads what the second one reads, minus the block it is asking for.
        user = build_user_prompt(unit, include_smells=False, v2_variants=variants)
        enriched, requests = with_requested_context(self._ask, unit, self._sources, (request_prompt(), user),
                                                    rename="A17" not in variants)
        with self._log.open("a", encoding="utf-8") as log:
            log.write(json.dumps({"file": unit.path.name, "function": unit.qualname, "requests": requests,
                                  "context": enriched.requested_context}, ensure_ascii=False) + "\n")
        return self._inner.analyze(enriched)

    def __getattr__(self, name: str):
        return getattr(self._inner, name)


def request_prompt() -> str:
    return (Path(__file__).resolve().parents[1] / "prompts/v2_variants/A27_pedido.txt").read_text(encoding="utf-8")
