"""Level B of the simplification ladder: cut the target down to what reaches the suspect expression.

The slice keeps the statement that holds the expression, every block around it (only the branch that
leads to it), the statements that set or change a name it needs, and every earlier return, raise,
break or continue with its guard, because those decide whether the expression is reached. What comes
after is dropped. A "safe" verdict on a slice is inconclusive: the dropped code may have mattered.

Known limit: a call ``f(xs)`` that changes ``xs`` inside ``f`` is not seen as a change of ``xs``;
only assignments and method calls on the name are.
"""

from __future__ import annotations

import ast
import copy
import textwrap
from collections.abc import Sequence
from dataclasses import dataclass

from .rejection_origin import find_function

_Function = ast.FunctionDef | ast.AsyncFunctionDef
_Compound = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.With, ast.AsyncWith, ast.Try)
_Exits = (ast.Return, ast.Raise, ast.Break, ast.Continue)
_END_PATH = "_esbmc_end_path"


@dataclass(frozen=True)
class SliceReport:
    kept: int
    dropped: int


def _walk_same_scope(node: ast.AST):
    stack = [node]
    while stack:
        current = stack.pop()
        yield current
        for child in ast.iter_child_nodes(current):
            if not isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
                stack.append(child)


def _root(node: ast.AST) -> str | None:
    while isinstance(node, (ast.Attribute, ast.Subscript, ast.Starred)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else None


def _reads(node: ast.AST) -> set[str]:
    names: set[str] = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load):
            names.add(n.id)
        elif isinstance(n, ast.AugAssign) and (root := _root(n.target)):
            names.add(root)
    return names


def _writes(node: ast.AST) -> set[str]:
    names: set[str] = set()
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            names.add(n.id)
        elif isinstance(n, (ast.Attribute, ast.Subscript)) and isinstance(n.ctx, (ast.Store, ast.Del)):
            if root := _root(n):
                names.add(root)
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute):
            if root := _root(n.func.value):
                names.add(root)
        elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(n.name)
        elif isinstance(n, (ast.Import, ast.ImportFrom)):
            names.update((a.asname or a.name.split(".")[0]) for a in n.names)
        elif isinstance(n, ast.ExceptHandler) and n.name:
            names.add(n.name)
    return names


def _has_exit(stmt: ast.stmt) -> bool:
    return any(isinstance(n, _Exits) for n in _walk_same_scope(stmt))


def _parts(stmt: ast.stmt) -> Sequence[tuple[object, list[ast.stmt]]]:
    """Child blocks of a compound statement, each with a key that says which part it is."""
    if isinstance(stmt, ast.Try):
        return ([("body", stmt.body)] + [(("handler", k), h.body) for k, h in enumerate(stmt.handlers)]
                + [("orelse", stmt.orelse), ("finalbody", stmt.finalbody)])
    if isinstance(stmt, _Compound):
        return [("body", stmt.body), ("orelse", getattr(stmt, "orelse", []))]
    return []


def _header_reads(stmt: ast.stmt) -> set[str]:
    if isinstance(stmt, (ast.If, ast.While)):
        return _reads(stmt.test)
    if isinstance(stmt, (ast.For, ast.AsyncFor)):
        return _reads(stmt.iter)
    if isinstance(stmt, (ast.With, ast.AsyncWith)):
        return set().union(*(_reads(item.context_expr) for item in stmt.items))
    return set()


def _chain(block: list[ast.stmt], contains) -> list[tuple[list[ast.stmt], int, object]]:
    """Path from the target body down to the innermost statement that holds the suspect."""
    for i, stmt in enumerate(block):
        if not contains(stmt):
            continue
        for key, sub in _parts(stmt):
            if any(contains(s) for s in sub):
                return [(block, i, key), *_chain(sub, contains)]
        return [(block, i, None)]
    return []


def _trim_siblings(stmt: ast.stmt, key: object) -> None:
    """Keep only the part of a compound statement that leads to the suspect (try keeps handlers and finally)."""
    if key is None:
        for _, sub in _parts(stmt):
            sub[:] = []
        if isinstance(stmt, _Compound):
            stmt.body = [ast.Pass()]
        return
    if isinstance(stmt, ast.Try):
        if key != "orelse":
            stmt.orelse = []
        return
    if key == "body":
        stmt.orelse = []  # type: ignore[attr-defined]
    else:
        stmt.body = [ast.Pass()]  # type: ignore[attr-defined]


def _suspect_keys(suspect: str) -> set[str]:
    """``ast.dump`` of the suspect: an expression, or a whole statement (then also its right-hand side)."""
    text = textwrap.dedent(suspect).strip()
    try:
        return {ast.dump(ast.parse(text, mode="eval").body)}
    except SyntaxError:
        pass
    try:
        body = ast.parse(text).body
    except SyntaxError:
        return set()
    if len(body) != 1:
        return set()
    stmt = body[0]
    keys = {ast.dump(stmt)}
    value = getattr(stmt, "value", None)
    if isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.AugAssign, ast.Expr, ast.Return)) and value is not None:
        keys.add(ast.dump(value))
    return keys


def slice_to_suspect(source: str, target: str, suspect: str) -> tuple[str, SliceReport] | None:
    """The program with the target cut down to the suspect (expression or statement), or None if either is not found."""
    tree = ast.parse(source)
    function = find_function(tree.body, target.split("."))
    if function is None:
        return None
    keys = _suspect_keys(suspect)
    if not keys:
        return None

    work = copy.deepcopy(function)
    original_count = len(work.body)

    def contains(stmt: ast.stmt) -> bool:
        return any(ast.dump(n) in keys for n in ast.walk(stmt) if isinstance(n, (ast.expr, ast.stmt)))

    chain = _chain(work.body, contains)
    if not chain:
        return None

    needed: set[str] = set()
    for block, i, part in chain:
        stmt = block[i]
        needed |= _header_reads(stmt)
        if part is None:
            needed |= _reads(stmt) if not isinstance(stmt, _Compound) else _header_reads(stmt)

    for block, i, part in reversed(chain):
        stmt = block[i]
        _trim_siblings(stmt, part) if isinstance(stmt, _Compound) else None
        kept: list[ast.stmt] = []
        for earlier in reversed(block[:i]):
            if _has_exit(earlier) or (_writes(earlier) & needed):
                kept.append(earlier)
                needed |= _reads(earlier)
        block[:] = [*reversed(kept), stmt]

    kept_count = len(work.body)
    if any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == _END_PATH for n in ast.walk(tree)):
        work.body.append(ast.Expr(ast.Call(ast.Name(_END_PATH, ast.Load()), [], [])))
    function.body = work.body
    return ast.unparse(ast.fix_missing_locations(tree)), SliceReport(kept_count, original_count - kept_count)
