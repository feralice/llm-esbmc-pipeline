"""Mede uma configuração de variantes do prompt de detecção: (1) nas funções com defeito conhecido da rodada
congelada dos 47 bugs, quantas recebem ao menos uma hipótese; (2) quantas hipóteses saem das 40 primeiras funções
do PyAthena (sem defeito conhecido), como medida de alarme falso. Chama o claude_cli, uma chamada por função.

Uso: medir_prompt_deteccao.py VARIANTES SAIDA.json [dataset|pyathena ...]"""

import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from research_pipeline.llm.backends.claude_cli import ClaudeCliAnalyzer  # noqa: E402
from research_pipeline.scan.pipeline import plan_scan  # noqa: E402

REPORT = ROOT / "artifacts/pgene601/congelado-2026-11-16-r1/v2_verify_report.json"
PYATHENA = Path.home() / "alvos/PyAthena-upstream"


def dataset_units():
    cases = json.loads(REPORT.read_text(encoding="utf-8"))["evaluation"]["by_function"]["cases"]
    sources = {p.stem: p for p in (ROOT / "dataset/disciplina_pgene601/funcao_com_bug").glob("*.py")}
    for case in cases:
        source = sources.get(case["id"])
        if source is None:
            continue
        scratch = Path(tempfile.mkdtemp())
        shutil.copy(source, scratch / source.name)
        plan = plan_scan(scratch, scratch / "o", limit=None, rank="callers")
        for target in plan.targets:
            if target.qualname in case["functions"]:
                yield case["id"], target


def pyathena_units():
    plan = plan_scan(PYATHENA, Path(tempfile.mkdtemp()), limit=40, rank="pagerank")
    for target in plan.targets:
        yield "pyathena", target


def run(analyzer, units):
    rows = []
    for name, target in units:
        try:
            findings = analyzer.analyze(target.unit)
            error = ""
        except Exception as exc:  # noqa: BLE001
            findings, error = [], f"{type(exc).__name__}: {exc}"
        rows.append({"group": name, "function": target.qualname, "findings": len(findings), "error": error})
        print(json.dumps(rows[-1], ensure_ascii=False), flush=True)
    return rows


def main(variants: tuple[str, ...], output: Path, groups: list[str]) -> None:
    analyzer = ClaudeCliAnalyzer(model="sonnet", v2_detection=True, v2_variants=variants)
    rows = {}
    if "dataset" in groups:
        rows["dataset"] = run(analyzer, dataset_units())
    if "pyathena" in groups:
        rows["pyathena"] = run(analyzer, pyathena_units())
    output.write_text(json.dumps({"variants": list(variants), "rows": rows}, ensure_ascii=False, indent=1),
                      encoding="utf-8")


if __name__ == "__main__":
    main(tuple(v for v in sys.argv[1].split(",") if v), Path(sys.argv[2]), sys.argv[3:] or ["dataset", "pyathena"])
