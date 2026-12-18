"""Runs ONE public call on the original source, in its own process (idea B5, see public_entry.py).

Reads program.py and config.json from the working directory and writes the outcome to the file named in argv[1].
It is started by ``public_entry.run_public_call`` with no network, no environment and CPU/memory limits, after
``sandbox.host_replay_problem`` accepted the source. Like the other workers it confines itself first (Landlock writes
only below its directory, seccomp: no new processes, no host connections), because the source filter alone can be
bypassed (a string annotation evaluated by ``typing.get_type_hints`` runs code it never saw). Exit code 125 when the
host cannot confine it; the caller then reports the call as not run.
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import traceback
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from confinement import IsolationUnavailable, confine_writes  # noqa: E402


def main() -> int:
    with open("config.json", encoding="utf-8") as handle:
        config = json.load(handle)
    with open("program.py", encoding="utf-8") as handle:
        source = handle.read()
    try:
        confine_writes(Path.cwd())
    except IsolationUnavailable as exc:
        print(f"worker isolation unavailable: {exc}", file=sys.stderr)
        return 125
    outcome: dict = {"status": "no_exception"}
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            namespace: dict = {"__name__": "__public_entry__"}
            exec(compile(source, "<program>", "exec"), namespace)
            namespace[config["function"]](*config["args"])
    except BaseException as exc:  # the program under test may raise anything
        frames = [f.name for f in traceback.extract_tb(exc.__traceback__) if f.filename == "<program>"]
        outcome = {"status": "raised", "exception_type": type(exc).__name__, "frames": frames}
    with open(sys.argv[1], "w", encoding="utf-8") as handle:
        json.dump(outcome, handle)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
