"""Runs ONE public call on the original source, in its own process (idea B5, see public_entry.py).

Reads program.py and config.json from the working directory and writes the outcome to the file named in argv[1].
It is started by ``public_entry.run_public_call`` with no network, no environment and CPU/memory limits, after
``sandbox.host_replay_problem`` accepted the source.
"""

from __future__ import annotations

import contextlib
import io
import json
import sys
import traceback


def main() -> None:
    config = json.load(open("config.json", encoding="utf-8"))
    source = open("program.py", encoding="utf-8").read()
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


main()
