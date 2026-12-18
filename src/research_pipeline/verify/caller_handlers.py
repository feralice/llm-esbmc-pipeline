"""Do the callers of a confirmed failure handle that exception? Evidence only, never a verdict.

Two real cases from the botocore scan (18/12/2026) motivated it:
  * ``TokenDecoder._path_get`` raises KeyError; its caller ``PageIterator._parse_starting_token`` wraps the call in
    ``try ... except (ValueError, TypeError)``: the author expected bad input there and missed this exception. That
    pointed at a real bug (reported as boto/botocore#3917). On the same scan it also flagged
    ``ServiceModel._get_metadata_property``, whose failing input (``metadata`` None) the harness made up: a reason to
    read the case first, not a proof.
  * a failure that a caller catches (``except Exception``) is not seen by whoever calls the public API.

For each chain of callers (up to ``max_levels`` above the target, from the repository call graph) this looks at the
``try`` blocks whose body holds the call and at their ``except`` clauses. Statuses:
  * ``escapes_handler``: some caller has a ``try`` around the call whose handlers are all known and none catches the
    exception, and nothing above it on that chain catches it;
  * ``caught_by_caller``: every chain reaches a handler that catches it;
  * ``partly_caught``: some chains catch it, others do not;
  * ``unclear_handler``: a handler names a class whose relation to the exception is unknown here (a project class);
  * ``no_handler``: no ``try`` around any call on the chains looked at;
  * ``no_caller``: the call graph shows no caller.
Limits: only calls the graph resolves are followed (a call through a parameter or a registered callback is not), so
``no_handler`` does not mean that nobody catches the exception.
"""

from __future__ import annotations

import ast
import builtins
from pathlib import Path

from ..scan.callgraph import CallGraph, CallSite
from .astutil import find_function

ESCAPES_HANDLER = "escapes_handler"
CAUGHT = "caught_by_caller"
PARTLY_CAUGHT = "partly_caught"
UNCLEAR = "unclear_handler"
NO_HANDLER = "no_handler"
NO_CALLER = "no_caller"
DEFAULT_LEVELS = 4
MAX_CHAINS = 12


def catches(exception: str, handlers: list[str]) -> bool | None:
    """Does an ``except`` clause naming ``handlers`` ([] is a bare ``except``) catch ``exception``? None: unknown."""
    if not handlers:
        return True
    raised = getattr(builtins, exception, None)
    unknown = False
    for name in handlers:
        short = name.rsplit(".", 1)[-1]
        if short == exception:
            return True
        caught = getattr(builtins, name, None) if "." not in name else None
        if (isinstance(raised, type) and issubclass(raised, BaseException) and isinstance(caught, type)
                and issubclass(caught, BaseException)):
            if issubclass(raised, caught):
                return True
            continue
        # A built-in exception raised as such is caught only by itself or a built-in base class: a project class
        # (even a subclass of it) does not catch it. A project exception's bases are not known here.
        unknown = unknown or not (isinstance(raised, type) and issubclass(raised, BaseException))
    return None if unknown else False


def _handler_names(handler: ast.ExceptHandler) -> list[str]:
    if handler.type is None:
        return []
    nodes = handler.type.elts if isinstance(handler.type, ast.Tuple) else [handler.type]
    return [ast.unparse(node) for node in nodes]


def _enclosing_handlers(function: ast.AST, line: int) -> list[list[list[str]]]:
    """The ``try`` blocks of ``function`` (its own body, not nested definitions) whose body holds ``line``, innermost
    first; each as the list of its ``except`` clauses (names)."""
    found: list[tuple[int, list[list[str]]]] = []
    pending = list(ast.iter_child_nodes(function))
    while pending:
        node = pending.pop()
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            continue
        if isinstance(node, (ast.Try, getattr(ast, "TryStar", ast.Try))) and node.body:
            start, end = node.body[0].lineno, node.body[-1].end_lineno or node.body[-1].lineno
            if start <= line <= end and node.handlers:
                found.append((start, [_handler_names(h) for h in node.handlers]))
        pending.extend(ast.iter_child_nodes(node))
    return [clauses for _, clauses in sorted(found, key=lambda item: -item[0])]


class _Sources:
    def __init__(self, graph: CallGraph) -> None:
        self.graph, self.trees = graph, {}

    def function(self, key: str) -> ast.AST | None:
        node = self.graph.functions.get(key)
        if node is None:
            return None
        if node.file not in self.trees:
            lines = self.graph.sources.get(node.file)
            try:
                text = "\n".join(lines) if lines is not None else (
                    Path(node.file) if Path(node.file).is_absolute() else self.graph.root / node.file).read_text(
                    encoding="utf-8")
                self.trees[node.file] = ast.parse(text)
            except (OSError, SyntaxError, ValueError, RecursionError):
                self.trees[node.file] = None
        tree = self.trees[node.file]
        return find_function(tree, node.qualname) if tree is not None else None


def _site_record(graph: CallGraph, site: CallSite, clauses: list[list[list[str]]], outcome: str) -> dict:
    return {"caller": graph.functions[site.caller].qualname, "line": site.line, "outcome": outcome,
            "handlers": [name for block in clauses for clause in block for name in (clause or ["<bare except>"])]}


def caller_handlers(graph: CallGraph, key: str | None, exception: str, *, max_levels: int = DEFAULT_LEVELS) -> dict:
    base = {"checked": True, "levels": max_levels, "exception": exception}
    if not key or key not in graph.functions or not graph.callers(key):
        return {**base, "status": NO_CALLER, "sites": []}
    sources = _Sources(graph)
    chain_outcomes: list[str] = []
    sites: list[dict] = []
    frontier: list[tuple[str, tuple[str, ...], bool]] = [(key, (key,), False)]
    for _ in range(max_levels):
        following = []
        for current, seen, missed in frontier:
            callers = graph.callers(current)
            if not callers:
                chain_outcomes.append(ESCAPES_HANDLER if missed else NO_HANDLER)
            for site in callers:
                if site.caller in seen:
                    continue
                function = sources.function(site.caller)
                clauses = _enclosing_handlers(function, site.line) if function is not None else []
                verdicts = [catches(exception, names) for block in clauses for names in block]
                if True in verdicts:
                    sites.append(_site_record(graph, site, clauses, "caught"))
                    chain_outcomes.append(CAUGHT)
                elif None in verdicts:
                    sites.append(_site_record(graph, site, clauses, "unclear"))
                    chain_outcomes.append(UNCLEAR)
                else:
                    if clauses:
                        sites.append(_site_record(graph, site, clauses, "escapes"))
                    following.append((site.caller, (*seen, site.caller), missed or bool(clauses)))
        frontier = following[:MAX_CHAINS]
    chain_outcomes += [ESCAPES_HANDLER if missed else NO_HANDLER for _, _, missed in frontier]
    if ESCAPES_HANDLER in chain_outcomes:
        status = ESCAPES_HANDLER
    elif chain_outcomes and all(o == CAUGHT for o in chain_outcomes):
        status = CAUGHT
    elif CAUGHT in chain_outcomes:
        status = PARTLY_CAUGHT
    elif UNCLEAR in chain_outcomes:
        status = UNCLEAR
    else:
        status = NO_HANDLER
    return {**base, "status": status, "sites": sites[:MAX_CHAINS]}
