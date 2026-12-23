"""O que a LLM achou em cada bug, com o ESBMC como informação extra. Não chama LLM nem ESBMC.

    python scripts/achados_llm.py RODADA [RODADA...] [--gabarito ARQUIVO] [--saida ARQUIVO.md]

Conta todos os achados da LLM, inclusive os que ela marcou como não verificáveis e que por isso não foram ao ESBMC
(``rejected_findings``); ``auditar_rodada.py`` não vê esses. Níveis, cada um contém o seguinte:

- ``funcao``: algum achado na função do bug;
- ``linha``: ... e a expressão apontada está numa linha que o conserto mudou ou apagou, ou é a do gabarito.

O nível ``linha`` não prova que a explicação da LLM está certa: o relatório mostra a explicação para uma pessoa ler. Um
conserto que só acrescenta linhas não tem linha mudada, e então só vale a do gabarito. Escrito com Claude Code.

Um bug com várias partes (dataset/bugsinpy_completo, ``--gabarito .../partes.json``) conta uma vez, se alguma parte for
achada.
"""

from __future__ import annotations

import argparse
import ast
import difflib
import json
import re
import sys
import warnings
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from research_pipeline.v2_evaluator import at_bug_line  # noqa: E402

DEFAULT_TRUTH = Path("dataset/bugs_reais/ground_truths.json")


def _flat(text: str) -> str:
    return re.sub(r"\s+", "", text).replace('"', "'")


def changed_lines(buggy: str, fixed: str) -> set[int]:
    """1-based lines of the buggy file that the fix replaced or deleted, blank ones aside."""
    old, new = buggy.splitlines(), fixed.splitlines()
    rows: set[int] = set()
    for tag, start, end, _, _ in difflib.SequenceMatcher(None, old, new, autojunk=False).get_opcodes():
        if tag in ("replace", "delete"):
            rows |= {row + 1 for row in range(start, end) if old[row].strip()}
    return rows


def function_range(source: str, name: str) -> tuple[int, int] | None:
    """First and last line of ``Class.method`` or ``function``."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", SyntaxWarning)  # old projects have invalid escape sequences
        body = ast.parse(source).body
    node = None
    for part in name.split("."):
        node = next((n for top in body for n in ast.walk(top) if getattr(n, "name", None) == part), None)
        if node is None:
            return None
        body = node.body
    return node.lineno, node.end_lineno


def expression_lines(source: str, span: tuple[int, int], expression: str) -> set[int]:
    """Lines inside ``span`` where ``expression`` is written, spaces and quote style aside."""
    wanted = _flat(expression)
    text, owner = "", []
    for row, line in enumerate(source.splitlines()[span[0] - 1:span[1]], span[0]):
        flat = _flat(line)
        text += flat
        owner += [row] * len(flat)
    found: set[int] = set()
    start = text.find(wanted) if wanted else -1
    while start >= 0:
        found |= set(owner[start:start + len(wanted)])
        start = text.find(wanted, start + 1)
    return found


def findings_of(report: dict, file: str, functions: set[str]) -> list[dict]:
    """Every finding of the LLM on the bug's function, with the ESBMC verdict when it was sent."""
    verdicts = {(Path(r["hypothesis"]["file"]).name, r["hypothesis"]["function"], r["hypothesis"]["suspect_expression"]):
                r["verdict"] for r in report.get("results", [])}
    rows = []
    for key in ("candidates", "rejected_findings"):
        for item in report["detection"][key]:
            place = (Path(item["file"]).name, item["function"])
            # A function defined inside the bug's function is analysed on its own, as ``outer.inner``.
            if place[0] == file and any(f"{place[1]}.".startswith(f"{name}.") for name in functions):
                rows.append({**item, "verdict": verdicts.get((*place, item["expression"]), "sem veredito")
                             if key == "candidates" else "não enviado ao ESBMC"})
    return rows


def judge(report: dict, bug: dict, dataset: Path) -> dict:
    functions = {part.strip() for part in bug["function"].split("/")}
    rows = findings_of(report, bug["file"], functions)
    buggy, fixed = dataset / "arquivo_com_bug" / bug["file"], dataset / "arquivo_corrigido" / bug["file"]
    source = buggy.read_text(encoding="utf-8") if buggy.exists() and fixed.exists() else ""
    changed = changed_lines(source, fixed.read_text(encoding="utf-8")) if source else set()
    for row in rows:
        span = function_range(source, row["function"]) if source else None
        on_fix = bool(span and expression_lines(source, span, row["expression"]) & changed)
        # The parts of bugsinpy_completo have no labelled expression: only the lines the fix changed.
        row["na_linha"] = on_fix or ("expression" in bug and at_bug_line({**row, "suspect_expression": row["expression"]}, bug))
    return {"id": bug["id"], "tipo": bug.get("failure_kind") or "não registrado", "achados": rows,
            "funcao": bool(rows), "linha": any(row["na_linha"] for row in rows)}


def evaluated_bugs(run: Path, items: list[dict]) -> list[dict]:
    """The bugs the run looked at, found or not (a missed bug must stay in the denominator)."""
    units = json.loads((run / "v2_checkpoint.json").read_text(encoding="utf-8"))["detection_units"]
    keys = " ".join(units)
    return [item for item in items if re.search(rf"\b{re.escape(item['file'])}", keys)]


def join_parts(judged: list[dict], items: list[dict]) -> list[dict]:
    """One entry per bug: a fix over several functions counts as found when any of its parts is."""
    owner = {item["id"]: item.get("bug", item["id"]) for item in items}
    bugs: dict[str, dict] = {}
    for part in judged:
        bug = bugs.setdefault(owner[part["id"]], {**part, "id": owner[part["id"]], "achados": [], "funcao": False, "linha": False})
        bug["achados"] += part["achados"]
        bug["funcao"] |= part["funcao"]
        bug["linha"] |= part["linha"]
    return list(bugs.values())


def render(name: str, bugs: list[dict]) -> str:
    sent = [r for b in bugs for r in b["achados"] if r["na_linha"] and r["verdict"] != "não enviado ao ESBMC"]
    held = [r for b in bugs for r in b["achados"] if r["na_linha"] and r["verdict"] == "não enviado ao ESBMC"]
    lines = [f"# O que a LLM achou: {name}", "",
             f"- Bugs avaliados: {len(bugs)}",
             f"- LLM apontou a função: {sum(b['funcao'] for b in bugs)}",
             f"- LLM apontou a linha do bug: {sum(b['linha'] for b in bugs)}",
             f"- Achados na linha do bug: {len(sent)} enviados ao ESBMC, {len(held)} não enviados",
             f"- Extra: achados na linha do bug com `CONFIRMED` ou `VALUE_CONFIRMED`: "
             f"{sum(r['verdict'] in ('CONFIRMED', 'VALUE_CONFIRMED') for r in sent)}", "",
             "| Tipo de falha (gabarito) | Bugs | Função | Linha |", "|---|---|---|---|"]
    for kind in sorted({b["tipo"] for b in bugs}):
        group = [b for b in bugs if b["tipo"] == kind]
        lines.append(f"| {kind} | {len(group)} | {sum(b['funcao'] for b in group)} | {sum(b['linha'] for b in group)} |")
    for bug in bugs:
        status = "linha" if bug["linha"] else "só a função" if bug["funcao"] else "não achou"
        lines += ["", f"## {bug['id']} ({bug['tipo']}): {status}"]
        for row in bug["achados"]:
            why = " ".join((row.get("note") or row.get("violated_property") or "").split())
            lines.append(f"- {'**na linha**' if row['na_linha'] else 'outra linha'} `{' '.join(row['expression'].split())}` "
                         f"[{row['verdict']}]: {why}")
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("rodadas", nargs="+", type=Path)
    parser.add_argument("--gabarito", type=Path, default=DEFAULT_TRUTH)
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args(argv)
    items = json.loads(args.gabarito.read_text(encoding="utf-8"))["items"]
    parts = []
    for run in args.rodadas:
        report = json.loads((run / "v2_verify_report.json").read_text(encoding="utf-8"))
        judged = [judge(report, bug, args.gabarito.parent) for bug in evaluated_bugs(run, items)]
        parts.append(render(run.name, join_parts(judged, items)))
    text = "\n".join(parts)
    if args.saida:
        args.saida.write_text(text, encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
