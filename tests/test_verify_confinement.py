"""Regressions for the boundary around untrusted Python, without running an LLM."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from research_pipeline.verify.sandbox import host_replay_problem


def _unavailable(reason):
    if os.environ.get("CI"):
        pytest.fail(f"kernel boundary not exercised in CI: {reason}")
    pytest.skip(reason)


def _environment():
    return {**os.environ, "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src")}


@pytest.mark.parametrize("source", [
    "import random\nself = random\nx = self.__dict__['_os']\n",
    "from random import __builtins__ as b\n",
    "x = getattr(generator, 'gi_frame')\n",
    "x = getattr(frame, 'f_builtins')\n",
    "from random import *\n",
    "import enum\nx = enum.bltns.eval\n",
    "from re import enum\nx = enum.bltns.open\n",
    "import random\nclass A:\n    def f(self):\n        return self.__dict__\nx = A.f(random)['_os']\n",
    "import os\nx = os\ny = x.system\n",
    "import random\ng = getattr\nx = g(random, '_os')\n",
    "import os\nos.environ['A'], b = '1', 2\n",
    "import os\ne = os.environ\ne['A'] = '1'\n",
    "import typing\ndef f(x: \"__import__('os').getcwd()\"): pass\ntyping.get_type_hints(f)\n",
    "from typing import get_type_hints\ndef f(x: 'int'): pass\nget_type_hints(f)\n",
    "from typing import ForwardRef\nForwardRef('1+1')._evaluate(None, None, frozenset())\n",
    "import inspect\n",
])
def test_indirect_access_to_host_objects_is_rejected(source):
    assert host_replay_problem(source)


def test_instance_dict_is_rejected_even_inside_a_method():
    assert host_replay_problem("class A:\n    def f(self):\n        return list(self.__dict__)\n")


def test_kernel_boundary_preserves_external_files_and_allows_local_results(tmp_path):
    sentinel = tmp_path / "sentinel.txt"
    sentinel.write_text("preserve this")
    scratch = tmp_path / "worker"
    scratch.mkdir()
    script = """
import json, os, sys
from pathlib import Path
from research_pipeline.verify.confinement import IsolationUnavailable, confine_writes
outside, work = Path(sys.argv[1]), Path(sys.argv[2])
try:
    confine_writes(work)
except IsolationUnavailable as exc:
    print(json.dumps({'unavailable': str(exc)}))
    raise SystemExit(0)
blocked = []
for operation in (
    lambda: outside.write_text('changed'),
    lambda: os.truncate(outside, 0),
    lambda: outside.unlink(),
    lambda: outside.chmod(0),
    lambda: outside.rename(work / 'stolen'),
    lambda: (outside.parent / 'unexpected').mkdir(),
):
    try:
        operation()
    except OSError:
        blocked.append(True)
    else:
        blocked.append(False)
(work / 'result.json').write_text(json.dumps(blocked))
print(json.dumps({'blocked': blocked}))
"""
    done = subprocess.run([sys.executable, "-c", script, str(sentinel), str(scratch)],
                          capture_output=True, text=True, check=True, env=_environment())
    data = json.loads(done.stdout)
    if "unavailable" in data:
        _unavailable(data["unavailable"])
    assert data["blocked"] == [True] * 6
    assert sentinel.read_text() == "preserve this"
    assert not (tmp_path / "unexpected").exists()
    assert json.loads((scratch / "result.json").read_text()) == [True] * 6


def test_unsupported_isolation_fails_before_changing_process(monkeypatch, tmp_path):
    from research_pipeline.verify import confinement

    monkeypatch.setattr(confinement.sys, "platform", "unsupported")
    with pytest.raises(confinement.IsolationUnavailable, match="Linux"):
        confinement.confine_writes(tmp_path)


def test_real_module_import_cannot_write_outside_the_worker(tmp_path):
    from research_pipeline.verify.differential import differential
    from research_pipeline.verify.hypothesis import BugHypothesis

    sentinel = tmp_path / "sentinel.txt"
    sentinel.write_text("original")
    source = f"from pathlib import Path\nPath({str(sentinel)!r}).write_text('changed')\n\ndef f(x):\n    return 1 // x\n"
    original = tmp_path / "original.py"
    original.write_text(source)
    harness = "def f(x: int):\n    return 1 // x\n\ndef main():\n    x: int = nondet_int()\n    f(x)\n\nmain()\n"
    result = differential(harness, source, BugHypothesis(str(original), "f", "1 // x"),
                          {"int": [0]}, runs=1, original_path=original)
    assert sentinel.read_text() == "original"
    assert result.level == "stubs"
    assert "PermissionError" in result.reason or "isolation" in result.reason


def test_replay_worker_records_unavailable_if_isolation_cannot_start(monkeypatch, tmp_path):
    from research_pipeline.verify import confinement, replay_worker

    def unavailable(directory):
        raise confinement.IsolationUnavailable("test isolation unavailable")

    monkeypatch.setattr(replay_worker, "confine_writes", unavailable)
    program = tmp_path / "program.py"
    program.write_text("raise AssertionError('must not execute')\n")
    config = tmp_path / "config.json"
    config.write_text('{}')
    output = tmp_path / "output.json"
    replay_worker.main(str(program), str(config), str(output))
    data = json.loads(output.read_text())
    assert data["status"] == "unavailable"
    assert "isolation" in data["reason"]


def test_confined_worker_cannot_signal_its_parent(tmp_path):
    script = """
import os, signal, sys
from pathlib import Path
from research_pipeline.verify.confinement import IsolationUnavailable, confine_writes
parent = os.getppid()
try:
    confine_writes(Path(sys.argv[1]))
except IsolationUnavailable:
    raise SystemExit(77)
blocked = []
try:
    os.kill(parent, 0)
except PermissionError:
    blocked.append(True)
else:
    blocked.append(False)
if hasattr(os, 'pidfd_open') and hasattr(signal, 'pidfd_send_signal'):
    fd = os.pidfd_open(parent)
    try:
        try:
            signal.pidfd_send_signal(fd, 0)
        except PermissionError:
            blocked.append(True)
        else:
            blocked.append(False)
    finally:
        os.close(fd)
print(all(blocked))
"""
    done = subprocess.run([sys.executable, "-c", script, str(tmp_path)], capture_output=True,
                          text=True, check=False, env=_environment())
    if done.returncode == 77:
        _unavailable("OS isolation unavailable")
    assert done.returncode == 0, done.stderr
    assert done.stdout.strip() == "True"


def test_public_entry_worker_cannot_write_outside_its_directory(tmp_path):
    # A source that got past host_replay_problem (e.g. a string annotation evaluated by typing.get_type_hints)
    # must still not touch files outside the worker's directory.
    sentinel = tmp_path / "sentinel.txt"
    sentinel.write_text("preserve this")
    work = tmp_path / "work"
    work.mkdir()
    (work / "program.py").write_text(
        f"def go():\n    open({str(sentinel)!r}, 'w').write('changed')\n", encoding="utf-8")
    (work / "config.json").write_text(json.dumps({"function": "go", "args": []}), encoding="utf-8")
    worker = Path(__file__).resolve().parents[1] / "src/research_pipeline/verify/public_entry_worker.py"
    run = subprocess.run([sys.executable, "-I", "-S", str(worker), "result.json"], cwd=work, env={},
                         capture_output=True, text=True, timeout=30)
    if run.returncode == 125:
        _unavailable(run.stderr.strip())
    assert sentinel.read_text() == "preserve this"
    outcome = json.loads((work / "result.json").read_text())
    assert outcome["status"] == "raised" and outcome["exception_type"] == "PermissionError"
