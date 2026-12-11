"""Who can reach a function: a caller inside the repository, or only the public API (plan item 4 and 8).

"Public" in Python (proposal of 28/11, a decision of Fernanda): when the module defines ``__all__``, the names it
lists; otherwise a name that does not start with ``_``. A method is public when its class and its own name are
(a dunder method such as ``__init__`` follows its class). Written with Claude Code on 07/12/2026.
"""

from __future__ import annotations

import ast

ACTIVE = "chamador_do_repositorio"
LATENT = "so_api_publica"
INTERNAL = "interno_sem_chamador"


def module_all(source: str) -> set[str] | None:
    """Names in a literal ``__all__`` of the module, or None when there is none (or it is not a literal)."""
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return None
    for node in tree.body:
        target = None
        if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "__all__" for t in node.targets):
            target = node.value
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name) and node.target.id == "__all__":
            target = node.value
        if isinstance(target, (ast.List, ast.Tuple)) and all(
                isinstance(e, ast.Constant) and isinstance(e.value, str) for e in target.elts):
            return {e.value for e in target.elts}
    return None


def _dunder(name: str) -> bool:
    return name.startswith("__") and name.endswith("__")


def is_public(qualname: str, exported: set[str] | None = None) -> bool:
    parts = qualname.split(".")
    if exported is not None:
        return parts[0] in exported and all(p == parts[0] or _dunder(p) or not p.startswith("_") for p in parts)
    return all(_dunder(p) or not p.startswith("_") for p in parts)


def exposure(qualname: str, callers: int, exported: set[str] | None = None) -> str:
    """Active: a caller in the repository reaches it. Latent: no caller here, but the public API does."""
    if callers:
        return ACTIVE
    return LATENT if is_public(qualname, exported) else INTERNAL
