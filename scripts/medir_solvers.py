"""Which ESBMC solver decides more programs, and how fast (idea B24).

    python scripts/medir_solvers.py ESBMC TASK_DIR OUT.json [--solvers z3,cvc5] [--unwind 10] [--timeout 20] [--jobs 4]

Runs ``ESBMC --unwind N --timeout Ts [--SOLVER] file.py`` for every ``*.py`` in TASK_DIR (the task files of the
SV-COMP Python set work: one ``.py`` per task) and every solver, and writes one row per pair plus a summary.
"Decided" means safe or violation found; unknown, timeout, a missing solver and crashes are not decided.
It runs no language model and reads the programs only through ESBMC (it never executes them in Python).
Written with Claude Code on 11/12/2026; not yet used on a real set.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

DECIDED = {"seguro", "violacao"}


def verdict_of(output: str, returncode: int) -> str:
    if "has not been built" in output:
        return "solver_ausente"
    if "VERIFICATION SUCCESSFUL" in output:
        return "seguro"
    if "VERIFICATION FAILED" in output:
        return "violacao"
    if "Timed out" in output:
        return "tempo_esgotado"
    if "VERIFICATION UNKNOWN" in output:
        return "desconhecido"
    return "erro"


def run_one(esbmc: list[str], task: Path, solver: str, unwind: int, timeout: int, extra: list[str] | None = None) -> dict:
    bound = ["--unwind", str(unwind)] if unwind else []
    flags = [*bound, "--timeout", f"{timeout}s", *(extra or []), *([f"--{solver}"] if solver != "padrao" else [])]
    start = time.monotonic()
    try:
        done = subprocess.run([*esbmc, task.name, *flags], cwd=task.parent, capture_output=True, text=True,
                              timeout=timeout + 30, check=False)
        verdict = verdict_of(done.stdout + done.stderr, done.returncode)
    except subprocess.TimeoutExpired:
        verdict = "tempo_esgotado"
    return {"task": task.name, "solver": solver, "verdict": verdict, "seconds": round(time.monotonic() - start, 2)}


def summarize(rows: list[dict]) -> dict:
    out: dict[str, dict] = {}
    for row in rows:
        item = out.setdefault(row["solver"], {"tarefas": 0, "decididas": 0, "tempo_total": 0.0})
        item["tarefas"] += 1
        item["decididas"] += row["verdict"] in DECIDED
        item["tempo_total"] = round(item["tempo_total"] + row["seconds"], 2)
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("esbmc")
    parser.add_argument("task_dir")
    parser.add_argument("out")
    parser.add_argument("--solvers", default="padrao,z3")
    parser.add_argument("--unwind", type=int, default=10)
    parser.add_argument("--timeout", type=int, default=20)
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--extra", default="", help="more ESBMC options; use with --unwind 0 to drop --unwind")
    args = parser.parse_args()
    tasks = sorted(Path(args.task_dir).glob("*.py"))
    solvers = args.solvers.split(",")
    jobs = [(task, solver) for task in tasks for solver in solvers]
    with ThreadPoolExecutor(args.jobs) as pool:
        rows = list(pool.map(lambda j: run_one([args.esbmc], j[0], j[1], args.unwind, args.timeout, args.extra.split()), jobs))
    summary = summarize(rows)
    Path(args.out).write_text(json.dumps({"config": vars(args), "summary": summary, "rows": rows}, indent=1,
                                         ensure_ascii=False), encoding="utf-8")
    for solver, item in summary.items():
        print(f"{solver:12} decididas {item['decididas']}/{item['tarefas']}  tempo total {item['tempo_total']} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
