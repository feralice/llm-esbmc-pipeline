"""Does an ``except`` clause catch a given exception? One answer for the whole pipeline.

Used by the HANDLED_BY_CALLER verdict (``outcome.handles``), by the caller facts (``caller_facts._caught_at``) and by
the caller-handler evidence (``caller_handlers``). Before 18/12/2026 each had its own rule, and they disagreed:
  * a non-built-in exception (``JSONDecodeError``, a project class) never counted as handled, even under a bare
    ``except`` or an ``except`` with its own name (idea B1);
  * ``except requests.ConnectionError`` was cut to ``ConnectionError`` and taken for the built-in one, which it does
    not catch (``requests.ConnectionError`` derives from ``IOError``; a built-in ``ConnectionError`` is not one).

``exception`` is the short class name the replay or ESBMC reported (``KeyError``). Handler names are written as in the
source (``ValueError``, ``json.JSONDecodeError``, ``requests.ConnectionError``); ``[]`` is a bare ``except``.
Answers: True (caught), False (not caught), None (cannot tell from names alone).
Limits: names are not resolved through imports, so ``from requests import ConnectionError`` followed by
``except ConnectionError`` is still read as the built-in class.
"""

from __future__ import annotations

import builtins
import importlib
import sys


def _builtin_exception(name: str) -> type[BaseException] | None:
    value = getattr(builtins, name, None)
    return value if isinstance(value, type) and issubclass(value, BaseException) else None


def _stdlib_alias(dotted: str) -> type[BaseException] | None:
    """``socket.timeout``, ``os.error``, ``concurrent.futures.TimeoutError``: standard-library names that are (or
    derive from) a built-in exception. Only standard-library modules are imported, never the project's."""
    module_name, _, attr = dotted.rpartition(".")
    if module_name.split(".")[0] not in sys.stdlib_module_names:
        return None
    try:
        value = getattr(importlib.import_module(module_name), attr, None)
    except Exception:  # an optional stdlib module may be missing on this host
        return None
    return value if isinstance(value, type) and issubclass(value, BaseException) else None


def catches(exception: str, handlers: list[str] | tuple[str, ...] | frozenset[str]) -> bool | None:
    """Does one ``except`` clause (or the union of the clauses around a call) naming ``handlers`` catch
    ``exception``? ``[]`` is a bare ``except``."""
    if not handlers:
        return True
    raised = _builtin_exception(exception)
    unknown = False
    for name in handlers:
        if name in ("BaseException", "builtins.BaseException"):
            return True
        short = name.rsplit(".", 1)[-1]
        dotted = "." in name and not name.startswith("builtins.")
        caught = _stdlib_alias(name) if dotted else _builtin_exception(short)
        if raised is not None:
            # A built-in exception raised as such: caught by itself or a built-in base class (or a stdlib alias of
            # one). A project or library class, even one named like it, does not catch it.
            if caught is not None and issubclass(raised, caught):
                return True
            continue
        # A non-built-in exception: caught by its own name; its bases are unknown here, so even ``except Exception``
        # stays unknown (a verdict must not hide a failure on a guess about the class hierarchy).
        if short == exception:
            return True
        unknown = True
    return None if unknown else False


def handled(exception: str, handlers: frozenset[str]) -> bool:
    """For a verdict: True only when the names show the exception is caught. No handler at all is not caught."""
    return bool(handlers) and catches(exception, handlers) is True
