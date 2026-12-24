"""The LLM's only output: input types and preconditions, never code."""

from __future__ import annotations

import ast
import json
from dataclasses import dataclass, field, replace

from ..llm.findings import strip_markdown_json
from .grounding import Grounded
from .hypothesis import VALUE_ORACLE

# The subset ESBMC-Python 8.5.0 converted in the 2026-09-29 probes.
SCALARS = ("int", "float", "bool", "str")
_LIST_NAMES = ("list", "List")
_DICT_NAMES = ("dict", "Dict")
_SET_NAMES = {"set": "set", "Set": "set", "frozenset": "frozenset", "FrozenSet": "frozenset"}
_DICT_KEYS = ("str", "int")
_MAX_DEPTH = 3
# An object whose fields the grounding step found; each field is typed separately.
OBJECT = "object"


@dataclass(frozen=True)
class TypeShape:
    kind: str  # a scalar name, "bytes", "list", "set", "frozenset", "dict", "tuple", "object" or "none"
    elem: TypeShape | None = None  # list/set element or dict value
    key: str | None = None  # dict key
    optional: bool = False
    items: tuple[TypeShape, ...] = ()  # tuple members, scalars only


@dataclass(frozen=True)
class InputSpec:
    params: dict[str, str]
    attributes: dict[str, str]
    assumptions: tuple[str, ...]
    # Return type of each stubbed library call, keyed "name" or "module.attr".
    stubs: dict[str, str] = field(default_factory=dict)
    # Wrong-result hypotheses only: the returned type and the property every correct call satisfies.
    returns: str = ""
    postcondition: str = ""


def _is_none(node: ast.expr) -> bool:
    return isinstance(node, ast.Constant) and node.value is None


def _optional_inner(node: ast.expr) -> ast.expr | None:
    if isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name) and node.value.id == "Optional":
        return node.slice
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.BitOr):
        if _is_none(node.right):
            return node.left
        if _is_none(node.left):
            return node.right
    return None


def _shape(node: ast.expr, depth: int = 0) -> TypeShape | None:
    if depth > _MAX_DEPTH:
        return None
    inner = _optional_inner(node)
    if inner is not None:
        shape = _shape(inner, depth)
        if shape is not None and shape.kind == "none":
            return shape
        if shape is None or shape.optional:
            return None
        return TypeShape(shape.kind, shape.elem, shape.key, optional=True, items=shape.items)
    if isinstance(node, ast.BinOp):
        return None
    if _is_none(node):
        return TypeShape("none")
    if isinstance(node, ast.Name) and node.id in (*SCALARS, "bytes"):
        return TypeShape(node.id)
    if isinstance(node, ast.Name) and node.id in (OBJECT, "Any"):
        # Top-level inputs with used members get a generated class; anywhere else it is an opaque value.
        return TypeShape(OBJECT)
    if not (isinstance(node, ast.Subscript) and isinstance(node.value, ast.Name)):
        return None
    if node.value.id in ("tuple", "Tuple"):
        elts = node.slice.elts if isinstance(node.slice, ast.Tuple) else [node.slice]
        items = tuple(_shape(item, depth + 1) for item in elts)
        if all(item is not None and item.kind in SCALARS for item in items):
            return TypeShape("tuple", items=items)
        return None
    if node.value.id in _LIST_NAMES:
        elem = _shape(node.slice, depth + 1)
        return TypeShape("list", elem) if elem is not None and elem.kind != "none" else None
    if node.value.id in _SET_NAMES:
        # ESBMC 8.5 hashes scalar elements only (probed 2026-10-01).
        elem = _shape(node.slice, depth + 1)
        if elem is not None and elem.kind in SCALARS and not elem.optional:
            return TypeShape(_SET_NAMES[node.value.id], elem)
        return None
    if (node.value.id in _DICT_NAMES and isinstance(node.slice, ast.Tuple) and len(node.slice.elts) == 2
            and isinstance(node.slice.elts[0], ast.Name) and node.slice.elts[0].id in _DICT_KEYS):
        value = _shape(node.slice.elts[1], depth + 1)
        return TypeShape("dict", value, key=node.slice.elts[0].id) if value is not None else None
    return None


def parse_type(text: str) -> TypeShape | None:
    try:
        node = ast.parse(text.strip(), mode="eval").body
    except SyntaxError:
        return None
    return _shape(node)


_JSON_WORDS = {"null": "None", "NoneType": "None", "true": "True", "false": "False"}


def _python_words(text: str) -> str:
    """``null``, ``true`` and ``false`` as Python writes them: a model answering in JSON uses JSON's words inside the strings
    too (GPT-6.2 did so in most of its specifications, 24/12/2026). String literals and unparsable text stay as they are."""
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except SyntaxError:
        return text
    found = [n for n in ast.walk(tree) if isinstance(n, ast.Name) and n.id in _JSON_WORDS]
    raw = text.strip().encode()
    if not found or b"\n" in raw:
        return text
    for node in sorted(found, key=lambda n: n.col_offset, reverse=True):  # col_offset counts bytes
        raw = raw[:node.col_offset] + _JSON_WORDS[node.id].encode() + raw[node.end_col_offset:]
    return raw.decode()


def parse_spec(text: str) -> InputSpec:
    try:
        data = json.loads(strip_markdown_json(text))
    except json.JSONDecodeError as exc:
        raise ValueError(f"not JSON: {exc.msg}") from exc
    if not isinstance(data, dict):
        raise ValueError("spec must be a JSON object")
    params, attributes = data.get("params") or {}, data.get("attributes") or {}
    assumptions, stubs = data.get("assumptions") or [], data.get("stubs") or {}
    if not (isinstance(params, dict) and isinstance(attributes, dict) and isinstance(stubs, dict)
            and isinstance(assumptions, list)):
        raise ValueError("params/attributes/stubs must be objects and assumptions a list")
    returns, postcondition = data.get("returns") or "", data.get("postcondition") or ""
    if not (isinstance(returns, str) and isinstance(postcondition, str)):
        raise ValueError("returns and postcondition must be strings")
    return InputSpec(
        {str(k): _python_words(str(v)) for k, v in params.items()},
        {str(k): _python_words(str(v)) for k, v in attributes.items()},
        tuple(_python_words(str(a)) for a in assumptions),
        {str(k): _python_words(str(v)) for k, v in stubs.items()},
        _python_words(returns),
        _python_words(postcondition),
    )


def resolved_types(spec: InputSpec, grounded: Grounded) -> tuple[dict[str, str], dict[str, str]]:
    """Declared annotations win; the spec only fills what the source leaves open."""
    params = {}
    for param in grounded.params:
        declared = param.annotation if param.annotation and parse_type(param.annotation) else None
        params[param.name] = declared or spec.params.get(param.name, "")
    attributes = {}
    for attr in grounded.receiver_attrs:
        declared = grounded.attr_annotations.get(attr)
        attributes[attr] = declared if declared and parse_type(declared) else spec.attributes.get(attr, "")
    return params, attributes


def input_types(spec: InputSpec, grounded: Grounded) -> dict[str, str]:
    """Every harness input keyed as the prompt names it: ``param`` or ``self.attr``."""
    params, attributes = resolved_types(spec, grounded)
    return {**params, **{f"self.{name}": text for name, text in attributes.items()}}


def member_types(spec: InputSpec, grounded: Grounded) -> dict[str, str]:
    """The spec's stub types, plus ``object`` for a member the code reads further members on
    (``self.a.b`` in ``self.a.b.c``) when the spec leaves it open."""
    inputs = input_types(spec, grounded)
    nested = {owner: OBJECT for owner in grounded.object_members if owner not in inputs}
    return {**nested, **spec.stubs}


def builtin_inputs(spec: InputSpec, grounded: Grounded) -> frozenset[str]:
    """Inputs and members the harness builds as a Python builtin value, so that ``x.get()`` or ``x.split()`` really runs."""
    shapes = {name: parse_type(text) for name, text in {**member_types(spec, grounded), **input_types(spec, grounded)}.items()}
    return frozenset(name for name, shape in shapes.items() if shape is not None and shape.kind not in (OBJECT, "none"))


def _object_keys(spec: InputSpec, grounded: Grounded) -> list[str]:
    """``owner.member`` for every member of every input or member typed ``object``, outermost first."""
    typed = {**input_types(spec, grounded), **member_types(spec, grounded)}
    keys, pending = [], [key for key in input_types(spec, grounded)]
    while pending:
        key = pending.pop(0)
        shape = parse_type(typed[key]) if typed.get(key) else None
        if shape is not None and shape.kind == OBJECT:
            found = [f"{key}.{member}" for member in sorted(grounded.object_members.get(key, {}))]
            keys += found
            pending += found
    return keys


_ALLOWED_NODES = (
    ast.Expression, ast.BoolOp, ast.And, ast.Or, ast.UnaryOp, ast.Not, ast.USub, ast.Compare,
    ast.Eq, ast.NotEq, ast.Lt, ast.LtE, ast.Gt, ast.GtE, ast.Is, ast.IsNot, ast.BinOp, ast.Add,
    ast.Sub, ast.Mult, ast.Constant, ast.Name, ast.Load, ast.Attribute, ast.Call, ast.In, ast.NotIn, ast.Tuple,
)


def _assumption_problem(text: str, params: set[str], attrs: set[str], receiver: bool,
                        fields: frozenset[str] = frozenset()) -> str:
    """``fields``: ``input.member`` fields of inputs typed ``object``, which the harness builds."""
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except SyntaxError:
        return f"assumption {text!r} is not a Python expression"
    for node in ast.walk(tree):
        if not isinstance(node, _ALLOWED_NODES):
            return f"assumption {text!r} uses {type(node).__name__}"
        if isinstance(node, ast.Call) and not (
                isinstance(node.func, ast.Name) and node.func.id == "len" and len(node.args) == 1):
            return f"assumption {text!r} may only call len()"
        if isinstance(node, ast.Tuple) and not all(isinstance(e, ast.Constant) for e in node.elts):
            return f"assumption {text!r} may only use a tuple of constants"
        if isinstance(node, ast.Attribute) and not (
                (isinstance(node.value, ast.Name) and node.value.id == "self" and node.attr in attrs)
                or ast.unparse(node) in fields):
            return f"assumption {text!r} reads an attribute that is not an input"
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)} - {"len"} - ({"self"} if receiver else set())
    unknown = names - params
    if unknown:
        return f"assumption {text!r} uses unknown name(s) {', '.join(sorted(unknown))}"
    return ""


RESULT = "result"
# A postcondition also indexes, compares with lists and tuples and uses % and //. If the property itself raises (an index
# out of range), the run is a failure outside the property, never a violation.
_POSTCONDITION_NODES = (*_ALLOWED_NODES, ast.Subscript, ast.List, ast.Mod, ast.FloorDiv)
_TYPE_NAMES = frozenset({*SCALARS, "bytes", "list", "dict", "tuple", "set", "frozenset"})


def _postcondition_problem(text: str, params: set[str], attrs: set[str], receiver: bool,
                           fields: frozenset[str] = frozenset()) -> str:
    """An assumption's language plus ``result`` and ``isinstance(x, T)``; ``fields`` as in assumptions.
    It must read ``result`` or a receiver attribute: a property of the inputs alone says nothing about
    what the call did."""
    if RESULT in params:
        return "postcondition: a parameter is named result, which the postcondition reserves for the return value"
    try:
        tree = ast.parse(text.strip(), mode="eval")
    except SyntaxError:
        return f"postcondition {text!r} is not a Python expression"
    type_names: set[int] = set()
    for node in ast.walk(tree):
        if not isinstance(node, _POSTCONDITION_NODES):
            return f"postcondition {text!r} uses {type(node).__name__}"
        if isinstance(node, ast.Call):
            name = node.func.id if isinstance(node.func, ast.Name) else ""
            if name == "len" and len(node.args) == 1:
                continue
            if (name == "isinstance" and len(node.args) == 2 and isinstance(node.args[1], ast.Name)
                    and node.args[1].id in _TYPE_NAMES):
                type_names.add(id(node.args[1]))
                continue
            return f"postcondition {text!r} may only call len() and isinstance(x, <builtin type>)"
        if isinstance(node, ast.Attribute) and not (
                (receiver and isinstance(node.value, ast.Name) and node.value.id == "self" and node.attr in attrs)
                or ast.unparse(node) in fields):
            return f"postcondition {text!r} reads an attribute that is not a receiver attribute nor an input field"
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and id(n) not in type_names}
    names -= {"len", "isinstance", "self"} if receiver else {"len", "isinstance"}
    unknown = names - params - {RESULT}
    if unknown:
        return f"postcondition {text!r} uses unknown name(s) {', '.join(sorted(unknown))}"
    if RESULT not in names and not any(isinstance(n, ast.Attribute) and ast.unparse(n) not in fields
                                       for n in ast.walk(tree)):
        return f"postcondition {text!r} reads neither result nor a receiver attribute"
    return ""


def _value_problems(spec: InputSpec, params: set[str], attrs: set[str], receiver: bool,
                    fields: frozenset[str] = frozenset()) -> list[str]:
    problems = []
    shape = parse_type(spec.returns) if spec.returns else None
    if not spec.returns:
        problems.append("returns: missing type")
    elif shape is None or shape.kind == OBJECT:
        problems.append(f"returns: {spec.returns!r} is not an allowed return type (object is not allowed)")
    if not spec.postcondition:
        return [*problems, "postcondition: missing"]
    problem = _postcondition_problem(spec.postcondition, params, attrs, receiver, fields)
    if problem:
        return [*problems, problem]
    read = {n.id for n in ast.walk(ast.parse(spec.postcondition.strip(), mode="eval")) if isinstance(n, ast.Name)}
    if shape is not None and shape.kind == "none" and RESULT in read:
        problems.append("postcondition reads result, but returns is None: read self.<attribute> instead")
    return problems


def ignored_keys(spec: InputSpec, grounded: Grounded) -> list[str]:
    """Names the spec gives that the harness has no use for. They change nothing in the program,
    so they are recorded, not rejected: a rejection would spend an LLM call on a harmless extra."""
    params, attributes = resolved_types(spec, grounded)
    stubs = {*grounded.stub_keys, *_object_keys(spec, grounded)}
    value_keys = [] if grounded.hypothesis.oracle == VALUE_ORACLE else [
        key for key, text in (("returns", spec.returns), ("postcondition", spec.postcondition)) if text]
    return ([f"param {n}" for n in spec.params if n not in params]
            + [f"attribute {n}" for n in spec.attributes if n not in attributes]
            + [f"stub {k}" for k in spec.stubs if k not in stubs]
            + value_keys)


def shape_unpacked(spec: InputSpec, grounded: Grounded) -> InputSpec:
    """A scalar type for a value the code unpacks into N names becomes an N-tuple of that scalar: an
    unpacked int cannot be the input the hypothesis means. Container types stay, since a wrong length
    is itself a reachable failure."""
    def widen(text: str, count: int) -> str:
        shape = parse_type(text) if text else None
        if shape is None or shape.kind not in SCALARS or shape.optional:
            return text
        return f"tuple[{', '.join([shape.kind] * count)}]"

    params, attributes, stubs = dict(spec.params), dict(spec.attributes), dict(spec.stubs)
    declared = {p.name for p in grounded.params if p.annotation and parse_type(p.annotation)}
    for key, count in [*grounded.unpacked_inputs.items(), *grounded.externals.unpacked.items()]:
        if key.startswith("self."):
            attr = key.removeprefix("self.")
            if attr in attributes and not grounded.attr_annotations.get(attr):
                attributes[attr] = widen(attributes[attr], count)
        elif key in params and key not in declared:
            params[key] = widen(params[key], count)
        elif key in stubs:
            stubs[key] = widen(stubs[key], count)
    return replace(spec, params=params, attributes=attributes, stubs=stubs)


def spec_problems(spec: InputSpec, grounded: Grounded, *, require_property: bool = False) -> list[str]:
    """``require_property``: a wrong-result hypothesis must give ``returns`` and ``postcondition``. Without
    it they are checked only when given, so the precheck's placeholder spec renders."""
    problems: list[str] = []
    # ctypes returns a mutable character array, not bytes. A bytes stub has no .raw;
    # allowing it would manufacture an AttributeError in both verifier and replay.
    if (spec.stubs.get("ctypes.create_string_buffer") == "bytes"
            and "ctypes.create_string_buffer" in grounded.stub_keys):
        tree = ast.parse(grounded.module)
        for function in (n for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))):
            def buffer_call(node: ast.AST) -> bool:
                return (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                        and node.func.attr == "create_string_buffer" and isinstance(node.func.value, ast.Name)
                        and node.func.value.id == "ctypes")

            names = {target.id for node in ast.walk(function) if isinstance(node, ast.Assign)
                     and buffer_call(node.value) for target in node.targets if isinstance(target, ast.Name)}
            if any(isinstance(node, ast.Attribute) and node.attr == "raw"
                   and (buffer_call(node.value) or isinstance(node.value, ast.Name) and node.value.id in names)
                   for node in ast.walk(function)):
                problems.append("stub 'ctypes.create_string_buffer': bytes has no 'raw' attribute; "
                                "a mutable buffer model is required")
                break
    params, attributes = resolved_types(spec, grounded)
    for kind, types in (("parameter", params), ("attribute", attributes)):
        for name, text in types.items():
            if not text:
                problems.append(f"{kind} {name!r}: missing type")
            elif parse_type(text) is None:
                problems.append(f"{kind} {name!r}: unsupported type {text!r}")
    object_keys = _object_keys(spec, grounded)
    members = member_types(spec, grounded)
    for key in [*grounded.stub_keys, *object_keys]:
        text = members.get(key, "")
        shape = parse_type(text) if text else None
        if not text:
            problems.append(f"stub {key!r}: missing return type")
        elif shape is None:
            problems.append(f"stub {key!r}: unsupported type {text!r}")
        elif key in grounded.externals.unpacked and (
                shape.kind != "tuple" or shape.optional or len(shape.items) != grounded.externals.unpacked[key]):
            count = grounded.externals.unpacked[key]
            problems.append(f"stub {key!r}: the code unpacks its result into {count} names, "
                            f"so it needs tuple[...] with {count} items, not {text!r}")
    typed = {**input_types(spec, grounded), **spec.stubs}
    for key, count in grounded.unpacked_inputs.items():
        shape = parse_type(typed[key]) if typed.get(key) else None
        if shape is not None and (shape.kind != "tuple" or shape.optional or len(shape.items) != count):
            problems.append(f"input {key!r}: the code unpacks it into {count} names, "
                            f"so it needs tuple[...] with {count} items, not {typed[key]!r}")
    fields = frozenset(key for key in object_keys
                       if grounded.object_members[key.rsplit(".", 1)[0]][key.rsplit(".", 1)[1]] is None)
    for assumption in spec.assumptions:
        problem = _assumption_problem(assumption, set(params), set(attributes), grounded.has_receiver, fields)
        if problem:
            problems.append(problem)
    if grounded.hypothesis.oracle == VALUE_ORACLE and (require_property or spec.returns or spec.postcondition):
        problems += _value_problems(spec, set(params), set(attributes), grounded.has_receiver, fields)
    return problems
