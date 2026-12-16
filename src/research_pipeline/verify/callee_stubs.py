"""Level A of the simplification ladder: every real function the target calls becomes a stub.

A stub returns a nondet value of the declared return type, so ESBMC no longer has to convert the
callee's body. Only the target body stays intact. A callee without a return annotation is not given
an invented type: it stays as it is and is reported, so the caller can count it as "needs a type".
The result of a "safe" run on such a program is inconclusive: the stub hides what the callee does.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass

from .rejection_origin import is_generated
from .render import _Declarer
from .spec import parse_type

_Function = ast.FunctionDef | ast.AsyncFunctionDef


@dataclass(frozen=True)
class CalleeReport:
    stubbed: tuple[str, ...] = ()
    no_return_type: tuple[str, ...] = ()
    unsupported_type: tuple[str, ...] = ()


def _return_text(node: _Function) -> str | None:
    returns = node.returns
    if returns is None:
        return None
    if isinstance(returns, ast.Constant) and isinstance(returns.value, str):
        return returns.value
    return ast.unparse(returns)


def _is_generator(node: _Function) -> bool:
    stack: list[ast.AST] = list(node.body)
    while stack:
        current = stack.pop()
        if isinstance(current, (ast.Yield, ast.YieldFrom)):
            return True
        if not isinstance(current, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)):
            stack.extend(ast.iter_child_nodes(current))
    return False


def _stub_body(type_text: str) -> list[ast.stmt]:
    lines = _Declarer().declare("_stub_value", type_text, "") + ["return _stub_value"]
    return ast.parse("\n".join(lines)).body


def _visit(body: list[ast.stmt], prefix: str, target: str, stubbed: list[str], no_type: list[str],
           unsupported: list[str]) -> None:
    for stmt in body:
        if isinstance(stmt, ast.ClassDef):
            if not is_generated(stmt):
                _visit(stmt.body, f"{prefix}{stmt.name}.", target, stubbed, no_type, unsupported)
            continue
        if not isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        name = f"{prefix}{stmt.name}"
        if name == target or stmt.name == "__init__" or is_generated(stmt):
            continue
        text = _return_text(stmt)
        if text is None:
            no_type.append(name)
        elif text == "None":
            stmt.body = [ast.Pass()]
            stubbed.append(name)
        elif parse_type(text) is None or _is_generator(stmt):
            unsupported.append(name)
        else:
            stmt.body = _stub_body(text)
            stubbed.append(name)


def stub_callees(source: str, target: str) -> tuple[str, CalleeReport]:
    """The program with each real function except ``target`` replaced by a typed stub, and what was skipped."""
    tree = ast.parse(source)
    stubbed: list[str] = []
    no_type: list[str] = []
    unsupported: list[str] = []
    _visit(tree.body, "", target, stubbed, no_type, unsupported)
    out = ast.unparse(ast.fix_missing_locations(tree))
    return out, CalleeReport(tuple(stubbed), tuple(no_type), tuple(unsupported))
