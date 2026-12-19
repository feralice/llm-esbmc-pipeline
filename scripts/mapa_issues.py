#!/usr/bin/env python3
"""Mapa das issues abertas a partir do pipeline, para a quali.

Junta duas fontes e escreve docs/experimentos/ISSUES.md:
  1. docs/experimentos/issues_origem.csv: o que só nós sabemos de cada issue (de qual scan veio, de que tipo de
     suspeita, se o ESBMC ajudou a achar o bug);
  2. o GitHub (pelo `gh`): situação atual, rótulos, datas e os PRs que a corrigiram. As issues do ESBMC abertas pela
     conta autenticada entram mesmo sem linha no CSV.
"Corrigida por PR aberto depois da issue" é a evidência de que o bug existia no master quando a issue foi aberta.

Uso: .venv/bin/python scripts/mapa_issues.py [--saida caminho.md]
"""
from __future__ import annotations

import argparse
import csv
import json
import subprocess
from collections import Counter
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ORIGEM = ROOT / "docs" / "experimentos" / "issues_origem.csv"
SAIDA = ROOT / "docs" / "experimentos" / "ISSUES.md"
ESBMC = "esbmc/esbmc"


def gh_json(*args: str):
    done = subprocess.run(["gh", *args], capture_output=True, text=True, timeout=120)
    if done.returncode != 0:
        raise RuntimeError(f"gh {' '.join(args)}: {done.stderr.strip()}")
    return json.loads(done.stdout or "null")


def fixing_prs(repo: str, number: int) -> list[str]:
    """Merged PRs that cross-reference the issue, as '#N (aberto AAAA-MM-DD)'."""
    events = gh_json("api", f"repos/{repo}/issues/{number}/timeline", "--paginate", "--slurp")
    found = {}
    for page in events or []:
        for e in page:
            src = (e.get("source") or {}).get("issue") or {}
            pr = src.get("pull_request") or {}
            if e.get("event") == "cross-referenced" and pr.get("merged_at"):
                found[src["number"]] = src["created_at"][:10]
    return [f"#{n} ({d})" for n, d in sorted(found.items())]


def issue(repo: str, number: int) -> dict:
    data = gh_json("issue", "view", str(number), "-R", repo,
                   "--json", "title,state,stateReason,labels,createdAt,closedAt,url,comments")
    data["labels"] = [l["name"] for l in data["labels"]]
    data["prs"] = fixing_prs(repo, number) if data["state"] == "CLOSED" else []
    return data


def state(d: dict) -> str:
    if d["state"] == "OPEN":
        return "aberta"
    return "corrigida" if d.get("stateReason") == "COMPLETED" else f"fechada ({(d.get('stateReason') or '').lower()})"


def cell(text: str) -> str:
    return (text or "").replace("|", "\\|").replace("\n", " ")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--saida", default=str(SAIDA))
    args = parser.parse_args()
    rows = list(csv.DictReader(ORIGEM.open(encoding="utf-8")))
    known = {r["issue"] for r in rows}
    for item in gh_json("issue", "list", "-R", ESBMC, "--author", "@me", "--state", "all", "--limit", "500",
                        "--json", "number"):
        ref = f"{ESBMC}#{item['number']}"
        if ref not in known:
            rows.append({"issue": ref, "tipo": "bug no ESBMC", "scan": "", "origem": "programa do pipeline",
                         "esbmc_ajudou": "—", "nota": ""})
    for r in rows:
        repo, number = r["issue"].split("#")
        r["gh"] = issue(repo, int(number))

    alvo = [r for r in rows if r["tipo"] == "bug no alvo"]
    esbmc = sorted((r for r in rows if r["tipo"] == "bug no ESBMC"), key=lambda r: -int(r["issue"].split("#")[1]))
    out = [
        "# Issues abertas a partir do pipeline",
        "",
        f"Gerado por `scripts/mapa_issues.py` em {datetime.now():%d/%m/%Y %H:%M}. As colunas de origem vêm de "
        "`docs/experimentos/issues_origem.csv` (preenchidas à mão); situação, rótulos, datas e PRs vêm do GitHub.",
        "",
        "Origem: `CONFIRMED` = o ESBMC confirmou a exceção no programa extraído; `LLM_ONLY` = o ESBMC recusou o "
        "programa; `held` = suspeita que o ESBMC não chegou a verificar; `leitura do código` = visto na triagem, fora "
        "da suspeita verificada. Todo bug no alvo foi reproduzido no código real antes de abrir a issue.",
        "",
        "## Bugs nos projetos analisados",
        "",
        f"{len(alvo)} issues; origem: " + ", ".join(f"{k} {v}" for k, v in Counter(r['origem'] for r in alvo).items())
        + "; o ESBMC ajudou: " + ", ".join(f"{k} {v}" for k, v in Counter(r['esbmc_ajudou'] for r in alvo).items()) + ".",
        "",
        "| Issue | Situação | Rótulos | Aberta | Scan | Origem | ESBMC ajudou | Nota |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for r in alvo:
        g = r["gh"]
        out.append(f"| [{r['issue']}]({g['url']}) | {state(g)} | {', '.join(g['labels']) or '-'} | "
                   f"{g['createdAt'][:10]} | `{r['scan']}` | {r['origem']} | {r['esbmc_ajudou']} | {cell(r['nota'])} |")
    situ = Counter(state(r["gh"]) for r in esbmc)
    out += [
        "",
        "## Bugs no ESBMC (achados ao verificar os programas do pipeline)",
        "",
        f"{len(esbmc)} issues: " + ", ".join(f"{k} {v}" for k, v in situ.items()) + ".",
        "",
        "| Issue | Título | Situação | Aberta | Fechada | PRs que corrigiram | Nota |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in esbmc:
        g = r["gh"]
        out.append(f"| [#{r['issue'].split('#')[1]}]({g['url']}) | {cell(g['title'])} | {state(g)} | "
                   f"{g['createdAt'][:10]} | {(g.get('closedAt') or '-')[:10]} | {', '.join(g['prs']) or '-'} | "
                   f"{cell(r['nota'])} |")
    Path(args.saida).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{len(alvo)} issue(s) em alvos, {len(esbmc)} no ESBMC: {args.saida}")


if __name__ == "__main__":
    main()
