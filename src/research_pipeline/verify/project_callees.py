"""Bring the real code of small project functions the target imports into its module, instead of a stub.

A stub answers with any value, so a property about the result of ``replace_argument(...)`` says nothing about the code.
When the project is at hand, ``from pkg.utils import helper`` is replaced by the ``def`` itself, added at the end of the
module (the lines above it keep their numbers). Anything that is not clearly the same behaviour stays an import: a function
found in more than one file, decorated, async, a generator, long, or that needs a name that cannot come along.
"""

from __future__ import annotations

import ast
import builtins
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from .inline_rule import code_lines

MAX_LINES = 40
MAX_DEFINITIONS = 6
_STDLIB = frozenset({"re", "math", "string", "itertools", "functools", "collections", "operator", "copy", "datetime"})
_BUILTINS = frozenset(dir(builtins))


@dataclass
class _Bundle:
    """What one imported function needs: the texts to append, by name, in the order they are found."""
    imports: dict[str, str] = field(default_factory=dict)
    values: dict[str, str] = field(default_factory=dict)
    functions: dict[str, str] = field(default_factory=dict)

    def merged(self, other: _Bundle) -> _Bundle:
        return _Bundle({**self.imports, **other.imports}, {**self.values, **other.values},
                       {**self.functions, **other.functions})

    def texts(self) -> dict[str, str]:
        return {**self.imports, **self.values, **self.functions}


@lru_cache(maxsize=4)
def _python_files(root: Path) -> tuple[Path, ...]:
    return tuple(sorted(p for p in root.rglob("*.py") if p.is_file()))


@lru_cache(maxsize=256)
def _parsed(path: Path) -> tuple[str, ast.Module] | None:
    try:
        text = path.read_text(encoding="utf-8")
        return text, ast.parse(text)
    except (SyntaxError, UnicodeDecodeError, ValueError):
        return None


def _modules(root: Path, dotted: str) -> list[Path]:
    """The project files a module name can mean: ``thefuck.utils`` is any ``.../thefuck/utils.py``."""
    parts = tuple(dotted.split("."))
    found = []
    for path in _python_files(root):
        relative = path.relative_to(root).with_suffix("").parts
        if relative[-1] == "__init__":
            relative = relative[:-1]
        if relative[-len(parts):] == parts:
            found.append(path)
    return found


def _bindings(tree: ast.Module) -> dict[str, list[ast.stmt]]:
    """Every module-level statement that binds each name, also inside ``if`` and ``try``."""
    bound: dict[str, list[ast.stmt]] = {}

    def visit(body: list[ast.stmt]) -> None:
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                bound.setdefault(node.name, []).append(node)
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                for alias in node.names:
                    bound.setdefault(alias.asname or alias.name.split(".")[0], []).append(node)
            else:
                for inner in ast.walk(node):
                    if isinstance(inner, ast.Name) and isinstance(inner.ctx, (ast.Store, ast.Del)):
                        bound.setdefault(inner.id, []).append(node)
                for name in ("body", "orelse", "finalbody"):
                    visit([n for n in getattr(node, name, []) if isinstance(n, ast.stmt)])
                for handler in getattr(node, "handlers", []):
                    visit(handler.body)

    visit(tree.body)
    return bound


def _free_names(function: ast.FunctionDef) -> set[str] | None:
    """Global names the function reads; None when a nested scope or ``global`` makes that hard to tell."""
    if any(isinstance(n, (ast.Global, ast.Nonlocal, ast.ClassDef, ast.Yield, ast.YieldFrom, ast.Await, ast.Import,
                          ast.ImportFrom)) or (isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n is not function)
           for n in ast.walk(function)):
        return None
    local = {a.arg for n in ast.walk(function) if isinstance(n, ast.arguments)
             for a in [*n.posonlyargs, *n.args, *n.kwonlyargs, *filter(None, (n.vararg, n.kwarg))]}
    names = {n.id for n in ast.walk(function) if isinstance(n, ast.Name)}
    local |= {n.id for n in ast.walk(function) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)}
    local |= {n.name for n in ast.walk(function) if isinstance(n, ast.ExceptHandler) and n.name}
    return names - local


def _is_constant(node: ast.expr) -> bool:
    return all(isinstance(n, (ast.Constant, ast.Tuple, ast.List, ast.Dict, ast.Set, ast.UnaryOp, ast.USub, ast.Load))
               for n in ast.walk(node))


def _collect(name: str, text: str, tree: ast.Module, seen: frozenset[str] = frozenset()) -> _Bundle | None:
    """The definition of module-level ``name`` and all it needs, or None when some part cannot come along."""
    if name in seen:
        return _Bundle()
    if len(seen) >= MAX_DEFINITIONS:
        return None
    places = _bindings(tree).get(name, [])
    if len(places) != 1 or places[0] not in tree.body:
        return None
    node = places[0]
    if isinstance(node, ast.Import):
        alias = next(a for a in node.names if (a.asname or a.name.split(".")[0]) == name)
        return _Bundle(imports={name: ast.unparse(ast.Import([alias]))}) if alias.name in _STDLIB else None
    if isinstance(node, ast.ImportFrom):
        alias = next(a for a in node.names if (a.asname or a.name) == name)
        known = not node.level and node.module in _STDLIB
        return _Bundle(imports={name: ast.unparse(ast.ImportFrom(node.module, [alias], 0))}) if known else None
    if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
        return _Bundle(values={name: ast.unparse(node)}) if _is_constant(node.value) else None
    if not isinstance(node, ast.FunctionDef) or node.decorator_list:
        return None
    body = ast.get_source_segment(text, node) or ""
    names = _free_names(node)
    if names is None or not body or code_lines(body) > MAX_LINES:
        return None
    bundle = _Bundle(functions={name: body})
    for needed in sorted(names):
        if needed in _BUILTINS and needed not in _bindings(tree):
            continue
        part = _collect(needed, text, tree, seen | {name})
        if part is None:
            return None
        bundle = bundle.merged(part)
    return bundle


def _find(root: Path, module: str, name: str) -> _Bundle | None:
    """The function when exactly one project file under that module name defines it."""
    parsed = [found for path in _modules(root, module) if (found := _parsed(path)) is not None]
    defining = [(text, tree) for text, tree in parsed
                if any(isinstance(n, ast.FunctionDef) and n.name == name for n in tree.body)]
    return _collect(name, *defining[0]) if len(defining) == 1 else None


def _used_while_loading(tree: ast.Module) -> set[str]:
    """Names read when the module is loaded, before a definition at its end exists."""
    used: set[str] = set()

    def visit(node: ast.AST) -> None:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)):
            for part in [*getattr(node, "decorator_list", []), node.args, *filter(None, [getattr(node, "returns", None)])]:
                visit(part)
            return
        if isinstance(node, ast.Name):
            used.add(node.id)
        for child in ast.iter_child_nodes(node):
            visit(child)

    visit(tree)
    return used


def _without(node: ast.ImportFrom, names: set[str], lines: list[str]) -> bool:
    """Drop ``names`` from the import, keeping the number of lines; False when something else shares its lines."""
    first, last = node.lineno - 1, (node.end_lineno or node.lineno) - 1
    if lines[first][:node.col_offset].strip() or lines[last].encode()[node.end_col_offset:].decode().split("#")[0].strip():
        return False
    kept = [a for a in node.names if (a.asname or a.name) not in names]
    text = ast.unparse(ast.ImportFrom(node.module, kept, node.level)) if kept else ""
    lines[first:last + 1] = [text, *[""] * (last - first)]
    return True


def inline_project_callees(source: str, root: Path | None) -> tuple[str, tuple[str, ...]]:
    """``source`` with the imported project functions it can hold as real code, and their names."""
    if root is None or not root.is_dir():
        return source, ()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return source, ()
    bound = _bindings(tree)
    loading = _used_while_loading(tree)
    lines = source.splitlines()
    added: dict[str, str] = {}
    brought: list[str] = []
    for node in tree.body:
        if not isinstance(node, ast.ImportFrom) or not node.module or node.module == "__future__":
            continue
        chosen: dict[str, _Bundle] = {}
        for alias in node.names:
            name = alias.name
            if name == "*" or alias.asname not in (None, name) or name in loading or len(bound[name]) != 1:
                continue
            bundle = _find(root, node.module, name)
            # A name the target already binds would change meaning, unless it is the same standard import.
            if bundle is None or any(added.get(n, t) != t or (n != name and n in bound and not _same_import(bound[n], t))
                                     for n, t in bundle.texts().items()):
                continue
            chosen[name] = bundle
        if chosen and _without(node, set(chosen), lines):
            for name, bundle in chosen.items():
                brought.append(name)
                added.update({n: t for n, t in bundle.texts().items() if n == name or n not in bound})
    if not brought:
        return source, ()
    result = "\n".join([*lines, "", "", "\n\n\n".join(added.values())]) + "\n"
    try:
        ast.parse(result)
    except SyntaxError:
        return source, ()
    return result, tuple(brought)


def project_folder(sources: Path, file_name: str) -> Path:
    """``sources/<bug>`` for ``<bug>.py`` or ``<bug>__p2.py``; ``sources`` itself when it is one project."""
    own = sources / re.sub(r"__p\d+$", "", Path(file_name).stem)
    return own if own.is_dir() else sources


def _same_import(places: list[ast.stmt], text: str) -> bool:
    if len(places) != 1 or not isinstance(places[0], (ast.Import, ast.ImportFrom)):
        return False
    wanted = ast.parse(text).body[0]
    node = places[0]
    if type(node) is not type(wanted) or getattr(node, "module", None) != getattr(wanted, "module", None):
        return False
    alias = wanted.names[0]  # type: ignore[attr-defined]
    return any((a.name, a.asname) == (alias.name, alias.asname) for a in node.names)
