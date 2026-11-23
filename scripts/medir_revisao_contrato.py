"""Mede a revisão de contrato dos CONFIRMED em casos com rótulo: os confirmados da rodada congelada dos 47 bugs
(verdadeiro quando bate com o defeito esperado) e falsos positivos já triados à mão. Chama o claude_cli."""

import json
import shutil
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from research_pipeline.llm.backends.claude_cli import ClaudeCliAnalyzer  # noqa: E402
from research_pipeline.scan.pipeline import plan_scan  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
REPORT = ROOT / "artifacts/pgene601/congelado-2026-11-16-r1/v2_verify_report.json"
SCANS = ROOT / "artifacts/scan_amazon_2026-11-22"
KNOWN_FALSE = [("pyathena", "PyAthena-upstream"), ("boto3", "boto3-upstream")]


def review(analyzer, unit, hypothesis, replay):
    return analyzer.review_confirmed(unit, hypothesis["suspect_expression"], replay.get("exception_type", ""),
                                     str(replay.get("message")), str(replay.get("arguments")),
                                     str(replay.get("draws") or replay.get("inputs")))


def labeled_frozen_cases():
    data = json.loads(REPORT.read_text(encoding="utf-8"))
    cases = {c["id"]: c for c in data["evaluation"]["by_function"]["cases"]}
    for result in data["results"]:
        if result["verdict"] != "CONFIRMED":
            continue
        hypothesis, replay = result["hypothesis"], result.get("replay") or {}
        source = ROOT / hypothesis["file"]
        case = cases.get(source.stem)
        truth = bool(case and hypothesis["function"] in case["functions"] and case.get("confirmado_esbmc")
                     and replay.get("exception_type") == case.get("expected_type"))
        scratch = Path(tempfile.mkdtemp())
        shutil.copy(source, scratch / source.name)
        yield source.stem, truth, hypothesis, replay, scratch


def known_false_cases():
    for scan, checkout in KNOWN_FALSE:
        report = json.loads((SCANS / scan / "scan_report.json").read_text(encoding="utf-8"))
        for result in report["results"]:
            if result["verdict"] == "CONFIRMED":
                yield f"{scan}:{result['hypothesis']['function']}", False, result["hypothesis"], result["replay"], \
                    Path.home() / "alvos" / checkout


def main(output: Path) -> None:
    analyzer = ClaudeCliAnalyzer(model="sonnet", v2_detection=True)
    rows = []
    for name, truth, hypothesis, replay, root in [*labeled_frozen_cases(), *known_false_cases()]:
        plan = plan_scan(root, Path(tempfile.mkdtemp()), limit=None, rank="callers")
        target = next((t for t in plan.targets if t.qualname == hypothesis["function"]), None)
        if target is None:
            continue
        try:
            answer = review(analyzer, target.unit, hypothesis, replay)
        except Exception as exc:  # noqa: BLE001
            answer = {"error": f"{type(exc).__name__}: {exc}"}
        rows.append({"id": name, "function": hypothesis["function"], "truth": truth, **answer})
        print(json.dumps(rows[-1], ensure_ascii=False)[:300], flush=True)
    output.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
