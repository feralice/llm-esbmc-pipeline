"""Where in a harness does an ESBMC conversion error come from?

Pure functions over the text of a program already generated. ``locate_origin`` blanks one part at a
time (the target body, the real code, the driver) and asks the converter whether ESBMC then accepts
the program; the first part whose removal fixes it is the origin. The converter is injected so tests
do not need the binary.
"""

from __future__ import annotations

import ast
import subprocess
import tempfile
from pathlib import Path
from typing import Callable

# Receives the text of a program; returns None if ESBMC converts it, else the error message.
Converter = Callable[[str], str | None]

ORIGINS = ("converts", "target_body", "real_dependency", "driver", "generated_or_declarations", "target_not_found")

_Function = ast.FunctionDef | ast.AsyncFunctionDef
_GENERATED_CLASS_PREFIXES = ("_Opaque", "_Obj_", "_ns_", "_esbmc")
_DRIVER = "_esbmc_main"


def _uses_generated_name(node: ast.AST) -> bool:
    return any(isinstance(n, ast.Name) and (n.id == "_stub_value" or n.id.startswith("_field_"))
               for n in ast.walk(node))


def is_generated(node: _Function | ast.ClassDef) -> bool:
    """True for code the pipeline wrote (stubs, opaque classes, the driver); everything else is real."""
    if isinstance(node, ast.ClassDef):
        return node.name.startswith(_GENERATED_CLASS_PREFIXES)
    return node.name.startswith("_esbmc") or _uses_generated_name(node)


def _blank(node: _Function) -> None:
    node.body = [ast.Pass()]


def find_function(body: list[ast.stmt], parts: list[str]) -> _Function | None:
    for stmt in body:
        if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and stmt.name == parts[0]:
            if len(parts) == 1:
                return stmt if not isinstance(stmt, ast.ClassDef) else None
            return find_function(stmt.body, parts[1:])
    return None


def blank_function(source: str, qualified_name: str) -> str | None:
    """The program with the body of ``Outer.Inner.method`` replaced by ``pass``; None if not found."""
    tree = ast.parse(source)
    node = find_function(tree.body, qualified_name.split("."))
    if node is None:
        return None
    _blank(node)
    return ast.unparse(ast.fix_missing_locations(tree))


def _blank_in(body: list[ast.stmt], *, also_driver: bool) -> None:
    for stmt in body:
        if isinstance(stmt, ast.ClassDef):
            if not is_generated(stmt):
                _blank_in(stmt.body, also_driver=also_driver)
        elif isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
            if stmt.name == _DRIVER:
                if also_driver:
                    _blank(stmt)
            elif not is_generated(stmt):
                _blank(stmt)


def blank_real_code(source: str, *, also_driver: bool) -> str:
    """The program with every real function body replaced by ``pass``; generated code stays."""
    tree = ast.parse(source)
    _blank_in(tree.body, also_driver=also_driver)
    return ast.unparse(ast.fix_missing_locations(tree))


def locate_origin(source: str, target: str, convert: Converter) -> str:
    """First part of the program whose removal makes ESBMC accept it (one of ``ORIGINS``)."""
    if convert(source) is None:
        return "converts"
    without_target = blank_function(source, target)
    if without_target is None:
        return "target_not_found"
    if convert(without_target) is None:
        return "target_body"
    if convert(blank_real_code(source, also_driver=False)) is None:
        return "real_dependency"
    if convert(blank_real_code(source, also_driver=True)) is None:
        return "driver"
    return "generated_or_declarations"


def esbmc_converter(command: list[str], work_dir: Path, timeout: int = 120) -> Converter:
    """Converter that runs ``command <file> --goto-functions-only`` on the program text."""
    def convert(source: str) -> str | None:
        work_dir.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", suffix=".py", dir=work_dir, delete=False) as handle:
            handle.write(source)
            path = Path(handle.name)
        try:
            done = subprocess.run([*command, str(path), "--goto-functions-only"],
                                  capture_output=True, text=True, timeout=timeout, check=False)
        except subprocess.TimeoutExpired:
            return "TIMEOUT"
        finally:
            path.unlink(missing_ok=True)
        if done.returncode < 0:
            return "CRASH"
        text = done.stdout + done.stderr
        if "ERROR: " in text:
            return text.split("ERROR: ", 1)[1].splitlines()[0].strip()
        return None
    return convert
