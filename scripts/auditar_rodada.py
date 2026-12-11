"""Where each of the 47 bugs stopped in a round, with the rule written in code (plan item 27).

    python scripts/auditar_rodada.py RUN_DIR [GROUND_TRUTH]

A hypothesis belongs to a bug when it is in the same file and in one of the functions of the bug
(the unit of the PGENE601 report: "right function"). Each bug is counted once, at the most advanced
stage that any of its hypotheses reached.

STATE (07/12/2026): only "confirmado" reproduces the 16/11 report (8). The other stages do not match it
(report: 5/5/5/20/3/1; this script: 3/6/4/18/7/1), so the rule behind them is unknown and must be decided
with Fernanda before any number goes to a slide or paper. Written with Claude Code; Fernanda reviews the rules.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

DEFAULT_TRUTH = "dataset/disciplina_pgene601/ground_truths.json"

# Most advanced first. The rule for each stage is in `stage_of`.
STAGES = [
    "confirmado",
    "reproduzido_sem_prova_esbmc",
    "esbmc_outra_excecao",
    "esbmc_nao_validado_cpython",
    "sem_decisao_limite",
    "esbmc_nao_achou",
    "esbmc_nao_aceitou",
    "sem_hipotese",
]


def stage_of(result: dict, expected: str = "") -> str:
    """Stage reached by one hypothesis, from the verdict, the CPython replay and the expected exception.

    "confirmado" needs the exception that the ground truth expects; a CONFIRMED with another exception
    counts as "esbmc_outra_excecao".
    """
    verdict = result.get("verdict", "")
    replay = result.get("replay") or {}
    if verdict == "CONFIRMED":
        got = str(replay.get("exception_type", ""))
        return "confirmado" if not expected or got.split(".")[-1] == expected.split(".")[-1] else "esbmc_outra_excecao"
    replay = replay.get("status")
    if verdict in {"UNVALIDATED"} and replay == "reproduced":
        return "reproduzido_sem_prova_esbmc"
    if verdict in {"OTHER_FAILURE"} or (verdict == "NOT_CONFIRMED" and replay == "other_failure"):
        return "esbmc_outra_excecao"
    if verdict == "UNVALIDATED":
        return "esbmc_nao_validado_cpython"
    if verdict in {"BOUND_INCONCLUSIVE", "ESBMC_TIMEOUT"}:
        return "sem_decisao_limite"
    if verdict == "NOT_CONFIRMED":
        return "esbmc_nao_achou"
    return "esbmc_nao_aceitou"  # LLM_ONLY, UNSUPPORTED, SPEC_FAILED, MISSING_DEPENDENCY, ...


def bug_of(result: dict, items: list[dict]) -> dict | None:
    hyp = result["hypothesis"]
    name = Path(hyp["file"]).name
    for item in items:
        functions = {f.strip() for f in item["function"].split("/")}
        if item["file"] == name and hyp["function"] in functions:
            return item
    return None


def audit(report: dict, items: list[dict]) -> dict[str, str]:
    best: dict[str, str] = {item["id"]: "sem_hipotese" for item in items}
    for result in report["results"]:
        bug = bug_of(result, items)
        if not bug:
            continue
        stage = stage_of(result, bug.get("expected_type", ""))
        if STAGES.index(stage) < STAGES.index(best[bug["id"]]):
            best[bug["id"]] = stage
    return best


def count_levels(report: dict, items: list[dict]) -> dict[str, int]:
    """Bugs hit at three levels, from loosest to strictest (plan item 27, idea B13).

    - ``funcao``: some hypothesis is in the bug's file and function;
    - ``linha``: ... and its suspect expression is the cause or a crash site of the bug;
    - ``linha_e_excecao``: ... and the hypothesis is CONFIRMED with the exception the ground truth expects.

    Each level contains the next one, so a looser rule never hides a case where the pipeline found another
    failure. A bug counts once per level.
    """
    from research_pipeline.v2_evaluator import at_bug_line

    hit: dict[str, set[str]] = {"funcao": set(), "linha": set(), "linha_e_excecao": set()}
    for result in report["results"]:
        bug = bug_of(result, items)
        if not bug:
            continue
        hit["funcao"].add(bug["id"])
        if "suspect_expression" not in result["hypothesis"] or not at_bug_line(result["hypothesis"], bug):
            continue
        hit["linha"].add(bug["id"])
        if stage_of(result, bug.get("expected_type", "")) == "confirmado":
            hit["linha_e_excecao"].add(bug["id"])
    return {level: len(ids) for level, ids in hit.items()}


def load_items(path: Path) -> list[dict]:
    payload = json.loads(path.read_text())
    return payload if isinstance(payload, list) else payload.get("items") or list(payload.values())


def main(argv: list[str]) -> int:
    run = Path(argv[1])
    items = load_items(Path(argv[2] if len(argv) > 2 else DEFAULT_TRUTH))
    report = json.loads((run / "v2_verify_report.json").read_text())
    best = audit(report, items)
    counts = Counter(best.values())
    print(f"{run.name}: {len(report['results'])} hipóteses, {len(items)} bugs")
    for stage in STAGES:
        print(f"  {stage:30} {counts.get(stage, 0)}")
    print(f"  soma {sum(counts.values())}")
    levels = count_levels(report, items)
    print("  níveis de acerto (cada um contém o seguinte):")
    for level, number in levels.items():
        print(f"    {level:30} {number}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
