"""Fixed rule for the "0.5" step: copy a called function into the test program or turn it into a stub.

Adapted from the rule of BMC-Agent (`_should_inline_callee`, level 1; plan items 1 and 7), rewritten for Python.
A called function of the same file is copied only when it is small and simple:

- at most ``MAX_LINES`` lines, not counting blank lines and comments (30 is the limit of their code,
  not measured here);
- no loop: ``for``, ``while``, ``async for`` or a comprehension (ESBMC unrolls these too);
- no direct recursion;
- no ``*args`` or ``**kwargs`` in its parameters;
- no call of one of its own parameters (a function received as an argument).

Anything else becomes a stub. The rule only decides; the caller (not written yet) does the copy. A stub can
hide a real bug or invent one, so a step that uses it is valid only if the replay in CPython runs the real
called functions (plan, section 3.1). Written with Claude Code on 07/12/2026.
"""

from __future__ import annotations

import ast

MAX_LINES = 30

_LOOPS = (ast.For, ast.AsyncFor, ast.While, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)


def code_lines(source: str) -> int:
    """Lines of code of a function source: blank lines and comment-only lines are not counted."""
    return sum(1 for line in source.splitlines() if line.strip() and not line.strip().startswith("#"))


def reason_to_stub(function: ast.FunctionDef | ast.AsyncFunctionDef, source: str) -> str:
    """Why this function must be a stub, or "" when the rule lets it be copied. ``source`` is its own text."""
    if code_lines(source) > MAX_LINES:
        return f"more than {MAX_LINES} lines"
    args = function.args
    if args.vararg or args.kwarg:
        return "has *args or **kwargs"
    params = {a.arg for a in [*args.posonlyargs, *args.args, *args.kwonlyargs]}
    for node in ast.walk(function):
        if isinstance(node, _LOOPS):
            return "has a loop"
        if isinstance(node, ast.Call):
            callee = node.func
            if isinstance(callee, ast.Name) and callee.id == function.name:
                return "calls itself"
            if isinstance(callee, ast.Attribute) and isinstance(callee.value, ast.Name) \
                    and callee.value.id in {"self", "cls"} and callee.attr == function.name:
                return "calls itself"
            if isinstance(callee, ast.Name) and callee.id in params:
                return "calls a function received as an argument"
    return ""


def should_inline(function: ast.FunctionDef | ast.AsyncFunctionDef, source: str) -> bool:
    return not reason_to_stub(function, source)
