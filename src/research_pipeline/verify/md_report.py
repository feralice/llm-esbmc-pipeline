"""The scan's ``relatorio.md``: the report a person reads first, in Markdown that renders well on GitHub, VS Code
and Obsidian. Summary on top, one card per confirmed bug, tables for the rest, suspicions folded by reason, and no
empty section. The full listing stays in ``relatorio_detalhado.md``. Reads ``scan_report.json`` only.

Same rules as the other reports: a suspicion is never shown as a bug, and what was not measured says so.
"""

from __future__ import annotations

import os
from collections import defaultdict
from pathlib import Path

from .report_buckets import buckets, why_unconfirmed
from .run_report import evidence, handler_text


def _cell(value: object, limit: int = 160) -> str:
    text = " ".join(str("" if value is None else value).split())
    text = text if len(text) <= limit else text[: limit - 1] + "…"
    return text.replace("|", "\\|")


def _code(value: object, limit: int = 120) -> str:
    text = _cell(value, limit)
    safe = text.replace("`", "'")
    return f"`{safe}`" if text else ""


def _where(result: dict, root: str | None) -> str:
    h = result.get("hypothesis") or {}
    file = str(h.get("file", ""))
    shown = os.path.relpath(file, root) if root and file.startswith(str(root)) else Path(file).name
    return f"`{shown}::{h.get('function', '')}`"


def _expression(result: dict) -> str:
    return _code((result.get("hypothesis") or {}).get("suspect_expression", ""))


def _error(result: dict) -> str:
    replay = result.get("replay") or {}
    kind, message = replay.get("exception_type"), replay.get("message")
    if not kind:
        return "não registrado"
    return _code(f"{kind}: {message}" if message else kind)


def _inputs(result: dict) -> str:
    replay = result.get("replay") or {}
    arguments = replay.get("arguments")
    if isinstance(arguments, dict) and any("not captured" not in str(v) for v in arguments.values()):
        return _code(arguments, 200)
    if arguments is not None and not isinstance(arguments, dict):
        return _code(arguments, 200)
    if replay.get("inputs") is not None:
        return f"escolhas do ESBMC {_code(replay['inputs'], 200)}"
    return "não registrada"


def _card(index: int, result: dict, root: str | None) -> list[str]:
    replay, test, entry = result.get("replay") or {}, result.get("pytest") or {}, result.get("public_entry") or {}
    title = f"### {index}. {_where(result, root)}" + (f" · `{replay['exception_type']}`"
                                                       if replay.get("exception_type") else "")
    public = (_code(entry["call"]) if entry.get("call") else
              "não checada (rode com `--public-entry-check`)" if not entry.get("checked") else _cell(entry.get("status")))
    rows = [("Expressão suspeita", _expression(result)), ("Erro", _error(result)),
            ("Entrada que quebra", _inputs(result)), ("Chamada pública", public),
            ("Tratamento nos chamadores", _cell(handler_text(result) or "não checado")),
            ("Evidência", _cell(", ".join(evidence(result)) or "ESBMC e reexecução no Python")),
            ("Teste", f"{_code(test['path'], 200)} ({_cell(test.get('status'))})" if test.get("path")
             else _cell(test.get("reason") or "nenhum gerado")),
            ("Programa de teste", _code(result.get("program_path"), 200) or "não registrado")]
    return [title, "", "| | |", "|---|---|", *(f"| **{k}** | {v} |" for k, v in rows), ""]


def _table(head: list[str], rows: list[list[str]]) -> list[str]:
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head), *("| " + " | ".join(r) + " |" for r in rows), ""]


def _tokens(value: object) -> str:
    return f"{value:,}".replace(",", ".") if isinstance(value, int) else "não medido"


def render_markdown(report: dict) -> str:
    results: list[dict] = report.get("results") or []
    config, detection = report.get("config") or {}, report.get("detection") or {}
    root = config.get("root")
    b = buckets(results)
    held = [(row, entry) for row in detection.get("functions_detail", []) for entry in row.get("held", [])]
    capped = detection.get("capped")
    failed = [row for row in detection.get("functions_detail", []) if row.get("error")]
    name = Path(str(root or "scan")).name

    lines = [f"# Relatório: {name}", "",
             f"_{_cell(root, 200)} · modelo {_cell(config.get('model') or 'não registrado')} · "
             f"{_cell(str(report.get('created_at', ''))[:16].replace('T', ' '))}_", ""]
    headline = (f"**{len(b.confirmed)} bug(s) para olhar primeiro**" if b.confirmed
                else "**Nenhum bug confirmado nesta rodada.**")
    lines += [f"> {headline} · {len(b.leads)} pista(s) · {len(b.unconfirmed)} suspeita(s) não confirmada(s) · "
              f"{len(held)} fora do alcance do ESBMC", ">",
              f"> {detection.get('functions', 0)} função(ões) analisada(s), {len(results)} suspeita(s) enviada(s) ao "
              "ESBMC.", ""]
    if detection.get("failed"):
        lines += ["> [!WARNING]", f"> A detecção falhou em {detection['failed']} de {detection.get('functions')} "
                  "funções; o relatório não diz nada sobre elas: "
                  + ", ".join(_code(row.get("function")) for row in failed[:10]), ""]

    summary = [["🐞 Confirmados pelo ESBMC", str(len(b.confirmed)),
                "o ESBMC achou uma entrada que quebra e o Python reproduziu; ler o código antes de reportar"],
               ["🔍 Pistas", str(len(b.leads)), "parecem bug, mas falta uma confirmação (motivo na tabela)"],
               ["🛡️ Barrados pelos controles", str(len(b.rejected)), "falsos positivos que o pipeline pegou"],
               ["💭 Não confirmadas", str(len(b.unconfirmed)), "o ESBMC disse seguro ou não conseguiu verificar"],
               ["📝 Fora do alcance do ESBMC", str(len(held)), "a própria LLM disse que não dá para verificar"]]
    if capped is not None:
        summary.append(["⏭️ Fora da fila por economia", str(len(capped)), "não foram ao ESBMC: nem bug nem seguras"])
    lines += ["## Resumo", "", *_table(["", "Quantas", "O que significa"], summary)]

    if b.confirmed:
        lines += ["## 🐞 Confirmados pelo ESBMC", "",
                  "Confirmado no programa de teste montado pelo pipeline. Antes de abrir issue: ler o código e "
                  "reproduzir fora do harness.", ""]
        for index, result in enumerate(b.confirmed, 1):
            lines += _card(index, result, root)
    if b.leads:
        lines += ["## 🔍 Pistas (não são bugs)", "",
                  *_table(["Onde", "Expressão", "Erro", "Por que é só pista"],
                          [[_where(r, root), _expression(r), _error(r), _cell(why)] for r, why in b.leads])]
    if b.rejected:
        lines += ["## 🛡️ Barrados pelos controles", "",
                  *_table(["Onde", "Expressão", "Controle", "Motivo"],
                          [[_where(r, root), _expression(r), _code(r.get("verdict")), _cell(r.get("reason"))]
                           for r in b.rejected])]
    if b.unconfirmed:
        lines += ["## 💭 Suspeitas da LLM não confirmadas", "",
                  "\"Seguro\" do ESBMC vale até o limite de laços e de tempo usado; não é prova.", ""]
        by_why: dict[str, list[dict]] = defaultdict(list)
        for result in b.unconfirmed:
            by_why[why_unconfirmed(result)].append(result)
        for why, items in sorted(by_why.items(), key=lambda kv: -len(kv[1])):
            lines += [f"<details><summary>{why} ({len(items)})</summary>", "",
                      *_table(["Onde", "Expressão", "Detalhe"],
                              [[_where(r, root), _expression(r), _cell(r.get("reason"), 140)] for r in items]),
                      "</details>", ""]
    if held:
        lines += ["## 📝 Suspeitas fora do alcance do ESBMC", "",
                  "A LLM marcou como não verificáveis (resultado errado, ambiente). Ficam para leitura humana.", "",
                  *_table(["Função", "Expressão", "Explicação da LLM"],
                          [[_code(row.get("function")), _code(entry.get("expression")),
                            _cell(entry.get("explanation"), 220)] for row, entry in held])]
    if capped:
        lines += ["<details><summary>⏭️ Fora da fila por economia (" + str(len(capped)) + ")</summary>", "",
                  *_table(["Função", "Expressão"], [[_code(c.get("function")), _code(c.get("expression"))]
                                                     for c in capped]), "</details>", ""]

    cost = report.get("cost_usd") or {}
    paid = [v for v in (cost.get("detection"), cost.get("spec")) if v is not None]
    lines += ["## Custo", "", *_table(["Etapa", "Tokens"],
                                      [["Detecção", _tokens(detection.get("tokens"))],
                                       ["Montagem e verificação", _tokens(report.get("verification_tokens"))]]),
              f"Custo informado pelo backend: {'US$ ' + format(sum(paid), '.2f').replace('.', ',') if paid else 'não medido'} "
              "(pela assinatura é um equivalente, não dinheiro pago).", "",
              "---", "",
              "_Gerado pelo llm-esbmc. Lista completa em `relatorio_detalhado.md`; a mesma visão em página: "
              "`relatorio.html`._", ""]
    return "\n".join(lines)
