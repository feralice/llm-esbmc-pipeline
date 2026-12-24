"""A LLM relê os achados de uma rodada já feita e tenta refutar cada um. GASTA COTA da assinatura do Claude.

    python scripts/conferir_achados.py --saida PASTA --modelo MODELO RODADA/b0 [RODADA/b1...]

Uma chamada por arquivo com achados. O modelo vê a função, o contexto que a detecção tinha pedido (A27) e os achados; não
vê o conserto, a nota do juiz nem se o código é a versão consertada. Retoma de onde parou; código 3 quando a cota acaba
e 2 quando alguma resposta falhou. Escrito com Claude Code.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from research_pipeline.llm.backends.claude_cli import ClaudeCliAnalyzer  # noqa: E402
from research_pipeline.llm.finding_check import check_findings  # noqa: E402
from research_pipeline.llm.rate_limit import UsageLimitReached  # noqa: E402


def cases_of(blocks: list[Path]) -> dict[str, dict]:
    """Per dataset file: its code, the context the detection had, and its findings."""
    cases: dict[str, dict] = {}
    for block in blocks:
        detection = json.loads((block / "v2_verify_report.json").read_text(encoding="utf-8"))["detection"]
        context: dict[str, dict[str, str]] = {}
        for log in block.rglob("pedidos_de_contexto.jsonl"):
            for line in log.read_text(encoding="utf-8").splitlines():
                row = json.loads(line)
                context.setdefault(row["file"], {})[row["function"]] = row["context"]
        for item in detection["candidates"] + detection["rejected_findings"]:
            path = Path(item["file"])
            case = cases.setdefault(path.name, {"path": path, "context": "\n\n".join(context.get(path.name, {}).values()),
                                                "findings": []})
            case["findings"].append({k: item.get(k) or "" for k in ("function", "expression", "violated_property", "note")})
    return cases


def neutral_code(path: Path, functions: set[str]) -> str:
    """The code with the audited function called ``target_function``, as the detection saw it."""
    code = path.read_text(encoding="utf-8")
    for name in {f.split(".")[-1] for f in functions}:
        if len(functions) == 1 and not name.startswith("__"):
            code = re.sub(rf"\b{re.escape(name)}\b", "target_function", code)
    return code


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("blocos", nargs="+", type=Path)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--modelo", required=True)
    parser.add_argument("--esforco", default="medium")
    parser.add_argument("--paralelo", type=int, default=3)
    args = parser.parse_args(argv)
    args.saida.mkdir(parents=True, exist_ok=True)
    lock = threading.Lock()

    def one(name: str, case: dict) -> None:
        target = args.saida / f"{name}.json"
        if target.exists():
            return
        client = ClaudeCliAnalyzer(model=args.modelo, isolated=True, effort=args.esforco)

        def ask(system: str, user: str, schema: dict) -> dict:
            started = time.monotonic()
            answer = client._run_cli(system, user, schema=schema)
            with lock, (args.saida / "chamadas.jsonl").open("a", encoding="utf-8") as log:
                log.write(json.dumps({"file": name, "modelo": args.modelo, "esforco": args.esforco, "usage": answer["usage"],
                                      "segundos": round(time.monotonic() - started, 1),
                                      "cost_usd": answer["reported_cost_usd"]}) + "\n")
            return answer["payload"]

        code = neutral_code(case["path"], {f["function"] for f in case["findings"]})
        checks = check_findings(ask, code, case["context"], case["findings"])
        rows = [{**f, **c} for f, c in zip(case["findings"], checks, strict=True)]
        target.write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding="utf-8")

    failed = 0
    with ThreadPoolExecutor(args.paralelo) as pool:
        futures = {name: pool.submit(one, name, case) for name, case in cases_of(args.blocos).items()}
        for name, future in futures.items():
            try:
                future.result()
            except UsageLimitReached:
                pool.shutdown(wait=False, cancel_futures=True)
                return 3
            except Exception as exc:  # noqa: BLE001 - one bad answer must not lose the others
                failed += 1
                print(f"falhou {name}: {exc}")
    print(f"{len(futures)} arquivos, {failed} falhas")
    return 2 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
