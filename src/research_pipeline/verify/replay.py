"""Validate under CPython using the generated program before compatibility rewrites."""

from __future__ import annotations

import ast
import functools
import json
import re
import shutil
import struct
import subprocess
import sys
import tempfile
from dataclasses import asdict, dataclass
from pathlib import Path

from .sandbox import host_replay_problem, process_limits

from .render import Program


@dataclass(frozen=True)
class ReplayVerdict:
    status: str  # reproduced | property_violated | other_failure | not_reproduced | unavailable
    exception_type: str = ""
    line: int | None = None
    runs: int = 0
    reason: str = ""
    inputs: list | None = None  # the nondet values of the run, in call order
    message: str = ""
    raised_at: int | None = None  # innermost line of the program in the traceback
    target_range: tuple[int, int] | None = None  # the target function's lines in the replayed program
    draws: list | None = None  # "function:intrinsic" of each nondet call, in call order
    arguments: dict | None = None  # primitive arguments observed on entry to the target

    def to_dict(self) -> dict:
        return asdict(self)


# A module-level state has no "function" part.
_STATE = re.compile(r"^State \d+ .*?(?:\bfunction (\S+) )?thread", re.M)
# The value as printed, then its bits: floats print rounded (-0.000000), so their bits are decoded.
_NUMBER = re.compile(r"^\s+[\w.\[\]]+ = (-?\d+(?:\.\d+)?(?:e[+-]?\d+)?) \(([01 ]+)\)", re.M)


def _number(text: str, bits: str) -> tuple[str, int | float]:
    raw = bits.replace(" ", "")
    if "." in text or "e" in text:
        if len(raw) == 64:
            return "float", struct.unpack(">d", int(raw, 2).to_bytes(8, "big"))[0]
        return "float", float(text)
    return "int", int(text)
_MAX_SEEDS = 8


def counterexample_seeds(output: str, driver: str | None) -> dict[str, list]:
    """Numbers ESBMC's counterexamples give the driver's inputs (any function's when ``driver`` is
    None): replay tries them before its small defaults. They only steer the search; a confirmation
    still needs CPython to raise at the target."""
    seeds: dict[str, list] = {"int": [], "float": []}
    states = list(_STATE.finditer(output))
    for state, following in zip(states, [*states[1:], None]):
        if driver is not None and state.group(1) != driver:
            continue
        block = output[state.end():following.start() if following else len(output)]
        for text, bits in _NUMBER.findall(block):
            kind, value = _number(text, bits)
            if value not in seeds[kind] and len(seeds[kind]) < _MAX_SEEDS:
                seeds[kind].append(value)
    return seeds


_MAX_CONSTANTS = 6


def string_constants(source: str, target_range: tuple[int, int]) -> list[str]:
    """Short string literals of the target, docstring aside: the values its comparisons and searches
    look for, which the small default domain never produces."""
    first, last = target_range
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    docstrings = {id(node.body[0].value) for node in ast.walk(tree)
                  if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.body
                  and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant)}
    found: list[str] = []
    for node in ast.walk(tree):
        if (isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docstrings
                and first <= node.lineno <= last and 0 < len(node.value) <= 30 and node.value not in found):
            found.append(node.value)
    constants = sorted(found, key=lambda text: (len(text), text))[:_MAX_CONSTANTS]
    # A search such as `'ls' in s` is broken by a text that contains the constant without being it.
    variants = [v for c in constants for v in (f"x{c}", f"{c}x", f"{c} x") if v not in constants]
    return [*constants, *variants]


_MAX_PROPERTY_CONSTANTS = 6


def property_constants(source: str, property_line: int) -> dict[str, list]:
    """The texts and numbers the driver compares with: its property and its assumptions. A property about one input
    (``script != 'git push -- origin push' or ...``) is only tested when that very input is drawn."""
    found: dict[str, list] = {"str": [], "int": [], "float": []}
    if not property_line:
        return found
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return found
    driver = next((n for n in tree.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                   and n.lineno <= property_line <= (n.end_lineno or n.lineno)), None)
    for node in ast.walk(driver) if driver is not None else ():
        value = node.value if isinstance(node, ast.Constant) else None
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub) and isinstance(node.operand, ast.Constant) \
                and type(node.operand.value) in (int, float):
            value = -node.operand.value
        kept = found.get(type(value).__name__)
        if kept is not None and value not in kept and len(kept) < _MAX_PROPERTY_CONSTANTS and len(str(value)) <= 200:
            kept.append(value)
    return found


_UNSHARE = ("unshare", "--user", "--map-root-user", "--net")


@functools.lru_cache(maxsize=1)
def network_isolation() -> tuple[tuple[str, ...], str]:
    """The prefix that runs a child in a new network namespace, and why it is empty when the host refuses one
    (no ``unshare``, unprivileged user namespaces off). Probed once per process; the answer goes into the scan's
    record (S2), because a replay without it can reach the network."""
    if shutil.which("unshare") is None:
        reason = "unshare não encontrado"
    else:
        try:
            probe = subprocess.run([*_UNSHARE, "true"], capture_output=True, text=True, timeout=10, check=False)
        except (OSError, subprocess.TimeoutExpired) as exc:
            reason = f"unshare falhou: {exc}"
        else:
            if probe.returncode == 0:
                return _UNSHARE, ""
            reason = f"unshare saiu com {probe.returncode}: {(probe.stderr or '').strip()[:200]}"
    print(f"Aviso: replays e chamadas públicas rodam SEM isolamento de rede ({reason}).", file=sys.stderr)
    return (), reason


def _no_network_prefix() -> tuple[str, ...]:
    """Run the replay in a new network namespace when the host allows it (unprivileged unshare)."""
    return network_isolation()[0]


def concrete_replay(program: Program, function: str, *, max_runs: int = 400,
                    timeout_seconds: int = 20, seeds: dict[str, list] | None = None,
                    seeds_only: bool = False, random_runs: int = 0, seed: int = 0,
                    inputs: list | None = None,
                    capture_containers: bool = False) -> ReplayVerdict:
    """``seeds_only`` runs ESBMC's counterexample values alone: a reproduction then shows those inputs,
    not a search of its own, break the program. ``inputs`` runs exactly that value sequence once."""
    if seeds_only and not any((seeds or {}).values()):
        return ReplayVerdict("unavailable", reason="no counterexample values to replay")
    if program.replay_source is None and any(t.startswith("compat_") for t in program.transforms):
        return ReplayVerdict("unavailable", reason="rewritten program has no preserved replay source")
    source = program.source if program.replay_source is None else program.replay_source
    problem = host_replay_problem(source)
    if problem:
        return ReplayVerdict("unavailable", reason=f"not executed on host: {problem}")
    limits = process_limits(timeout_seconds)
    worker = Path(__file__).with_name("replay_worker.py")
    spans = program.target_spans if program.replay_target_spans is None else program.replay_target_spans
    target_range = program.target_range if program.replay_target_range is None else program.replay_target_range
    property_line = program.property_line if program.replay_property_line is None else program.replay_property_line
    config = {"function": function, "spans": spans, "range": target_range,
              "max_runs": max_runs, "deadline_seconds": max(1, timeout_seconds - 3), "seeds": seeds or {},
              "seeds_only": seeds_only, "random_runs": random_runs, "seed": seed,
              "inputs": inputs, "capture_containers": capture_containers, "str_constants": string_constants(source, tuple(target_range)),
              "property_line": property_line, "property_constants": property_constants(source, property_line)}
    try:
        with tempfile.TemporaryDirectory(prefix="llm-esbmc-verify-") as temp_dir:
            directory = Path(temp_dir)
            (directory / "program.py").write_text(source, encoding="utf-8")
            (directory / "config.json").write_text(json.dumps(config), encoding="utf-8")
            output = directory / "result.json"
            completed = subprocess.run(
                [*_no_network_prefix(), sys.executable, "-I", "-S", str(worker), "program.py", "config.json",
                 str(output)],
                cwd=directory, env={}, capture_output=True, text=True,
                timeout=timeout_seconds, check=False, preexec_fn=limits,
            )
            if not output.exists():
                return ReplayVerdict("unavailable", reason=(completed.stderr or "no result")[-500:])
            data = json.loads(output.read_text(encoding="utf-8"))
    except subprocess.TimeoutExpired:
        return ReplayVerdict("unavailable", reason="replay timed out")
    line = data.get("line")
    inside = isinstance(line, int) and any(start <= line <= end for start, end in spans) and (
        not target_range[1] or target_range[0] <= line <= target_range[1])
    if data.get("status") == "reproduced" and not inside:
        # The worker shares its process with the program it runs: a claim outside the target is not trusted.
        return ReplayVerdict("unavailable", reason=f"replay reported line {line} outside the hypothesis")
    if data.get("status") == "property_violated" and line != property_line:
        return ReplayVerdict("unavailable", reason=f"replay reported a property violation at line {line}, "
                                                   "not at the property")
    return ReplayVerdict(
        status=str(data["status"]),
        exception_type=str(data.get("exception_type", "")),
        line=data.get("line"),
        runs=int(data.get("runs", 0)),
        reason=str(data.get("reason", "")),
        inputs=data.get("inputs"),
        message=str(data.get("message", "")),
        raised_at=data.get("raised_at"),
        target_range=tuple(target_range),
        draws=data.get("draws"),
        arguments=data.get("arguments"),
    )
