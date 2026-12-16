"""The scan's final report as one HTML page (idea B16): what a person reads at the end of a run, opened in any
browser, with no server and no external file. Reads ``scan_report.json`` only; runs nothing and changes no verdict.

Same rules as ``relatorio.md``: a suspicion is never shown as a bug, and what was not measured says so.
"""

from __future__ import annotations

import html
import os
from collections import Counter
from pathlib import Path

from .run_report import evidence, public_api_missed
from .verdict_groups import GROUPS, split_groups

_CONFIRMED = {"CONFIRMED", "VALUE_CONFIRMED"}
_LEADS = {"CONFIRMED_SIMPLIFIED": "confirmado só em código simplificado pelo agente",
          "REPRODUCED_CPYTHON": "reproduzido só no CPython, sem veredito do ESBMC",
          "HANDLED_BY_CALLER": "todo chamador conhecido captura a exceção",
          "DEPENDS_ON_LIBRARY": "depende de valor inventado por stub de função chamada"}
_REJECTED = {"FIXED_ALSO_FAILS", "BEHAVIOUR_CHANGED", "STUB_INDUCED"}

_STYLE = """
body{font:15px/1.5 system-ui,sans-serif;max-width:1100px;margin:2rem auto;padding:0 1rem;color:#1d1d1f}
h1{font-size:1.6rem}h2{font-size:1.2rem;margin-top:2rem;border-bottom:1px solid #ddd;padding-bottom:.3rem}
table{border-collapse:collapse;width:100%;margin:.5rem 0}th,td{border:1px solid #ddd;padding:.35rem .5rem;
text-align:left;vertical-align:top}th{background:#f4f4f6}code{background:#f4f4f6;padding:0 .2rem;border-radius:3px}
.note{color:#555;font-size:.9rem}.warn{background:#fff6e5;border-left:4px solid #e0a100;padding:.5rem .8rem}
.ok{color:#0a6b2d;font-weight:600}details{margin:.3rem 0}summary{cursor:pointer}
@media (prefers-color-scheme:dark){body{background:#151517;color:#e8e8ea}th,code{background:#26262a}
th,td{border-color:#3a3a40}.note{color:#aaa}.warn{background:#3a2f12}}
"""


def _e(value: object) -> str:
    return html.escape("" if value is None else str(value))


def _place(result: dict, root: str | None) -> str:
    h = result.get("hypothesis") or {}
    file = str(h.get("file", ""))
    shown = os.path.relpath(file, root) if root and file.startswith(str(root)) else Path(file).name
    return f"<code>{_e(shown)}::{_e(h.get('function', ''))}</code>"


def _expression(result: dict) -> str:
    return f"<code>{_e((result.get('hypothesis') or {}).get('suspect_expression', ''))}</code>"


def _counterexample(result: dict) -> str:
    replay = result.get("replay") or {}
    parts = []
    if replay.get("exception_type"):
        parts.append(f"levanta <code>{_e(replay['exception_type'])}</code>")
    if replay.get("arguments") is not None:
        parts.append(f"argumentos <code>{_e(replay['arguments'])}</code>")
    if replay.get("inputs") is not None:
        parts.append(f"escolhas do ESBMC <code>{_e(replay['inputs'])}</code>")
    return "; ".join(parts) or '<span class="note">não registrado</span>'


def _test(result: dict) -> str:
    test = result.get("pytest") or {}
    if test.get("path"):
        return f"<code>{_e(test['path'])}</code> ({_e(test.get('status'))})"
    return f'<span class="note">{_e(test.get("reason") or "nenhum gerado")}</span>'


def _table(head: list[str], rows: list[list[str]]) -> str:
    if not rows:
        return '<p class="note">Nenhum.</p>'
    cells = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>" for row in rows)
    return "<table><tr>" + "".join(f"<th>{_e(h)}</th>" for h in head) + f"</tr>{cells}</table>"


def _cost(report: dict) -> str:
    detection = report.get("detection") or {}
    cost = report.get("cost_usd") or {}

    def money(value):
        return "não medido" if value is None else f"US$ {value:.2f}"

    verify_tokens = report.get("verification_tokens")
    rows = [["Detecção", _e(detection.get("tokens", "não medido")), money(cost.get("detection"))],
            ["Montagem e verificação", "não medido" if verify_tokens is None else _e(verify_tokens),
             money(cost.get("spec"))]]
    return (_table(["Etapa", "Tokens", "Custo"], rows)
            + '<p class="note">Pela assinatura (claude_cli, codex) não há preço por token: o custo fica "não medido". '
              "Tokens do agente não são informados pela sessão.</p>")


def render_html(report: dict) -> str:
    results: list[dict] = report.get("results") or []
    config = report.get("config") or {}
    root = config.get("root")
    detection = report.get("detection") or {}
    verdicts = [r.get("verdict", "") for r in results]
    counts, unmapped = split_groups(verdicts)
    out = ["<!DOCTYPE html>", '<html lang="pt-BR"><head><meta charset="utf-8">',
           '<meta name="viewport" content="width=device-width,initial-scale=1">',
           f"<title>Relatório: {_e(Path(str(root or '')).name or 'scan')}</title><style>{_STYLE}</style></head><body>",
           f"<h1>Relatório da verificação de {_e(root or '')}</h1>",
           f'<p class="note">Modelo: {_e(config.get("model") or "não registrado")}. Gerado em '
           f"{_e(report.get('created_at', ''))}. {_e(detection.get('functions', 0))} função(ões) analisada(s), "
           f"{len(results)} hipótese(s) enviada(s) ao ESBMC.</p>"]
    failed = [row for row in detection.get("functions_detail", []) if row.get("error")]
    if detection.get("failed"):
        out.append(f'<div class="warn"><b>A detecção falhou em {_e(detection["failed"])} de '
                   f'{_e(detection.get("functions"))} funções.</b> O relatório não diz nada sobre elas.<ul>'
                   + "".join(f"<li><code>{_e(row.get('function'))}</code>: {_e(str(row.get('error'))[:200])}</li>"
                             for row in failed[:10]) + "</ul></div>")

    out.append("<h2>Resumo em 5 grupos</h2>")
    out.append(_table(["Grupo", "Hipóteses"], [[_e(g), _e(counts[g])] for g in GROUPS]))
    if unmapped:
        out.append('<p class="note">Vereditos fora dos 5 grupos (braço do agente ou níveis de validação, ainda sem '
                   "grupo): " + ", ".join(f"<code>{_e(k)}</code> ({n})" for k, n in sorted(unmapped.items())) + ".</p>")

    confirmed = sorted((r for r in results if r.get("verdict") in _CONFIRMED and not public_api_missed(r)),
                       key=lambda r: -len(evidence(r)))
    isolated = [r for r in results if public_api_missed(r)]
    out.append(f"<h2>Bugs confirmados pelo ESBMC ({len(confirmed)})</h2>")
    if confirmed:
        out.append('<p class="warn">Confirmado no programa de teste montado pelo pipeline. A entrada pode não ser '
                   "alcançável pelo código real: leia o código e reproduza fora do harness antes de reportar.</p>")
    out.append(_table(["Onde", "Expressão", "Contraexemplo", "Evidência", "Chamada pública", "Teste"],
                      [[_place(r, root), _expression(r), _counterexample(r),
                        _e(", ".join(evidence(r)) or "só ESBMC e replay"),
                        f"<code>{_e((r.get('public_entry') or {}).get('call'))}</code>"
                        if (r.get("public_entry") or {}).get("call") else '<span class="note">não checada</span>',
                        _test(r)] for r in confirmed]))
    if isolated:
        out.append(f"<h2>Confirmados só no programa de teste ({len(isolated)})</h2>")
        out.append('<p class="note">O ESBMC quebrou a função no programa de teste, mas nenhuma chamada pública levantou o '
                   "mesmo erro (por exemplo, um <code>None</code> que o harness inventou). Pista, não bug.</p>")
        out.append(_table(["Onde", "Expressão", "Contraexemplo", "Por que não chegou pela API"],
                          [[_place(r, root), _expression(r), _counterexample(r),
                            _e(f"{(r.get('public_entry') or {}).get('status')}: "
                               f"{(r.get('public_entry') or {}).get('reason', '')}")] for r in isolated]))

    leads = [r for r in results if r.get("verdict") in _LEADS]
    out.append(f"<h2>Pistas, não bugs ({len(leads)})</h2>")
    out.append(_table(["Onde", "Expressão", "Por que é só pista", "Detalhe"],
                      [[_place(r, root), _expression(r), _e(_LEADS[r["verdict"]]), _e(r.get("reason", "")[:300])]
                       for r in leads]))

    rejected = [r for r in results if r.get("verdict") in _REJECTED]
    out.append(f"<h2>Falsos positivos barrados pelos controles ({len(rejected)})</h2>")
    out.append(_table(["Onde", "Expressão", "Veredito", "Motivo"],
                      [[_place(r, root), _expression(r), f"<code>{_e(r['verdict'])}</code>", _e(r.get("reason", "")[:300])]
                       for r in rejected]))

    rest = [r for r in results if r.get("verdict") not in _CONFIRMED | set(_LEADS) | _REJECTED]
    out.append(f"<h2>Suspeitas da LLM não confirmadas ({len(rest)})</h2>")
    out.append('<p class="note">"Seguro" do ESBMC vale até o limite de laços e de tempo usado; não é prova.</p>')
    by_verdict = Counter(r.get("verdict") for r in rest)
    for verdict, n in by_verdict.most_common():
        items = [r for r in rest if r.get("verdict") == verdict]
        out.append(f"<details><summary><code>{_e(verdict)}</code> ({n})</summary>"
                   + _table(["Onde", "Expressão", "Motivo"],
                            [[_place(r, root), _expression(r), _e(r.get("reason", "")[:300])] for r in items])
                   + "</details>")

    held = [(row, entry) for row in detection.get("functions_detail", []) for entry in row.get("held", [])]
    out.append(f"<h2>Suspeitas que o ESBMC não verifica ({len(held)})</h2>")
    out.append(_table(["Função", "Expressão", "Explicação da LLM"],
                      [[f"<code>{_e(row.get('function'))}</code>", f"<code>{_e(entry.get('expression'))}</code>",
                        _e(entry.get("explanation"))] for row, entry in held]))

    capped = detection.get("capped")
    if capped is not None:
        out.append(f"<h2>Fora da fila por economia ({len(capped)})</h2>")
        out.append('<p class="note">Suspeitas além do limite por função: não foram ao ESBMC, então não são nem bug '
                   "nem seguras.</p>")
        out.append(_table(["Função", "Expressão"], [[f"<code>{_e(c.get('function'))}</code>",
                                                     f"<code>{_e(c.get('expression'))}</code>"] for c in capped]))

    out.append("<h2>Custo</h2>")
    out.append(_cost(report))
    out.append("</body></html>")
    return "\n".join(out)
