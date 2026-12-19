#!/usr/bin/env python3
"""Mapa dos scans e das melhorias do pipeline, para a quali.

Percorre as pastas de scan em artifacts/ (as que têm scan_report.json, scan_checkpoint.json, execucoes.jsonl ou
commit_pipeline.txt) e escreve docs/experimentos/MAPA_SCANS.md com:
  1. uma linha por scan: alvo, commits do alvo e do pipeline, backend, estado e vereditos;
  2. para cada scan, quais melhorias de docs/experimentos/melhorias_scan.csv já estavam no código do pipeline
     (pelo git: o commit da melhoria é ancestral do commit do pipeline do scan).
"Estar no código" não é "estar ligada": opções desligadas por padrão só valem se o comando as usou; o comando
aparece quando a pasta tem execucoes.jsonl (scans a partir de 18/12) ou o relatório gravou argv.

Uso: .venv/bin/python scripts/mapa_scans.py [--desde AAAA-MM-DD] [--saida caminho.md]
"""
from __future__ import annotations

import argparse
import csv
import json
import re
import subprocess
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ARTIFACTS = ROOT / "artifacts"
MELHORIAS = ROOT / "docs" / "experimentos" / "melhorias_scan.csv"
MARKERS = ("scan_report.json", "scan_checkpoint.json", "execucoes.jsonl", "commit_pipeline.txt")
PROGRESS = re.compile(r"^\[(\d+)/(\d+)\]")


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(ROOT), *args], capture_output=True, text=True)


def is_ancestor(commit: str, of: str) -> bool | None:
    if not commit or not of:
        return None
    done = git("merge-base", "--is-ancestor", commit, of)
    return {0: True, 1: False}.get(done.returncode)


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace").strip() if path.exists() else ""


def option(argv: list[str], name: str) -> str:
    return argv[argv.index(name) + 1] if name in argv and argv.index(name) + 1 < len(argv) else ""


def scan_dirs(since: str) -> list[Path]:
    found = {p.parent for m in MARKERS for p in ARTIFACTS.rglob(m)}
    found = {d for d in found if "quarentena" not in d.parts and "programs" not in d.parts}
    if since:
        limit = datetime.fromisoformat(since).timestamp()
        found = {d for d in found if max(p.stat().st_mtime for p in d.iterdir()) >= limit}
    return sorted(found)


def describe(folder: Path) -> dict:
    report = json.loads(read(folder / "scan_report.json") or "{}")
    config = report.get("config", {})
    sessions = [json.loads(line) for line in read(folder / "execucoes.jsonl").splitlines() if line.strip()]
    argv = config.get("argv") or (sessions[-1]["argv"] if sessions else [])
    pipeline = config.get("pipeline") or (sessions[-1]["pipeline"] if sessions else {})
    pipeline_commit = pipeline.get("commit") or read(folder / "commit_pipeline.txt")
    repo = config.get("repository") or (sessions[-1]["repository"] if sessions else {})
    target_commit = repo.get("commit") or read(folder / "commit_alvo.txt")
    log = read(folder / "run.log").splitlines()
    progress = next((m.groups() for line in reversed(log) if (m := PROGRESS.match(line))), None)
    tail = " ".join(log[-3:])
    if report and not (progress and (folder / "run.log").stat().st_mtime > (folder / "scan_report.json").stat().st_mtime + 120):
        det = report.get("detection", {})
        failed, total = det.get("failed", 0), det.get("functions", 0)
        state = ("falhou: todas as funções com erro na detecção" if total and failed == total
                 else f"concluído ({failed} de {total} funções com erro)" if failed else "concluído")
    elif "usage limit" in tail or "Limite de uso" in tail:
        state = "parado (limite do Codex)" + (f" em {progress[0]}/{progress[1]}" if progress else " antes da 1ª função")
    elif "cannot resume" in tail:
        state = "parado (checkpoint recusado)" + (f" em {progress[0]}/{progress[1]}" if progress else "")
    elif progress:
        state = f"parcial: {progress[0]}/{progress[1]}"
    else:
        state = "sem progresso registrado"
    verdicts = report.get("verification", {}).get("by_verdict", {})
    marks = {k: v for k, v in verdicts.items() if v and k in ("CONFIRMED", "VALUE_CONFIRMED", "ESBMC_MISSED")}
    backend = option(argv, "--backend") or config.get("model") or ""
    return {
        "pasta": str(folder.relative_to(ARTIFACTS)),
        "alvo": Path(config.get("root") or (sessions[-1]["root"] if sessions else "")).name or "?",
        "commit_alvo": target_commit[:7] or "?",
        "pipeline": (pipeline_commit[:7] or "?") + (" + sem commit" if pipeline.get("dirty") else ""),
        "pipeline_full": pipeline_commit,
        "backend": backend or "?",
        "perfil": option(argv, "--profile") or ("não registrado" if not argv else "padrão"),
        "sessoes": len(sessions),
        "estado": state,
        "funcoes": report.get("detection", {}).get("functions", ""),
        "hipoteses": report.get("detection", {}).get("hypotheses", ""),
        "vereditos": ", ".join(f"{k} {v}" for k, v in marks.items()) or ("nenhum confirmado" if report and state.startswith("concluído") else ""),
        "data": (report.get("created_at") or "")[:10],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--desde", default="2026-12-13", help="só pastas alteradas a partir desta data ('' = todas)")
    parser.add_argument("--saida", default=str(ROOT / "docs" / "experimentos" / "MAPA_SCANS.md"))
    args = parser.parse_args()
    melhorias = list(csv.DictReader(MELHORIAS.open(encoding="utf-8")))
    scans = [describe(d) for d in scan_dirs(args.desde)]

    out = ["# Mapa dos scans e das melhorias", "",
           f"Gerado por `scripts/mapa_scans.py` em {datetime.now():%d/%m/%Y %H:%M}, a partir das pastas em `artifacts/`"
           f" alteradas desde {args.desde or 'sempre'}. Não editar à mão: as melhorias ficam em "
           "`docs/experimentos/melhorias_scan.csv` e o resto vem das pastas e do git.", "",
           "## Scans", "",
           "| Pasta | Alvo | Commit do alvo | Pipeline | Backend | Perfil | Sessões registradas | Estado | Funções |"
           " Hipóteses | Vereditos | Data do relatório |",
           "|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in scans:
        out.append(f"| `{s['pasta']}` | {s['alvo']} | {s['commit_alvo']} | {s['pipeline']} | {s['backend']} | {s['perfil']}"
                   f" | {s['sessoes'] or '-'} | {s['estado']} | {s['funcoes']} | {s['hipoteses']} | {s['vereditos']}"
                   f" | {s['data']} |")
    out += ["", "\"+ sem commit\": o pipeline tinha alterações não commitadas quando o scan rodou; o commit sozinho não"
            " reproduz a execução. \"Sessões registradas\" só existe a partir de 18/12 (`execucoes.jsonl`).", "",
            "## Melhorias", "", "| Id | Commit | Data | Melhoria | Veio de | Efeito registrado |", "|---|---|---|---|---|---|"]
    for m in melhorias:
        out.append(f"| {m['id']} | {m['commit']} | {m['data']} | {m['melhoria']} | {m['veio_de']} | {m['efeito_registrado']} |")
    out += ["", "## Quais melhorias estavam no código de cada scan", "",
            "✓ = o commit da melhoria já estava no pipeline do scan; · = não estava; ? = commit desconhecido.", "",
            "| Pasta | " + " | ".join(m["id"] for m in melhorias) + " |",
            "|---|" + "---|" * len(melhorias)]
    for s in scans:
        cells = [{True: "✓", False: "·", None: "?"}[is_ancestor(m["commit"], s["pipeline_full"])] for m in melhorias]
        out.append(f"| `{s['pasta']}` | " + " | ".join(cells) + " |")
    Path(args.saida).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"{len(scans)} scan(s), {len(melhorias)} melhoria(s): {args.saida}")


if __name__ == "__main__":
    main()
