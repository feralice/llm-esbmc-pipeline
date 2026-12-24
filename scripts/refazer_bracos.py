"""Refaz uma rodada dos três jeitos com as especificações que a LLM já deu e o código atual. Não chama LLM nenhuma.

    python scripts/refazer_bracos.py RELATORIO DATASET SAIDA --braco cpython|esbmc --versao com_bug|corrigida [--timeout 60]

Serve para medir uma mudança no harness sem gastar cota. O resultado não é o de uma rodada nova: quando a especificação ainda
é recusada, a LLM não é consultada de novo, e não há self-healing. Por isso só se compara com outra saída deste script.
"""
import argparse
import json
import resource
import sys
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from functools import partial
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "scripts")]

from v2_replay_specs import RecordedSpecs  # noqa: E402

from research_pipeline.verify.hypothesis import VALUE_ORACLE, BugHypothesis  # noqa: E402
from research_pipeline.verify.loop import verify_hypothesis  # noqa: E402
from research_pipeline.verify.project_callees import inline_project_callees, project_folder  # noqa: E402


def redo(item: dict, *, data: Path, out: Path, arm: str, version: str, esbmc: str, timeout: int, callees: bool) -> dict:
    h = BugHypothesis(**{k: v for k, v in item["hypothesis"].items() if k in BugHypothesis.__dataclass_fields__})
    name = Path(h.file).name
    fixed = data / "arquivo_corrigido" / name
    source = (data / "arquivo_com_bug" / name if version == "com_bug" else fixed).read_text(encoding="utf-8", errors="replace")
    brought: tuple[str, ...] = ()
    if callees:
        source, brought = inline_project_callees(source, project_folder(data / "projetos" / version, name))
    specs = [a["spec"] for a in item["attempts"] if "spec" in a]
    work = out / "programas" / item["hypothesis"]["hypothesis_id"]
    work.mkdir(parents=True, exist_ok=True)
    try:
        result = verify_hypothesis(
            h, llm=RecordedSpecs(specs), source=source, esbmc_command=[esbmc], bound=5, timeout_seconds=timeout, work_dir=work,
            max_repairs=max(0, len(specs) - 1), spec_context="callers", none_check=True, real_callee_check=True,
            cpython_only=arm == "cpython", fixed_source=fixed.read_text(encoding="utf-8", errors="replace")
            if version == "com_bug" and h.oracle == VALUE_ORACLE else None).to_dict()
    except Exception as exc:  # noqa: BLE001 - one broken case must not end the batch
        result = {"verdict": "PIPELINE_ERROR", "reason": f"{type(exc).__name__}: {exc}", "attempts": []}
    return {**result, "hypothesis": item["hypothesis"], "antes": item["verdict"], "codigo_real": list(brought)}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("relatorio", type=Path)
    parser.add_argument("dataset", type=Path)
    parser.add_argument("saida", type=Path)
    parser.add_argument("--braco", choices=["cpython", "esbmc"], required=True)
    parser.add_argument("--versao", choices=["com_bug", "corrigida"], required=True)
    parser.add_argument("--esbmc", default=str(Path.home() / "esbmc-master/esbmc.sh"))
    parser.add_argument("--timeout", type=int, default=60)
    parser.add_argument("--processos", type=int, default=2)
    parser.add_argument("--memoria-gb", type=int, default=5, help="limite de cada processo; o ESBMC pode usar muito")
    parser.add_argument("--codigo-real", action="store_true", help="liga --project-callees do pipeline")
    args = parser.parse_args()
    report = json.loads(args.relatorio.read_text(encoding="utf-8"))
    args.saida.mkdir(parents=True, exist_ok=True)
    job = partial(redo, data=args.dataset.resolve(), out=args.saida.resolve(), arm=args.braco, version=args.versao,
                  esbmc=args.esbmc, timeout=args.timeout, callees=args.codigo_real)
    # One line per finished case, so that an interrupted run continues where it stopped (same code and options only).
    log = args.saida / "casos.jsonl"
    done = [json.loads(line) for line in log.read_text(encoding="utf-8").splitlines()] if log.exists() else []
    limit = args.memoria_gb * 1024**3
    with ProcessPoolExecutor(args.processos, initializer=resource.setrlimit,
                             initargs=(resource.RLIMIT_AS, (limit, limit))) as pool, log.open("a", encoding="utf-8") as out:
        for result in pool.map(job, report["results"][len(done):]):
            done.append(result)
            out.write(json.dumps(result, ensure_ascii=False) + "\n")
            out.flush()
    results = done
    (args.saida / "v2_verify_report.json").write_text(
        json.dumps({"detection": report["detection"], "results": results}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(args.braco, args.versao, dict(Counter(r["verdict"] for r in results).most_common()))


if __name__ == "__main__":
    main()
