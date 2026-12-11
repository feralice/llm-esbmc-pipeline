"""Did the code that builds the test program narrow an input before the target runs?

Adapted from the "input range" check of Evident (Li et al., arXiv:2606.15122, section 4.3.1), written for
Python. In Evident the language model must start every numeric input with a value over the whole type, and a
check on the typed AST rejects a constant, a range or a guard placed before the entry. Here the driver
``_esbmc_main`` builds the inputs and calls the target. A "safe" verdict means little if the driver fixed an
input to a constant, assumed something about it, or returned early on some values: ESBMC never saw the
values that were cut out.

``narrowings`` only reports. It does not say that a narrowing is wrong: a caller guard that the pipeline
adds on purpose (``caller_facts``) shows up here too, and the reader decides. Three kinds:

- ``constante``: an input that goes to the target is assigned a constant other than ``None``;
- ``assume``: ``__ESBMC_assume`` over an input that goes to the target;
- ``saida_antecipada``: an ``if`` on such an input whose body returns or raises, before the target call.

Not covered (as in Evident): constraints between two inputs that depend on data, and narrowing done inside
the stubs or inside the copied functions. Written with Claude Code on 09/12/2026; not yet measured.
"""

from __future__ import annotations

import ast
from typing import NamedTuple

DRIVER = "_esbmc_main"
NARROWING_KINDS = ("constante", "assume", "saida_antecipada")
_ASSUME = "__ESBMC_assume"


class Narrowing(NamedTuple):
    kind: str
    name: str
    text: str
    line: int


def _driver(tree: ast.Module) -> ast.FunctionDef | None:
    return next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == DRIVER), None)


def _call_name(call: ast.Call) -> str:
    func = call.func
    return func.id if isinstance(func, ast.Name) else func.attr if isinstance(func, ast.Attribute) else ""


def _names(node: ast.AST) -> list[str]:
    seen: list[str] = []
    for n in ast.walk(node):
        if isinstance(n, ast.Name) and n.id not in seen:
            seen.append(n.id)
    return seen


def _is_helper(name: str) -> bool:
    return name == _ASSUME or name.startswith("nondet_") or name.startswith("__ESBMC")


def _target_index(body: list[ast.stmt], target: str | None) -> int | None:
    """Index of the statement that calls the target. Without a name: the first bare call that is not a helper."""
    for i, stmt in enumerate(body):
        value = stmt.value if isinstance(stmt, (ast.Expr, ast.Assign, ast.AnnAssign, ast.Return)) else None
        if not isinstance(value, ast.Call):
            continue
        name = _call_name(value)
        if target is not None and name == target.split(".")[-1]:
            return i
        if target is None and isinstance(stmt, ast.Expr) and not _is_helper(name):
            return i
    return None


def _exits(body: list[ast.stmt]) -> bool:
    return any(isinstance(n, (ast.Return, ast.Raise)) for stmt in body for n in ast.walk(stmt))


def narrowings(source: str, target: str | None = None) -> list[Narrowing]:
    """Narrowings of the inputs that reach the target call in ``_esbmc_main``; ``[]`` when there is no driver."""
    driver = _driver(ast.parse(source))
    if driver is None:
        return []
    index = _target_index(driver.body, target)
    if index is None:
        return []
    call = driver.body[index].value  # type: ignore[union-attr]
    relevant = _names(call)
    found: list[Narrowing] = []
    for stmt in driver.body[:index]:
        if isinstance(stmt, (ast.Assign, ast.AnnAssign)) and isinstance(stmt.value, ast.Constant) \
                and stmt.value.value is not None:
            targets = [stmt.target] if isinstance(stmt, ast.AnnAssign) else stmt.targets
            for t in targets:
                if isinstance(t, ast.Name) and t.id in relevant:
                    found.append(Narrowing("constante", t.id, ast.unparse(stmt), stmt.lineno))
        elif isinstance(stmt, ast.Expr) and isinstance(stmt.value, ast.Call) and _call_name(stmt.value) == _ASSUME:
            hit = [n for n in _names(stmt.value) if n in relevant]
            if hit:
                found.append(Narrowing("assume", hit[0], ast.unparse(stmt.value.args[0]), stmt.lineno))
        elif isinstance(stmt, ast.If) and _exits(stmt.body):
            hit = [n for n in _names(stmt.test) if n in relevant]
            if hit:
                found.append(Narrowing("saida_antecipada", hit[0], ast.unparse(stmt.test), stmt.lineno))
    return found
