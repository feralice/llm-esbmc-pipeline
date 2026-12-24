"""Idea B4, cheap form: does the confirmed failure depend on a value a stub invented?

Only the static check is done here (option 1 of B4 in docs/projeto/IDEIAS_EVOLUCAO.md). It looks at the
original function and asks whether the suspect expression uses the result of a call that the harness replaces
by a stub (a library call, or a method of an input). It does not run the real callee: ``real_rerun`` is
recorded as False so that nobody reads the mark as a proof either way.
"""

from __future__ import annotations

import ast
from dataclasses import dataclass

from .external_origin import _call_name, _is_stubbed
from .grounding import Grounded


@dataclass(frozen=True)
class RealCalleeCheck:
    checked: bool = False
    # Names of the stubbed calls whose result the suspect expression uses, sorted.
    stub_dependent: tuple[str, ...] = ()
    method: str = "static"
    real_rerun: bool = False

    def to_dict(self) -> dict:
        return {"checked": self.checked, "stub_dependent": list(self.stub_dependent), "method": self.method,
                "real_rerun": self.real_rerun}


def _squash(text: str) -> str:
    return "".join(text.split())


def _names(node: ast.AST) -> set[str]:
    return {n.id for n in ast.walk(node) if isinstance(n, ast.Name)}


def _stubbed_calls(node: ast.AST, grounded: Grounded, builtin: frozenset[str]) -> set[str]:
    return {name for n in ast.walk(node) if isinstance(n, ast.Call)
            if (name := _call_name(n)) and _is_stubbed(name, grounded, builtin)}


def stub_dependence(source: str, grounded: Grounded, builtin: frozenset[str] = frozenset()) -> tuple[str, ...]:
    """The stubbed calls whose result reaches the suspect expression, directly or through assignments."""
    function = next((n for n in ast.walk(ast.parse(source))
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                     and n.name == grounded.method_name), None)
    if function is None:
        return ()
    origin: dict[str, set[str]] = {}
    assignments = [n for n in ast.walk(function)
                   if isinstance(n, (ast.Assign, ast.AnnAssign, ast.AugAssign)) and n.value is not None]
    for _ in range(len(assignments) + 1):
        changed = False
        for node in assignments:
            value = node.value
            if value is None:
                continue
            reached = _stubbed_calls(value, grounded, builtin)
            for name in _names(value):
                reached |= origin.get(name, set())
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            for target in targets:
                for name in _names(target):
                    if not reached <= origin.get(name, set()):
                        origin.setdefault(name, set()).update(reached)
                        changed = True
        if not changed:
            break
    hypothesis = grounded.hypothesis
    suspect = _squash(hypothesis.suspect_expression)
    found: set[str] = set()
    for item in ast.walk(function):
        if not isinstance(item, (ast.expr, ast.stmt)) or isinstance(item, ast.FunctionDef):
            continue
        here = getattr(item, "lineno", None) == hypothesis.line or _squash(ast.unparse(item)) in suspect
        if not here or not suspect:
            continue
        found |= _stubbed_calls(item, grounded, builtin)
        for name in _names(item):
            found |= origin.get(name, set())
    return tuple(sorted(found))
