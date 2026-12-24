"""Os três jeitos nos mesmos bugs: só LLM, LLM + execução, LLM + execução + ESBMC. Não chama LLM nem ESBMC.

    python scripts/comparar_bracos.py --gabarito ground_truths.json --execucao BUG.json CORRIGIDA.json
        --esbmc BUG.json CORRIGIDA.json [--saida ARQUIVO.md]

Cada arquivo é o ``v2_verify_report.json`` de uma rodada. As duas rodadas da mesma versão têm de partir dos mesmos achados
(``--detection-cache`` igual); se não partirem, o script para. Um bug conta como achado quando a LLM aponta, na função
certa, a expressão do gabarito. Ele conta como confirmado quando esse achado tem o veredito do braço e a exceção esperada:

- execução: ``REPRODUCED_CPYTHON``;
- execução + ESBMC: ``CONFIRMED`` (o ESBMC achou e a execução repetiu).

Alarme na versão corrigida: o mesmo achado, com a mesma regra, depois do conserto. Os outros achados confirmados na versão
corrigida são contados à parte, porque podem ser outros bugs: só uma pessoa decide. Escrito com Claude Code.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from research_pipeline.v2_evaluator import at_bug_line  # noqa: E402

ACCEPTED = {"execucao": "REPRODUCED_CPYTHON", "esbmc": "CONFIRMED"}


def _key(finding: dict) -> tuple[str, str, str]:
    return Path(finding["file"]).name, finding["function"], finding["expression"]


def findings_of(report: dict) -> list[dict]:
    """What the LLM said, before any check."""
    detection = report["detection"]
    return [*detection["candidates"], *detection.get("capped_candidates", []), *detection["rejected_findings"]]


def _on_bug(file: str, function: str, expression: str, bug: dict) -> bool:
    return Path(file).name == bug["file"] and at_bug_line({"function": function, "suspect_expression": expression}, bug)


def judge(report: dict, bug: dict, arm: str) -> dict:
    """One bug in one run: did the LLM point at it, what became of that finding, and what else was confirmed."""
    pointed = [f for f in findings_of(report) if _on_bug(*_key(f), bug)]
    mine = [r for r in report["results"] if Path(r["hypothesis"]["file"]).name == bug["file"]]
    here = [r for r in mine if _on_bug(r["hypothesis"]["file"], r["hypothesis"]["function"],
                                       r["hypothesis"]["suspect_expression"], bug)]
    expected = bug.get("expected_type") or ""
    accepted = [r for r in mine if r["verdict"] == ACCEPTED[arm]]
    right = [r for r in accepted if r in here and (r.get("replay") or {}).get("exception_type") == expected]
    # The reason a real bug was lost: the best that happened to a finding on its line.
    lost = "" if right else ("LLM não apontou" if not pointed else
                             "; ".join(sorted({r["verdict"] for r in here})) or "não foi verificado")
    return {"apontado": bool(pointed), "confirmado": bool(right), "perdido_por": lost,
            "outros_confirmados": len(accepted) - len(right)}


def compare(bugs: list[dict], reports: dict[tuple[str, str], dict]) -> dict:
    """``reports[(arm, version)]``; raises when the two arms did not start from the same findings."""
    for version in ("com_bug", "corrigida"):
        first, second = (Counter(_key(f) for f in findings_of(reports[arm, version])) for arm in ACCEPTED)
        if first != second:
            raise ValueError(f"os dois braços não partem dos mesmos achados na versão {version}: "
                             f"{sum(((first - second) + (second - first)).values())} diferentes")
    untyped = [b["id"] for b in bugs if not b.get("expected_type")]
    if untyped:
        raise ValueError(f"sem exceção esperada no gabarito: {', '.join(untyped)}")
    rows = [{"id": b["id"], **{f"{arm}_{version}": judge(reports[arm, version], b, arm)
                               for arm in ACCEPTED for version in ("com_bug", "corrigida")}} for b in bugs]
    total = {"bugs": len(rows), "so_llm": {
        "acha": sum(r["esbmc_com_bug"]["apontado"] for r in rows),
        "ainda_aponta_na_corrigida": sum(r["esbmc_corrigida"]["apontado"] for r in rows),
        "avisos_com_bug": len(findings_of(reports["esbmc", "com_bug"])),
        "avisos_corrigida": len(findings_of(reports["esbmc", "corrigida"]))}}
    for arm in ACCEPTED:
        total[arm] = {
            "acha": sum(r[f"{arm}_com_bug"]["confirmado"] for r in rows),
            "ainda_aponta_na_corrigida": sum(r[f"{arm}_corrigida"]["confirmado"] for r in rows),
            "avisos_com_bug": sum(x["verdict"] == ACCEPTED[arm] for x in reports[arm, "com_bug"]["results"]),
            "avisos_corrigida": sum(x["verdict"] == ACCEPTED[arm] for x in reports[arm, "corrigida"]["results"]),
            "perdidos_por": dict(Counter(r[f"{arm}_com_bug"]["perdido_por"] for r in rows
                                         if r[f"{arm}_com_bug"]["apontado"] and not r[f"{arm}_com_bug"]["confirmado"]))}
    pair = Counter((r["execucao_com_bug"]["confirmado"], r["esbmc_com_bug"]["confirmado"]) for r in rows)
    total["pareado"] = {"os_dois": pair[True, True], "so_execucao": pair[True, False], "so_com_esbmc": pair[False, True],
                        "nenhum": pair[False, False]}
    return {"total": total, "bugs": rows}


def render(result: dict) -> str:
    total = result["total"]
    lines = ["| Jeito | Bugs achados | Ainda aponta o bug depois do conserto | Avisos no código com bug | "
             "Avisos no código corrigido |", "|---|---|---|---|---|"]
    for name, title in (("so_llm", "Só LLM"), ("execucao", "LLM + execução"), ("esbmc", "LLM + execução + ESBMC")):
        t = total[name]
        lines.append(f"| {title} | {t['acha']} de {total['bugs']} | {t['ainda_aponta_na_corrigida']} | "
                     f"{t['avisos_com_bug']} | {t['avisos_corrigida']} |")
    p = total["pareado"]
    lines += ["", f"Confirmados pelos dois: {p['os_dois']}; só pela execução: {p['so_execucao']}; só com o ESBMC: "
              f"{p['so_com_esbmc']}; por nenhum: {p['nenhum']}.", "",
              "Avisos no código corrigido podem ser alarmes falsos ou outros bugs: precisam de leitura.", "",
              "| Bug | LLM apontou | Execução | Execução + ESBMC |", "|---|---|---|---|"]
    for r in result["bugs"]:
        cells = ["sim" if r[f"{arm}_com_bug"]["confirmado"] else r[f"{arm}_com_bug"]["perdido_por"] for arm in ACCEPTED]
        lines.append(f"| {r['id']} | {'sim' if r['esbmc_com_bug']['apontado'] else 'não'} | {cells[0]} | {cells[1]} |")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--gabarito", type=Path, required=True)
    parser.add_argument("--execucao", type=Path, nargs=2, required=True, metavar=("BUG", "CORRIGIDA"))
    parser.add_argument("--esbmc", type=Path, nargs=2, required=True, metavar=("BUG", "CORRIGIDA"))
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args(argv)
    bugs = json.loads(args.gabarito.read_text(encoding="utf-8"))["items"]
    reports = {(arm, version): json.loads(path.read_text(encoding="utf-8")) for arm in ACCEPTED
               for version, path in zip(("com_bug", "corrigida"), getattr(args, arm), strict=True)}
    try:
        result = compare(bugs, reports)
    except ValueError as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 1
    text = render(result)
    print(text)
    if args.saida:
        args.saida.write_text(text, encoding="utf-8")
        args.saida.with_suffix(".json").write_text(json.dumps(result, indent=1, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
