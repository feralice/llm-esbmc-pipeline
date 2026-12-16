"""Custo e ruído de rodadas já gravadas (ideia B20), sem chamar LLM nem ESBMC.

    python scripts/custo_rodada.py PASTA_DA_RODADA [PASTA_DA_RODADA ...]

Lê v2_verify_report.json (ou scan_report.json, num scan) de cada pasta e conta o que o relatório já guarda: hipóteses, funções distintas,
hipóteses por função, chamadas de LLM, tokens e segundos da etapa de verificação, e quantos casos terminaram
em cada veredito. Com duas ou mais pastas (repetições da MESMA configuração), mostra também o menor, o maior e
a média de cada contagem, que é o ruído entre repetições. Não calcula dólar (o backend claude_cli usa
assinatura). Os tokens de detecção e de síntese vêm da telemetria (rodada de conjunto) ou do bloco "detection"
(scan); "cost_usd_reported" é o custo que o próprio backend informou (pela assinatura é um equivalente, não
dinheiro pago).
Número que o relatório não tem aparece como "n/d"; nada é estimado.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path


def cost_of(report: dict) -> dict:
    results = report.get("results") or []
    functions = {(r["hypothesis"].get("file"), r["hypothesis"].get("function")) for r in results}
    has_tokens = any(r.get("tokens") for r in results)  # 0 em todos = o backend não registrou
    has_seconds = any("seconds" in r for r in results)
    return {
        "hypotheses": len(results),
        "functions": len(functions),
        "hypotheses_per_function": round(len(results) / len(functions), 2) if functions else "n/d",
        "llm_calls": sum(int(r.get("llm_calls") or 0) for r in results),
        "tokens": sum(int(r.get("tokens") or 0) for r in results) if has_tokens else "n/d",
        "seconds": round(sum(float(r.get("seconds") or 0) for r in results), 1) if has_seconds else "n/d",
        "verdicts": dict(Counter(r.get("verdict", "?") for r in results)),
        **_stage_cost(report),
    }


def _stage_cost(report: dict) -> dict:
    telemetry = report.get("telemetry") or {}
    detection, synthesis = telemetry.get("detection") or {}, telemetry.get("synthesis") or {}
    if not telemetry:  # scan: tokens of detection in "detection", costs per stage in "cost_usd"
        detection = {"tokens": (report.get("detection") or {}).get("tokens")}
        synthesis = {"tokens": report.get("verification_tokens")}
        costs = report.get("cost_usd") or {}
        detection["cost_usd"], synthesis["cost_usd"] = costs.get("detection"), costs.get("spec")
    paid = [stage.get("cost_usd") for stage in (detection, synthesis) if stage.get("cost_usd") is not None]

    def tokens(stage: dict):
        return stage["tokens"] if isinstance(stage.get("tokens"), int) else "n/d"
    return {"detection_tokens": tokens(detection), "synthesis_tokens": tokens(synthesis),
            "cost_usd_reported": round(sum(paid), 4) if paid else "n/d"}


def noise_of(runs: list[dict]) -> dict:
    """Menor, maior e média de cada contagem numérica, e de cada veredito, entre as repetições."""
    out: dict[str, dict] = {}
    numeric = ["hypotheses", "functions", "llm_calls", "tokens", "seconds", "detection_tokens", "synthesis_tokens",
               "cost_usd_reported"]
    for key in numeric:
        values = [run[key] for run in runs if isinstance(run[key], (int, float))]
        if len(values) == len(runs):
            out[key] = {"min": min(values), "max": max(values), "mean": round(sum(values) / len(values), 2)}
    for verdict in sorted({v for run in runs for v in run["verdicts"]}):
        values = [run["verdicts"].get(verdict, 0) for run in runs]
        out[verdict] = {"min": min(values), "max": max(values), "mean": round(sum(values) / len(values), 2)}
    return out


def main(argv: list[str]) -> int:
    runs = []
    for folder in argv[1:]:
        path = Path(folder) / "v2_verify_report.json"
        if not path.exists():
            path = Path(folder) / "scan_report.json"
        report = json.loads(path.read_text(encoding="utf-8"))
        cost = cost_of(report)
        runs.append(cost)
        print(f"{Path(folder).name}: {json.dumps(cost, ensure_ascii=False)}")
    if len(runs) >= 2:
        print("ruído entre repetições (só vale se a configuração é a mesma):")
        for key, stats in noise_of(runs).items():
            print(f"  {key:28} min {stats['min']}  max {stats['max']}  média {stats['mean']}")
    return 0 if runs else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
