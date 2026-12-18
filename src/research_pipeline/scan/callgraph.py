"""Repository call graph from the AST alone: every function, and who calls whom, in both directions.

Resolution is conservative: a call gets a callee only when the name can be bound without running
the code (same-module definitions, imports of repository modules, ``self``/``cls``/``super()``
inside a class, ``Class(...)`` to ``Class.__init__``, a local bound only to ``Class(...)`` or annotated
``Class``). Everything else is recorded as external.
"""

from __future__ import annotations

import ast
import warnings
from collections import defaultdict
from dataclasses import dataclass, field, replace
from pathlib import Path

from ..verify.astutil import CROSS_MODULE_AWAIT, coroutine_limit

SKIP_DIRS = frozenset({".git", "venv", ".venv", "build", "dist", "site-packages", "__pycache__",
                       "node_modules", ".tox", ".eggs", ".mypy_cache", ".pytest_cache"})
TEST_DIRS = frozenset({"test", "tests", "testing"})
MODULE_CALLER = "<module>"

_FUNCTION_NODES = (ast.FunctionDef, ast.AsyncFunctionDef)


@dataclass(frozen=True)
class FunctionNode:
    module: str
    qualname: str
    file: str
    start_line: int
    end_line: int
    class_qualname: str = ""
    nested: bool = False
    top_level: bool = True
    ambiguous: bool = False
    is_async: bool = False
    async_limit: str = ""  # astutil.coroutine_limit: why no verifier runs this coroutine; "" when one can

    @property
    def key(self) -> str:
        return f"{self.module}:{self.qualname}"

    @property
    def name(self) -> str:
        return self.qualname.rsplit(".", 1)[-1]

    @property
    def verifiable(self) -> bool:
        """What the verify engine can locate: a module function or a method of a module class, defined once, or a
        function nested in one (entered through the enclosing function or hoisted)."""
        return not self.ambiguous and (self.nested or (self.top_level and self.qualname.count(".") <= 1))


@dataclass(frozen=True)
class CallSite:
    caller: str
    callee: str
    file: str
    line: int
    end_line: int
    expression: str


@dataclass
class _ClassInfo:
    module: str
    qualname: str
    bases: list[ast.expr]
    methods: set[str] = field(default_factory=set)


@dataclass
class _Module:
    name: str
    file: str
    tree: ast.Module
    is_package: bool
    lines: list[str]


@dataclass
class CallGraph:
    root: Path
    functions: dict[str, FunctionNode]
    calls: list[CallSite]
    modules: dict[str, str]
    skipped: list[dict[str, str]]
    sources: dict[str, list[str]] = field(default_factory=dict, repr=False)

    def __post_init__(self) -> None:
        self._callers: dict[str, list[CallSite]] = defaultdict(list)
        self._callees: dict[str, list[CallSite]] = defaultdict(list)
        for site in self.calls:
            self._callees[site.caller].append(site)
            if site.callee:
                self._callers[site.callee].append(site)

    def callers(self, key: str) -> list[CallSite]:
        return list(self._callers.get(key, []))

    def callees(self, key: str) -> list[CallSite]:
        return [site for site in self._callees.get(key, []) if site.callee]

    def external_calls(self, key: str) -> list[CallSite]:
        return [site for site in self._callees.get(key, []) if not site.callee]

    def stats(self) -> dict:
        resolved = sum(1 for site in self.calls if site.callee)
        return {
            "modules": len(self.modules),
            "skipped_files": len(self.skipped),
            "functions": len(self.functions),
            "verifiable_functions": sum(1 for f in self.functions.values() if f.verifiable),
            "call_sites": len(self.calls),
            "resolved_calls": resolved,
            "external_calls": len(self.calls) - resolved,
            "functions_with_callers": sum(1 for key in self.functions if self._callers.get(key)),
        }

    def to_dict(self) -> dict:
        return {
            "root": str(self.root),
            "stats": self.stats(),
            "skipped": self.skipped,
            "functions": [{**vars(f), "key": f.key, "verifiable": f.verifiable,
                           "callers": len(self._callers.get(f.key, [])), "callees": len(self.callees(f.key))}
                          for f in self.functions.values()],
            "edges": [vars(site) for site in self.calls if site.callee],
        }


def python_files(root: Path, *, include_tests: bool = False) -> list[Path]:
    found = []
    for path in sorted(Path(root).rglob("*.py")):
        parts = path.relative_to(root).parts
        if any(part in SKIP_DIRS or part.endswith(".egg-info") for part in parts[:-1]):
            continue
        if not include_tests and _is_test_path(parts):
            continue
        found.append(path)
    return found


def _is_test_path(parts: tuple[str, ...]) -> bool:
    name = parts[-1]
    return (any(part in TEST_DIRS or part.startswith("test_") or part.endswith("_tests") for part in parts[:-1])
            or name.startswith("test_")
            or name.endswith("_test.py") or name == "conftest.py")


def _package_prefix(root: Path) -> list[str]:
    """A root that is itself a package imports itself by name (``from _pytest.x import y``)."""
    prefix, directory = [], root
    while (directory / "__init__.py").exists() and directory.parent != directory:
        prefix.insert(0, directory.name)
        directory = directory.parent
    return prefix


def _module_name(relative: Path, prefix: list[str]) -> tuple[str, bool]:
    parts = [*prefix, *relative.with_suffix("").parts]
    is_package = parts[-1] == "__init__"
    if is_package:
        parts = parts[:-1]
    return ".".join(parts) or "__init__", is_package


def build_callgraph(root: str | Path, *, include_tests: bool = False) -> CallGraph:
    root = Path(root).resolve()
    modules: dict[str, _Module] = {}
    skipped: list[dict[str, str]] = []
    prefix = _package_prefix(root)
    for path in python_files(root, include_tests=include_tests):
        relative = path.relative_to(root)
        try:
            data = path.read_bytes()
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                tree = ast.parse(data, filename=str(relative))
        except (SyntaxError, ValueError, UnicodeDecodeError, RecursionError, OSError) as exc:
            skipped.append({"file": relative.as_posix(), "error": f"{type(exc).__name__}: {exc}"})
            continue
        name, is_package = _module_name(relative, prefix)
        lines = data.decode("utf-8", errors="replace").splitlines()
        modules[name] = _Module(name, relative.as_posix(), tree, is_package, lines)
    return _Builder(root, modules, skipped).build()


def build_source_callgraph(source: str, filename: str) -> CallGraph:
    """The graph of one file on its own: the verification source, whose project is not on disk.
    Raises SyntaxError or ValueError when ``source`` does not parse."""
    path = Path(filename)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        tree = ast.parse(source, filename=path.name)
    module = _Module(path.stem, path.name, tree, False, source.splitlines())
    return _Builder(path.parent.resolve(), {module.name: module}, []).build()


class _Builder:
    def __init__(self, root: Path, modules: dict[str, _Module], skipped: list[dict[str, str]]):
        self.root = root
        self.modules = modules
        self.skipped = skipped
        self.functions: dict[str, FunctionNode] = {}
        self.ast_of: dict[str, ast.FunctionDef | ast.AsyncFunctionDef] = {}
        self.classes: dict[str, _ClassInfo] = {}
        self._bound: dict[str, dict[str, tuple[str, str]]] = {}
        self._self_types: dict[str, dict[str, str]] = {}

    def build(self) -> CallGraph:
        for module in self.modules.values():
            self._index(module, module.tree, [], "", nested=False, direct=True)
        calls = []
        for key, node in self.ast_of.items():
            if isinstance(node, ast.AsyncFunctionDef):
                function = self.functions[key]
                self.functions[key] = replace(function, async_limit=self._async_limit(function, node))
        for module in self.modules.values():
            calls.extend(self._module_calls(module))
            for key, node in self.ast_of.items():
                if self.functions[key].module == module.name:
                    calls.extend(self._function_calls(module, self.functions[key], node))
        calls.sort(key=lambda s: (s.file, s.line, s.caller, s.expression))
        return CallGraph(self.root, self.functions, calls, {m.name: m.file for m in self.modules.values()},
                         self.skipped, {m.file: m.lines for m in self.modules.values()})

    def _index(self, module: _Module, node: ast.AST, scope: list[str], owner: str, *, nested: bool,
               direct: bool) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, _FUNCTION_NODES):
                qualname = ".".join([*scope, child.name])
                function = FunctionNode(module.name, qualname, module.file, child.lineno,
                                        child.end_lineno or child.lineno, owner, nested, direct,
                                        is_async=isinstance(child, ast.AsyncFunctionDef))
                if function.key in self.functions:
                    self.functions[function.key] = replace(self.functions[function.key], ambiguous=True)
                else:
                    self.functions[function.key] = function
                    self.ast_of[function.key] = child
                if owner:
                    self.classes[f"{module.name}:{owner}"].methods.add(child.name)
                self._index(module, child, [*scope, child.name], "", nested=True, direct=False)
            elif isinstance(child, ast.ClassDef):
                qualname = ".".join([*scope, child.name])
                self.classes.setdefault(f"{module.name}:{qualname}", _ClassInfo(module.name, qualname, child.bases))
                self._index(module, child, [*scope, child.name], qualname, nested=nested, direct=direct)
            elif isinstance(child, ast.stmt):
                self._index(module, child, scope, owner, nested=nested, direct=False)

    def _bindings(self, module_name: str) -> dict[str, tuple[str, str]]:
        """Module-level names: ("function"|"class", key) or ("module", dotted name), imports included.
        Imports inside functions count too: lazy imports are how real code breaks import cycles."""
        if module_name in self._bound or module_name not in self.modules:
            return self._bound.get(module_name, {})
        module = self.modules[module_name]
        out: dict[str, tuple[str, str]] = {}
        self._bound[module_name] = out  # an import cycle sees the partial table instead of recursing
        for child in module.tree.body:
            if isinstance(child, _FUNCTION_NODES):
                out[child.name] = ("function", f"{module.name}:{child.name}")
            elif isinstance(child, ast.ClassDef):
                out[child.name] = ("class", f"{module.name}:{child.name}")
        for node in ast.walk(module.tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    bound = alias.asname or alias.name.split(".")[0]
                    target = self._find_module(alias.name if alias.asname else bound)
                    if target:
                        out.setdefault(bound, ("module", target))
            elif isinstance(node, ast.ImportFrom):
                base = self._import_base(module, node)
                if base is None:
                    continue
                for alias in node.names:
                    if alias.name == "*":
                        continue
                    bound = self._member(base, alias.name)
                    if bound:
                        out.setdefault(alias.asname or alias.name, bound)
        return out

    def _import_base(self, module: _Module, node: ast.ImportFrom) -> str | None:
        if not node.level:
            return self._find_module(node.module or "")
        package = module.name.split(".") if module.is_package else module.name.split(".")[:-1]
        if node.level - 1 > len(package):
            return None
        package = package[:len(package) - (node.level - 1)]
        dotted = ".".join([*package, *([node.module] if node.module else [])])
        return dotted

    def _is_module(self, dotted: str) -> bool:
        """A module file, or a namespace package (a directory of modules without ``__init__.py``)."""
        return dotted in self.modules or any(name.startswith(dotted + ".") for name in self.modules)

    def _find_module(self, dotted: str) -> str | None:
        """Exact module name, else the one repository module whose name ends with it (``src/`` layouts)."""
        if not dotted:
            return None
        if self._is_module(dotted):
            return dotted
        matches = [name for name in self.modules if name.endswith("." + dotted)]
        return matches[0] if len(matches) == 1 else None

    def _member(self, module_name: str, name: str) -> tuple[str, str] | None:
        """``name`` as seen from ``module_name``: a submodule, a definition, or a re-export."""
        submodule = f"{module_name}.{name}" if module_name else name
        if self._is_module(submodule):
            return ("module", submodule)
        return self._bindings(module_name).get(name)

    def _module_calls(self, module: _Module) -> list[CallSite]:
        return [self._site(module, f"{module.name}:{MODULE_CALLER}", call, self._resolve(module, None, set(), call))
                for call in _own_calls(module.tree.body)]

    def _function_calls(self, module: _Module, function: FunctionNode,
                        node: ast.FunctionDef | ast.AsyncFunctionDef) -> list[CallSite]:
        local = _local_names(node)
        types = self._local_types(module, node, local)
        return [self._site(module, function.key, call, self._resolve(module, function, local, call, types))
                for call in _own_calls(node.body)]

    def _async_limit(self, function: FunctionNode, node: ast.AsyncFunctionDef,
                     seen: frozenset[str] = frozenset()) -> str:
        module = self.modules[function.module]
        local = _local_names(node)
        seen = seen | {function.key}

        def awaited(call: ast.Call) -> str | None:
            key = self._resolve(module, function, local, call)
            target = self.functions.get(key)
            if target is None or not target.is_async or "." in target.qualname:
                return None
            if target.module != function.module:
                return CROSS_MODULE_AWAIT
            return "" if key in seen else self._async_limit(target, self.ast_of[key], seen)

        return coroutine_limit(node, awaited, module_level=not function.nested and "." not in function.qualname)

    def _local_types(self, module: _Module, node: ast.FunctionDef | ast.AsyncFunctionDef,
                     local: set[str]) -> dict[str, str]:
        """Locals whose every binding is ``Class(...)`` or an annotation ``Class``, all naming the same
        repository class; a parameter, an import or any other binding of the name leaves it unknown."""
        typed: dict[int, str | None] = {}
        for child in _own_nodes(node.body):
            if (isinstance(child, ast.Assign) and len(child.targets) == 1 and isinstance(child.targets[0], ast.Name)
                    and isinstance(child.value, ast.Call)):
                typed[id(child.targets[0])] = self._class_named(module, child.value.func, local)
            elif isinstance(child, ast.AnnAssign) and isinstance(child.target, ast.Name):
                typed[id(child.target)] = self._class_named(module, child.annotation, local)
        args = node.args
        found: dict[str, str | None] = {a.arg: None for a in [*args.posonlyargs, *args.args, *args.kwonlyargs,
                                                               *(a for a in (args.vararg, args.kwarg) if a)]}
        for child in _own_nodes(node.body):
            if isinstance(child, ast.Name) and isinstance(child.ctx, (ast.Store, ast.Del)):
                cls = typed.get(id(child))
                found[child.id] = cls if found.get(child.id, cls) == cls else None
            elif isinstance(child, (ast.Global, ast.Nonlocal)):
                found.update(dict.fromkeys(child.names))
            elif isinstance(child, (ast.Import, ast.ImportFrom)):
                found.update(dict.fromkeys(a.asname or a.name.split(".")[0] for a in child.names))
            elif isinstance(child, ast.ExceptHandler) and child.name:
                found[child.name] = None
        return {name: cls for name, cls in found.items() if cls}

    def _self_attribute_types(self, class_key: str) -> dict[str, str]:
        """Attributes ``self.x`` of a class whose every assignment, in the class's own methods, is ``Class(...)``
        (or an annotation ``Class``) naming the same repository class; ``None`` assignments are allowed (lazy
        initialization). Any other binding (a parameter, another class, a call to a function) leaves it unknown."""
        if class_key in self._self_types:
            return self._self_types[class_key]
        found: dict[str, str | None] = {}
        info = self.classes.get(class_key)
        for key, node in self.ast_of.items():
            function = self.functions[key]
            if info is None or function.module != info.module or function.class_qualname != info.qualname:
                continue
            module, local, receiver = self.modules[function.module], _local_names(node), self._receiver_names(function)
            for child in _own_nodes(node.body):
                if isinstance(child, (ast.Tuple, ast.List)) and isinstance(child.ctx, ast.Store):
                    pairs = [(t, None) for t in child.elts]  # unpacking: the value of each attribute is unknown
                elif isinstance(child, ast.Assign):
                    pairs = [(t, child.value) for t in child.targets]
                elif isinstance(child, ast.AnnAssign):
                    pairs = [(child.target, child.annotation)]
                elif isinstance(child, ast.AugAssign):
                    pairs = [(child.target, None)]
                else:
                    continue
                for target, value in pairs:
                    if not (isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name)
                            and target.value.id in receiver):
                        continue
                    if isinstance(value, ast.Constant) and value.value is None:
                        found.setdefault(target.attr, "")
                        continue
                    expr = value.func if isinstance(value, ast.Call) and not isinstance(child, ast.AnnAssign) else (
                        value if isinstance(child, ast.AnnAssign) else None)
                    cls = self._class_named(module, expr, local) if expr is not None else None
                    previous = found.get(target.attr, "")
                    found[target.attr] = cls if cls and previous in ("", cls) else None
        self._self_types[class_key] = {name: cls for name, cls in found.items() if cls}
        return self._self_types[class_key]

    def _class_named(self, module: _Module, expr: ast.expr, local: set[str]) -> str | None:
        if isinstance(expr, ast.Constant) and isinstance(expr.value, str):
            try:
                expr = ast.parse(expr.value, mode="eval").body
            except SyntaxError:
                return None
        dotted = _dotted(expr)
        if dotted is None or dotted.split(".", 1)[0] in local:
            return None
        target = self._dotted_target(module, dotted)
        return target[1] if target and target[0] == "class" else None

    def _site(self, module: _Module, caller: str, call: ast.Call, callee: str) -> CallSite:
        return CallSite(caller, callee, module.file, call.lineno, call.end_lineno or call.lineno,
                        _shorten(ast.unparse(call.func)))

    def _resolve(self, module: _Module, function: FunctionNode | None, local: set[str], call: ast.Call,
                 types: dict[str, str] | None = None) -> str:
        func = call.func
        if isinstance(func, ast.Attribute):
            return self._resolve_attribute(module, function, local, func, types or {})
        if not isinstance(func, ast.Name):
            return ""
        if function is not None and f"{function.key}.{func.id}" in self.functions:
            return f"{function.key}.{func.id}"
        if func.id in local:
            return ""
        return self._callable(self._bindings(module.name).get(func.id))

    def _resolve_attribute(self, module: _Module, function: FunctionNode | None, local: set[str],
                           func: ast.Attribute, types: dict[str, str]) -> str:
        receiver = func.value
        owner = self._enclosing_class(function)
        if owner and isinstance(receiver, ast.Name) and receiver.id in self._receiver_names(function):
            return self._method(owner, func.attr)
        if (owner and isinstance(receiver, ast.Call) and isinstance(receiver.func, ast.Name)
                and receiver.func.id == "super"):
            return next((m for base in self._bases(owner) if (m := self._method(base, func.attr))), "")
        if isinstance(receiver, ast.Name) and receiver.id in types:
            return self._method(types[receiver.id], func.attr)
        if (owner and isinstance(receiver, ast.Attribute) and isinstance(receiver.value, ast.Name)
                and receiver.value.id in self._receiver_names(function)
                and (cls := self._self_attribute_types(owner).get(receiver.attr))):
            return self._method(cls, func.attr)
        dotted = _dotted(receiver)
        if dotted is None or dotted.split(".", 1)[0] in local:
            return ""
        target = self._dotted_target(module, dotted)
        if target is None:
            return ""
        kind, key = target
        if kind == "class":
            return self._method(key, func.attr)
        if kind == "module":
            return self._callable(self._member(key, func.attr))
        return ""

    def _dotted_target(self, module: _Module, dotted: str) -> tuple[str, str] | None:
        head, *rest = dotted.split(".")
        target = self._bindings(module.name).get(head)
        for part in rest:
            if target is None or target[0] != "module":
                return None
            target = self._member(target[1], part)
        return target

    def _callable(self, bound: tuple[str, str] | None) -> str:
        if bound is None:
            return ""
        kind, key = bound
        if kind == "function":
            return key if key in self.functions else ""
        if kind == "class":
            return self._method(key, "__init__")
        return ""

    def _receiver_names(self, function: FunctionNode) -> set[str]:
        """The receiver is the first parameter, whatever its name; a staticmethod has none."""
        node = self.ast_of.get(function.key)
        if node is None or any(isinstance(d, ast.Name) and d.id == "staticmethod" for d in node.decorator_list):
            return set()
        args = [*node.args.posonlyargs, *node.args.args]
        return {args[0].arg} if args else set()

    def _enclosing_class(self, function: FunctionNode | None) -> str:
        if function is None or not function.class_qualname:
            return ""
        return f"{function.module}:{function.class_qualname}"

    def _method(self, class_key: str, name: str) -> str:
        for cls in self._mro(class_key):
            info = self.classes[cls]
            if name in info.methods:
                key = f"{info.module}:{info.qualname}.{name}"
                return key if key in self.functions else ""
        return ""

    def _mro(self, class_key: str) -> list[str]:
        order, pending = [], [class_key]
        while pending:
            current = pending.pop(0)
            if current in order or current not in self.classes:
                continue
            order.append(current)
            pending.extend(self._bases(current))
        return order

    def _bases(self, class_key: str) -> list[str]:
        info = self.classes.get(class_key)
        if info is None:
            return []
        module = self.modules[info.module]
        out = []
        for base in info.bases:
            dotted = _dotted(base)
            if dotted is None:
                continue
            local = f"{info.module}:{dotted}"
            if local in self.classes:
                out.append(local)
                continue
            target = self._dotted_target(module, dotted)
            if target and target[0] == "class":
                out.append(target[1])
        return out


def _own_nodes(body: list[ast.stmt]) -> list[ast.AST]:
    """The nodes this body executes, not those inside nested functions or classes (they are nodes of their own)."""
    found, pending = [], list(body)
    while pending:
        node = pending.pop()
        if isinstance(node, (*_FUNCTION_NODES, ast.ClassDef)):
            continue
        found.append(node)
        pending.extend(ast.iter_child_nodes(node))
    return found


def _own_calls(body: list[ast.stmt]) -> list[ast.Call]:
    return sorted((n for n in _own_nodes(body) if isinstance(n, ast.Call)), key=lambda c: (c.lineno, c.col_offset))


def _local_names(node: ast.FunctionDef | ast.AsyncFunctionDef) -> set[str]:
    """Parameters and assigned names: a call through them is not the module-level definition."""
    args = node.args
    names = {a.arg for a in [*args.posonlyargs, *args.args, *args.kwonlyargs]}
    names |= {a.arg for a in (args.vararg, args.kwarg) if a is not None}
    for child in ast.walk(node):
        if isinstance(child, ast.Name) and isinstance(child.ctx, ast.Store):
            names.add(child.id)
    return names


def _dotted(node: ast.expr) -> str | None:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    return ".".join([node.id, *reversed(parts)])


def _shorten(text: str, limit: int = 120) -> str:
    return text if len(text) <= limit else text[:limit - 3] + "..."
