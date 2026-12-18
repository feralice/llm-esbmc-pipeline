"""Idea B5, minimal form: is there a public call that really triggers the confirmed failure?

Steps done here (docs/projeto/IDEIAS_EVOLUCAO.md, B5):
  (a) climb the call graph from the target, at most ``max_levels`` callers up, to functions with a public name;
  (b) carry the counterexample inputs up those calls when every hop passes a parameter straight through (or a
      literal equal to the value), and run the resulting public call on the ORIGINAL source in CPython.

Only a call that was run and raised the same exception inside the target counts as ``confirmed_public``.
Everything else is evidence for the person who decides, never a reason to drop a finding:
  * ``caller_not_found``: the graph shows no caller (and the target is not public itself); not "latent".
  * ``not_reproduced``: callers exist, but no public call was reproduced (the reason says why).
Not done: asking ESBMC whether a caller can pass the value ("probably latent, still to check").
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from ..scan.callgraph import CallGraph, CallSite, _shorten
from ..scan.exposure import is_public, module_all
from .astutil import find_function
from .caller_facts import _call_at
from .replay import _no_network_prefix
from .sandbox import host_replay_problem, process_limits

CONFIRMED_PUBLIC = "confirmed_public"
CALLER_NOT_FOUND = "caller_not_found"
NOT_REPRODUCED = "not_reproduced"
DEFAULT_LEVELS = 2
MAX_PATHS = 6
RUN_SECONDS = 10
_NON_SCALAR = "<non-scalar; not captured>"
_SCALARS = (str, int, float, bool, type(None))


def _climb(graph: CallGraph, key: str, max_levels: int, exported: set[str] | None) -> list[list[CallSite]]:
    """Call chains, public function first, ending at ``key``; [] chain means the target is public itself."""
    paths: list[list[CallSite]] = []
    if is_public(graph.functions[key].qualname, exported):
        paths.append([])
    frontier: list[tuple[str, list[CallSite]]] = [(key, [])]
    for _ in range(max_levels):
        following: list[tuple[str, list[CallSite]]] = []
        for current, chain in frontier:
            for site in graph.callers(current):
                caller = graph.functions.get(site.caller)
                if caller is None or any(site.caller == s.caller for s in chain) or site.caller == key:
                    continue
                new_chain = [site, *chain]
                if is_public(caller.qualname, exported):
                    paths.append(new_chain)
                following.append((site.caller, new_chain))
        frontier = following[:MAX_PATHS * 4]
    return paths[:MAX_PATHS]


def _parameters(function: ast.FunctionDef | ast.AsyncFunctionDef) -> list[ast.arg]:
    return [*function.args.posonlyargs, *function.args.args]


def _default(function: ast.FunctionDef | ast.AsyncFunctionDef, name: str):
    args = function.args
    positional = _parameters(function)
    defaults = dict(zip([a.arg for a in positional[len(positional) - len(args.defaults):]], args.defaults))
    node = defaults.get(name)
    if node is None:
        raise KeyError(name)
    return ast.literal_eval(node)


def _carry_up(site: CallSite, tree: ast.Module, graph: CallGraph, values: dict) -> dict:
    """The caller's parameter values that make ``site`` pass ``values`` to the callee. Raises ValueError."""
    callee = graph.functions[site.callee]
    caller = graph.functions[site.caller]
    callee_def = find_function(tree, callee.qualname)
    caller_def = find_function(tree, caller.qualname)
    call = _call_at(tree, site)
    if callee_def is None or caller_def is None or call is None:
        raise ValueError("call site not found in the source")
    if "." in callee.qualname or "." in caller.qualname:
        raise ValueError("methods are not mapped (the receiver object is unknown)")
    if any(isinstance(a, ast.Starred) for a in call.args) or any(k.arg is None for k in call.keywords):
        raise ValueError("the call uses * or ** arguments")
    names = [a.arg for a in _parameters(callee_def)]
    passed = dict(zip(names, call.args))
    passed.update({k.arg: k.value for k in call.keywords if k.arg})
    caller_params = {a.arg for a in [*_parameters(caller_def), *caller_def.args.kwonlyargs]}
    result: dict = {}
    for name, value in values.items():
        node = passed.get(name)
        if node is None:
            try:
                same = _default(callee_def, name) == value
            except (KeyError, ValueError):
                same = False
            if not same:
                raise ValueError(f"the caller does not pass {name} and its default differs from the counterexample")
        elif isinstance(node, ast.Name) and node.id in caller_params:
            if node.id in result and result[node.id] != value:
                raise ValueError(f"the caller passes {node.id} for two inputs with different values")
            result[node.id] = value
        elif isinstance(node, ast.Constant):
            if type(node.value) is not type(value) or node.value != value:
                raise ValueError(f"the caller always passes {node.value!r} for {name}, not the counterexample value")
        else:
            raise ValueError(f"the caller passes an expression for {name}: {_shorten(ast.unparse(node))}")
    return result


def _public_arguments(function: ast.FunctionDef | ast.AsyncFunctionDef, values: dict) -> list:
    """Positional arguments for the public function: the carried values, else literal defaults."""
    if function.args.kwonlyargs or function.args.vararg or function.args.kwarg:
        raise ValueError("the public function has keyword-only, * or ** parameters")
    arguments = []
    for param in _parameters(function):
        if param.arg in values:
            arguments.append(values[param.arg])
            continue
        try:
            arguments.append(_default(function, param.arg))
        except (KeyError, ValueError):
            raise ValueError(f"the counterexample does not fix the parameter {param.arg} of the public function")
    return arguments


def run_public_call(source: str, function: str, arguments: list) -> dict:
    """Run ``function(*arguments)`` on the original source in a limited process, like the CPython replay."""
    problem = host_replay_problem(source)
    if problem:
        return {"status": "unavailable", "reason": f"not executed on host: {problem}"}
    worker = Path(__file__).with_name("public_entry_worker.py")
    try:
        with tempfile.TemporaryDirectory(prefix="llm-esbmc-public-") as temp:
            directory = Path(temp)
            (directory / "program.py").write_text(source, encoding="utf-8")
            (directory / "config.json").write_text(json.dumps({"function": function, "args": arguments}),
                                                   encoding="utf-8")
            run = subprocess.run([*_no_network_prefix(), sys.executable, "-I", "-S", str(worker), "result.json"],
                                 cwd=directory, env={}, capture_output=True, text=True, timeout=RUN_SECONDS,
                                 check=False, preexec_fn=process_limits(RUN_SECONDS))
            if run.returncode == 125:
                return {"status": "unavailable", "reason": "not executed: the host cannot confine the worker "
                                                          f"({run.stderr.strip()[:200]})"}
            output = directory / "result.json"
            if not output.exists():
                return {"status": "unavailable", "reason": "the call produced no result"}
            return json.loads(output.read_text(encoding="utf-8"))
    except (subprocess.TimeoutExpired, OSError, ValueError, TypeError):
        return {"status": "unavailable", "reason": "the call timed out or could not be run"}


def _render(function: str, arguments: list) -> str:
    return f"{function}({', '.join(repr(a) for a in arguments)})"


def _record(status: str, **extra) -> dict:
    return {"checked": True, "status": status, "call": "", "path": [], "reason": "", "levels": DEFAULT_LEVELS,
            "paths_tried": 0, "esbmc_caller_check": False, **extra}


def not_checkable(reason: str, max_levels: int = DEFAULT_LEVELS) -> dict:
    return _record(NOT_REPRODUCED, reason=reason, levels=max_levels)


def check_public_entry(graph: CallGraph, key: str | None, source: str, arguments: dict | None, exception: str,
                       *, max_levels: int = DEFAULT_LEVELS) -> dict:
    """The evidence record for one confirmed finding; see the module docstring for the three statuses."""
    base = {"levels": max_levels}
    if key is None or key not in graph.functions:
        return _record(CALLER_NOT_FOUND, reason="the target is not in the call graph", **base)
    try:
        tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return _record(NOT_REPRODUCED, reason="the source does not parse", **base)
    target = graph.functions[key]
    paths = _climb(graph, key, max_levels, module_all(source))
    if not paths:
        if not graph.callers(key):
            return _record(CALLER_NOT_FOUND, reason="the call graph shows no caller of the target", **base)
        return _record(NOT_REPRODUCED, reason=f"no public function within {max_levels} levels above the target",
                       **base)
    reasons: list[str] = []
    for chain in paths:
        names = [chain[0].caller if chain else key, *[s.callee for s in chain]]
        path = [graph.functions[k].qualname for k in names]
        try:
            if not isinstance(arguments, dict) or not arguments:
                raise ValueError("the replay recorded no input values")
            if any(not isinstance(v, (*_SCALARS, list, dict)) or v == _NON_SCALAR for v in arguments.values()):
                raise ValueError("an input is an object the replay could not record (only scalars, small lists "
                                 "and dicts are carried to a public call)")
            if any(graph.functions[k].file != target.file for k in names):
                raise ValueError("the chain crosses files; only the target's file is run")
            values = dict(arguments)
            for site in reversed(chain):
                values = _carry_up(site, tree, graph, values)
            public = graph.functions[names[0]]
            if "." in public.qualname:
                raise ValueError("the public entry is a method (the receiver object is unknown)")
            public_def = find_function(tree, public.qualname)
            if public_def is None:
                raise ValueError("the public function was not found in the source")
            call_arguments = _public_arguments(public_def, values)
        except ValueError as exc:
            reasons.append(f"{' -> '.join(path)}: {exc}")
            continue
        outcome = run_public_call(source, public.qualname, call_arguments)
        call = _render(public.qualname, call_arguments)
        if (outcome.get("status") == "raised" and outcome.get("exception_type") == exception
                and target.qualname.rsplit(".", 1)[-1] in outcome.get("frames", [])):
            return _record(CONFIRMED_PUBLIC, call=call, path=path, paths_tried=len(paths), **base)
        reasons.append(f"{call}: " + (outcome.get("reason") or (
            f"raised {outcome.get('exception_type')}" if outcome.get("status") == "raised" else "did not raise")
            + f", expected {exception} inside {target.qualname}"))
    return _record(NOT_REPRODUCED, paths_tried=len(paths), reason="; ".join(reasons)[:600], **base)
