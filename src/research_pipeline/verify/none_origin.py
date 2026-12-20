"""Idea B28, marking form: does the confirmed failure come from a None the harness invented?

The harness may declare an input ``Optional`` and choose ``None`` with no sign in the code that the value can be
None (boto3, 15 and 17/12/2026: ``self = None``, ``self.meta = None``, ``subresources = None``). Such a CONFIRMED
becomes INVENTED_NONE, a lead like DEPENDS_ON_LIBRARY: still listed, never counted as a bug of the project.

Static and conservative. The value that was None is read from the CPython message, and only an input the harness
sets is judged: ``self``, a parameter, or an attribute chain on them. A local variable is never marked, because
the code itself may produce its None. Evidence that the value can be None, searched in the whole module: a None
default or an Optional/None annotation of the parameter, ``x is None`` / ``x is not None`` / ``x == None`` /
``x != None``, an assignment ``x = None`` or an annotation of ``x`` with Optional/None.
"""

from __future__ import annotations

import ast
import re
from dataclasses import dataclass

from .grounding import Grounded

# CPython messages of an operation on None, and the kind of node whose operand was None.
_ATTRIBUTE = re.compile(r"'NoneType' object has no attribute '(\w+)'")
_ITERABLE = re.compile(r"'NoneType' object is not iterable")
_SUBSCRIPT = re.compile(r"'NoneType' object is not subscriptable")
_LEN = re.compile(r"object of type 'NoneType' has no len\(\)")
_CONTAINER = re.compile(r"argument of type 'NoneType' is not (a container or )?iterable")


@dataclass(frozen=True)
class NoneOrigin:
    checked: bool = False
    # The inputs that were None with no evidence in the code that they can be, sorted.
    invented: tuple[str, ...] = ()
    method: str = "static"

    def to_dict(self) -> dict:
        return {"checked": self.checked, "invented": list(self.invented), "method": self.method}


def _squash(text: str) -> str:
    return "".join(re.sub(r"\bnull\b", "None", text).split())


def _function(tree: ast.AST, name: str, line: int) -> ast.FunctionDef | ast.AsyncFunctionDef | None:
    found = [n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)) and n.name == name]
    for node in found:
        if line and node.lineno <= line <= (node.end_lineno or node.lineno):
            return node
    return found[0] if found else None


def _receivers(function: ast.AST, message: str, suspect: str, line: int) -> set[str]:
    """The expressions that were None, among the nodes of the suspect expression (or of its line)."""
    def here(node: ast.AST) -> bool:
        return getattr(node, "lineno", None) == line or (bool(suspect) and _squash(ast.unparse(node)) in suspect)

    found: set[str] = set()
    if match := _ATTRIBUTE.search(message):
        found = {ast.unparse(n.value) for n in ast.walk(function)
                 if isinstance(n, ast.Attribute) and n.attr == match.group(1) and here(n)}
    elif _ITERABLE.search(message):
        iters = [n.iter for n in ast.walk(function) if isinstance(n, (ast.For, ast.AsyncFor, ast.comprehension))]
        found = {ast.unparse(i) for i in iters if here(i)}
    elif _SUBSCRIPT.search(message):
        found = {ast.unparse(n.value) for n in ast.walk(function) if isinstance(n, ast.Subscript) and here(n)}
    elif _CONTAINER.search(message):
        found = {ast.unparse(n.comparators[0]) for n in ast.walk(function)
                 if isinstance(n, ast.Compare) and len(n.ops) == 1 and isinstance(n.ops[0], (ast.In, ast.NotIn))
                 and here(n)}
    elif _LEN.search(message):
        found = {ast.unparse(n.args[0]) for n in ast.walk(function)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "len" and n.args
                 and here(n)}
    return found


def _params(function: ast.FunctionDef | ast.AsyncFunctionDef) -> dict[str, tuple[ast.arg, ast.expr | None]]:
    args = function.args
    positional = [*args.posonlyargs, *args.args]
    defaults: list[ast.expr | None] = [None] * (len(positional) - len(args.defaults)) + list(args.defaults)
    table = {a.arg: (a, d) for a, d in zip(positional, defaults)}
    table.update({a.arg: (a, d) for a, d in zip(args.kwonlyargs, args.kw_defaults)})
    return table


def _says_none(annotation: ast.expr | None) -> bool:
    return annotation is not None and bool(re.search(r"\b(Optional|None)\b", ast.unparse(annotation)))


def _is_none(node: ast.expr | None) -> bool:
    return isinstance(node, ast.Constant) and node.value is None


def _module_evidence(tree: ast.AST, receiver: str) -> bool:
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.ops[0], (ast.Is, ast.IsNot,
                                                                                              ast.Eq, ast.NotEq)):
            sides = (node.left, node.comparators[0])
            if any(_is_none(s) for s in sides) and any(ast.unparse(s) == receiver for s in sides):
                return True
        if isinstance(node, ast.Assign) and _is_none(node.value):
            if any(ast.unparse(t) == receiver for t in node.targets):
                return True
        if isinstance(node, ast.AnnAssign) and ast.unparse(node.target) == receiver:
            if _says_none(node.annotation) or _is_none(node.value):
                return True
    return False


def _collection_expr(node: ast.expr, params: dict[str, tuple[ast.arg, ast.expr | None]]) -> str | None:
    """The input collection iterated by a loop (``items``, ``d.values()``, ``d.items()``, ``self.routes.values()``)."""
    expr = node
    if (isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute)
            and expr.func.attr in {"values", "keys", "items"} and not expr.args and not expr.keywords):
        expr = expr.func.value
    root = expr
    while isinstance(root, ast.Attribute):
        root = root.value
    if isinstance(root, ast.Name) and root.id in params:
        return ast.unparse(expr)
    return None


def _loop_elements(function: ast.FunctionDef | ast.AsyncFunctionDef) -> dict[str, str]:
    """Loop or comprehension variables bound once to elements of an input collection (e.g. ``entry`` in
    ``for entry in route_methods.values()``)."""
    params = _params(function)
    assigned: set[str] = set()
    for node in ast.walk(function):
        if isinstance(node, ast.Assign):
            for t in node.targets:
                assigned |= {n.id for n in ast.walk(t) if isinstance(n, ast.Name)}
        elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
            assigned |= {n.id for n in ast.walk(node.target) if isinstance(n, ast.Name)}
    bindings: dict[str, set[str]] = {}
    loops: list[tuple[ast.expr, ast.expr]] = []
    for node in ast.walk(function):
        if isinstance(node, (ast.For, ast.AsyncFor)):
            loops.append((node.target, node.iter))
        elif isinstance(node, ast.comprehension):
            loops.append((node.target, node.iter))
    for target, iter_expr in loops:
        coll = _collection_expr(iter_expr, params)
        if coll is None:
            continue
        is_items = (isinstance(iter_expr, ast.Call) and isinstance(iter_expr.func, ast.Attribute)
                    and iter_expr.func.attr == "items")
        if isinstance(target, ast.Name):
            bindings.setdefault(target.id, set()).add(coll)
        elif is_items and isinstance(target, (ast.Tuple, ast.List)) and len(target.elts) == 2:
            for elt in target.elts:
                if isinstance(elt, ast.Name):
                    bindings.setdefault(elt.id, set()).add(coll)
    return {
        name: next(iter(colls))
        for name, colls in bindings.items()
        if len(colls) == 1 and name not in params and name not in assigned
    }


def _invented(receiver: str, function: ast.FunctionDef | ast.AsyncFunctionDef, tree: ast.AST,
              is_method: bool, loop_elems: dict[str, str] | None = None) -> tuple[bool | None, str]:
    """(True, label): an input the harness set to None with no evidence; (False, _): evidence found;
    (None, _): not an input."""
    try:
        node = ast.parse(receiver, mode="eval").body
    except SyntaxError:
        return None, receiver
    root = node
    while isinstance(root, ast.Attribute):
        root = root.value
    params = _params(function)
    if not isinstance(root, ast.Name):
        return None, receiver
    if root.id in params:
        if receiver == root.id:
            if is_method and root.id == next(iter(params)):
                return True, receiver  # the receiver of a method is never None
            arg, default = params[root.id]
            if _is_none(default) or _says_none(arg.annotation):
                return False, receiver
        return (not _module_evidence(tree, receiver)), receiver
    if loop_elems and root.id in loop_elems:
        coll = loop_elems[root.id]
        if _module_evidence(tree, receiver) or (receiver != root.id and _module_evidence(tree, root.id)):
            return False, receiver
        coll_verdict, _ = _invented(coll, function, tree, is_method, None)
        if coll_verdict is not True:
            return False, receiver
        return True, f"{coll}[*]{receiver[len(root.id):]}"
    return None, receiver


def invented_none(source: str, grounded: Grounded, message: str) -> NoneOrigin:
    """The None inputs behind a confirmed failure that the code gives no reason to expect."""
    if "NoneType" not in message:
        return NoneOrigin(checked=True)
    tree = ast.parse(source)
    hypothesis = grounded.hypothesis
    function = _function(tree, grounded.method_name, hypothesis.line)
    if function is None:
        return NoneOrigin(checked=True)
    is_method = any(isinstance(n, ast.ClassDef) and function in n.body for n in ast.walk(tree)) and not any(
        isinstance(d, ast.Name) and d.id == "staticmethod" for d in function.decorator_list)
    receivers = _receivers(function, message, _squash(hypothesis.suspect_expression), hypothesis.line)
    loop_elems = _loop_elements(function)
    verdicts = {r: _invented(r, function, tree, is_method, loop_elems) for r in receivers}
    # Conservative: every None operand must be an input with no evidence; one unknown or justified keeps the verdict.
    if not verdicts or any(v is not True for v, _ in verdicts.values()):
        return NoneOrigin(checked=True)
    return NoneOrigin(checked=True, invented=tuple(sorted(label for _, label in verdicts.values())))


def _key_text(node: ast.expr) -> str | None:
    return repr(node.value) if isinstance(node, ast.Constant) and isinstance(node.value, str) else None


def _absence_evidence(tree: ast.AST, function: ast.AST, receivers: set[str], key: str | None) -> bool:
    """Signs that a key of the dict may be missing, anywhere in the module: ``k in r``, ``r.get(k)``,
    ``r.setdefault(k)``, ``r.pop(k, ...)`` (for a literal key, only that key counts), or, in the function, a ``try``
    that handles KeyError, LookupError or any exception."""
    def same_key(node: ast.expr | None) -> bool:
        return key is None or (node is not None and _key_text(node) == key)

    for node in ast.walk(tree):
        if isinstance(node, ast.Compare) and len(node.ops) == 1 and isinstance(node.ops[0], (ast.In, ast.NotIn)):
            if ast.unparse(node.comparators[0]) in receivers and same_key(node.left):
                return True
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                and node.func.attr in {"get", "setdefault", "pop"} and ast.unparse(node.func.value) in receivers
                and same_key(node.args[0] if node.args else None)):
            return True
    for node in ast.walk(function):
        if isinstance(node, ast.Try):
            for handler in node.handlers:
                names = ast.unparse(handler.type) if handler.type is not None else ""
                if not names or re.search(r"\b(KeyError|LookupError|Exception|BaseException)\b", names):
                    return True
    return False


def _aliases(function: ast.FunctionDef | ast.AsyncFunctionDef) -> dict[str, str]:
    """Locals assigned once, from a parameter or an attribute chain on one (``r = request_dict``)."""
    params = _params(function)
    assigned: dict[str, list[ast.expr]] = {}
    for node in ast.walk(function):
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    assigned.setdefault(target.id, []).append(node.value)
    aliases = {}
    for name, values in assigned.items():
        if len(values) != 1 or name in params:
            continue
        root = values[0]
        while isinstance(root, ast.Attribute):
            root = root.value
        if isinstance(root, ast.Name) and root.id in params:
            aliases[name] = ast.unparse(values[0])
    return aliases


def invented_missing_key(source: str, grounded: Grounded, exception: str) -> NoneOrigin:
    """A KeyError on a dict the function receives (parameter, ``self`` attribute, a chain on them or a local that
    only names one) that the code never treats as possibly lacking that key: the harness chose the missing key.
    Same marking as ``invented_none``."""
    if exception != "KeyError":
        return NoneOrigin(checked=True)
    tree = ast.parse(source)
    hypothesis = grounded.hypothesis
    function = _function(tree, grounded.method_name, hypothesis.line)
    if function is None:
        return NoneOrigin(checked=True)
    suspect = _squash(hypothesis.suspect_expression)
    subscripts = [n for n in ast.walk(function) if isinstance(n, ast.Subscript) and isinstance(n.ctx, ast.Load)
                  and (getattr(n, "lineno", None) == hypothesis.line
                       or (bool(suspect) and _squash(ast.unparse(n)) in suspect))]
    params, aliases = _params(function), _aliases(function)

    def origin(receiver: str) -> str | None:
        try:
            node = ast.parse(receiver, mode="eval").body
        except SyntaxError:
            return None
        root = node
        while isinstance(root, (ast.Attribute, ast.Subscript)):
            root = root.value
        if not isinstance(root, ast.Name):
            return None
        if root.id in params:
            return receiver
        if root.id in aliases:
            return aliases[root.id] + receiver[len(root.id):]
        return None

    invented = set()
    for node in subscripts:
        receiver = ast.unparse(node.value)
        source_name = origin(receiver)
        if source_name is None or _absence_evidence(tree, function, {receiver, source_name}, _key_text(node.slice)):
            return NoneOrigin(checked=True)
        invented.add(source_name)
    return NoneOrigin(checked=True, invented=tuple(sorted(invented)))
