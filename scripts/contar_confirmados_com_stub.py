"""Conta, nos relatórios do motor, quantos CONFIRMED usam na expressão suspeita um valor inventado pelo programa montado.

Só leitura, sem LLM e sem ESBMC. É a opção "só medir" da ideia B4: uma marca estática que informa e não decide.
Um valor é "inventado" quando está em `stubs` ou `attributes` do spec da última tentativa, ou em
`harness_state.generated_attributes`. O casamento é por texto na expressão, então pode errar para os dois lados.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


def _names(spec: dict, state: dict) -> list[str]:
    names = list((spec.get("stubs") or {}).keys()) + list((spec.get("attributes") or {}).keys())
    return names + list((state.get("generated_attributes") or {}).keys())


def invented_in_expression(expression: str, spec: dict, state: dict) -> list[str]:
    found = []
    for name in dict.fromkeys(_names(spec, state)):
        if re.search(r"(?<![\w.])" + re.escape(name) + r"(?![\w])", expression) or (
                "." not in name and re.search(r"\." + re.escape(name) + r"(?!\w)", expression)):
            found.append(name)
    return found


def _last_spec(result: dict) -> dict:
    for attempt in reversed(result.get("attempts") or []):
        try:
            spec = json.loads(attempt.get("spec") or "")
        except (TypeError, ValueError):
            continue
        if isinstance(spec, dict):
            return spec
    return {}


def summarize(results: list[dict]) -> dict:
    confirmed = [r for r in results if r.get("verdict") == "CONFIRMED"]
    rows = []
    for r in confirmed:
        names = invented_in_expression((r.get("hypothesis") or {}).get("expression") or "", _last_spec(r),
                                       r.get("harness_state") or {})
        rows.append({"hypothesis_id": (r.get("hypothesis") or {}).get("hypothesis_id"), "inventados": names})
    return {"confirmados": len(confirmed), "com_valor_inventado": sum(1 for x in rows if x["inventados"]),
            "linhas": rows}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("relatorios", nargs="+", type=Path, help="v2_verify_report.json")
    args = parser.parse_args(argv)
    for path in args.relatorios:
        results = json.loads(path.read_text(encoding="utf-8")).get("results", [])
        out = summarize(results)
        print(f"{path}: {out['com_valor_inventado']} de {out['confirmados']} confirmados usam valor inventado")
        for row in out["linhas"]:
            if row["inventados"]:
                print(f"  {row['hypothesis_id']}: {', '.join(row['inventados'])}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
