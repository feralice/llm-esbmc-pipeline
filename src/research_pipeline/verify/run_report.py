"""One run's results as a report: confirmed bugs with their test, what the controls rejected, and what
stayed an LLM suspicion with the reason ESBMC could not decide it. Reads results only; runs nothing."""

from __future__ import annotations

import os
from collections import defaultdict
from pathlib import Path

from .input_range import narrowings
from .levels import limit_group
from .outcome import CHECKED
from .verdict_groups import groups_markdown

_CONFIRMED = ("CONFIRMED",)
_HANDLED = ("HANDLED_BY_CALLER",)
# ESBMC confirmed it on a body the agent changed: evidence, never a confirmed bug of the real code.
_SIMPLIFIED = ("CONFIRMED_SIMPLIFIED",)
# ESBMC decided nothing; CPython alone raised the exception at the suspect expression, past the same controls.
_CPYTHON = ("REPRODUCED_CPYTHON",)
_REJECTED = ("FIXED_ALSO_FAILS", "BEHAVIOUR_CHANGED", "STUB_INDUCED")


def public_api_missed(result: dict) -> bool:
    """A CONFIRMED whose public-entry check ran (B5) and found no public call that raises the same error: ESBMC broke
    the function only inside the test program. Shown as a lead, never as a bug; the verdict in the JSON is unchanged."""
    entry = result.get("public_entry") or {}
    return result.get("verdict") in _CONFIRMED and bool(entry.get("checked")) and entry.get("status") != "confirmed_public"


def narrowed_safe(results: list[dict]) -> list[tuple[dict, list]]:
    """Results where ESBMC said "safe" (NOT_CONFIRMED) on a program whose driver narrowed an input before the target
    ran, with the narrowings (Evident, section 4.3.1; ``input_range``). Information only: no verdict changes.
    A result without a readable program, or whose program does not parse, is skipped."""
    found = []
    for result in results:
        path = result.get("program_path")
        if result["verdict"] != "NOT_CONFIRMED" or not path:
            continue
        try:
            source = Path(path).read_text(encoding="utf-8")
            hits = narrowings(source, result["hypothesis"]["function"])
        except (OSError, SyntaxError, ValueError, RecursionError):
            continue
        if hits:
            found.append((result, hits))
    return found


def _where(result: dict, root: str | Path | None = None) -> str:
    h = result["hypothesis"]
    return _place(h["file"], h["function"], root)


def _place(file: str, function: str, root: str | Path | None) -> str:
    # A repository has many __init__.py: under a scanned root, the path relative to it tells them apart.
    return f"`{os.path.relpath(file, root) if root else Path(file).name}::{function}`"


def evidence(result: dict) -> list[str]:
    """The checks a confirmation passed beyond ESBMC and the CPython replay, strongest audit first."""
    # Only a clean run of the fixed version counts; an unavailable one says nothing (value_oracle.apply_control).
    control, diff = result.get("control"), result.get("differential") or {}
    return [label for label, passed in (
        ("teste", (result.get("pytest") or {}).get("status") == "reproduces"),
        ("versão corrigida passa", (control or {}).get("status") == "not_reproduced"),
        ("diferencial real", diff.get("preservation") == "preservada"),
        ("escapa do try do chamador", (result.get("caller_handlers") or {}).get("status") == "escapes_handler"))
        if passed]


_HANDLER_TEXT = {
    "escapes_handler": "um chamador tem try em volta da chamada, mas não captura esta exceção (o autor esperava "
                       "erro ali; vale ler primeiro, mas a entrada ainda pode ter sido inventada pelo harness)",
    "caught_by_caller": "todo caminho de chamadores captura a exceção (não chega a quem usa a API por eles)",
    "partly_caught": "alguns caminhos de chamadores capturam a exceção, outros não",
    "unclear_handler": "um chamador captura uma exceção do projeto; não se sabe se cobre esta",
    "no_handler": "nenhum try nos chamadores que o grafo resolve",
    "no_caller": "o grafo não mostra chamador",
}


def handler_text(result: dict) -> str:
    """One line on the callers' ``try``/``except`` around the confirmed failure (verify/caller_handlers.py)."""
    record = result.get("caller_handlers") or {}
    if not record.get("checked"):
        return ""
    text = _HANDLER_TEXT.get(record.get("status"), str(record.get("status")))
    sites = [f"{s['caller']} (linha {s['line']}: except {', '.join(s['handlers'])})" for s in record.get("sites", [])
             if s.get("outcome") in ("escapes", "caught", "unclear")]
    return text + (f"; {'; '.join(dict.fromkeys(sites))}" if sites else "")


def _confirmed(result: dict, root: str | Path | None = None) -> str:
    replay, test = result.get("replay") or {}, result.get("pytest") or {}
    checks = evidence(result)
    line = (f"- {_where(result, root)}: `{result['hypothesis'].get('suspect_expression', '')}`"
            f" (evidência: {', '.join(checks) if checks else 'só ESBMC e replay' if result['verdict'] in _CONFIRMED else 'só o CPython'})")
    if replay.get("exception_type"):
        line += f" levanta `{replay['exception_type']}`"
        if replay.get("arguments") is not None:
            line += f" com argumentos observados `{replay['arguments']}`"
        else:
            line += " (argumentos da função não registrados)"
        if replay.get("inputs") is not None:
            line += f"; escolhas nondet do replay: `{replay['inputs']}`"
    if handler_text(result):
        line += f". Tratamento nos chamadores: {handler_text(result)}"
    state = result.get("harness_state")
    if isinstance(state, dict) and "generated_attributes" in state:
        line += f". Atributos gerados: `{state['generated_attributes']}`"
    else:
        line += ". Estado do harness não registrado"
    if test.get("path"):
        return line + f". Teste: `{test['path']}` ({test.get('status')})."
    return line + f". Sem teste: {test.get('reason') or 'nenhum gerado'}."


def render_run_report(results: list[dict], held: list[dict] | None = None,
                      detection: tuple[int, list[str]] | None = None, root: str | Path | None = None,
                      duplicates: list[dict] | None = None) -> str:
    """``held``: findings the detection itself marked as not verifiable by ESBMC (a wrong value, the
    environment), each with ``file``, ``function``, ``expression`` and ``explanation``. ``detection``: how many
    functions were analysed and the errors of those that failed, so a failed scan never reads as a clean one."""
    confirmed = sorted((r for r in results if r["verdict"] in _CONFIRMED and not public_api_missed(r)),
                       key=lambda r: -len(evidence(r)))
    isolated = [r for r in results if public_api_missed(r)]
    handled = [r for r in results if r["verdict"] in _HANDLED]
    simplified = [r for r in results if r["verdict"] in _SIMPLIFIED]
    cpython = sorted((r for r in results if r["verdict"] in _CPYTHON), key=lambda r: -len(evidence(r)))
    rejected = [r for r in results if r["verdict"] in _REJECTED]
    suspicions: dict[str, list[dict]] = defaultdict(list)
    for r in results:
        if r["verdict"] not in _CONFIRMED + _SIMPLIFIED + _CPYTHON + _REJECTED:
            # A harness defect is the agent's to fix, never a limit of ESBMC.
            group = (r["verdict"] if r["verdict"] in CHECKED else
                     "harness_broken" if r["verdict"] == "HARNESS_BROKEN" else limit_group(r["verdict"], r.get("reason", "")))
            suspicions[group].append(r)
    narrowed = narrowed_safe(results)
    failures = []
    if detection is not None and detection[1]:
        total, errors = detection
        failures = [f"## A detecção falhou em {len(errors)} de {total} funções", "",
                    "Essas funções não foram analisadas: o relatório abaixo não diz nada sobre elas.", "",
                    *(f"- {error[:200]}" for error in errors[:10]), ""]
    lines = ["# Relatório da rodada", "", *failures,
             (f"{len(results)} hipóteses: {len(confirmed)} confirmadas pelo ESBMC (isoladas), {len(handled)} tratadas "
              f"pelo chamador, {len(rejected)} barradas pelos "
              f"controles, {len(simplified)} confirmadas só em código simplificado, {len(cpython)} reproduzidas só no "
              f"CPython, {len(results) - len(confirmed) - len(rejected) - len(simplified) - len(cpython)} não confirmadas (o ESBMC disse seguro, "
              "não decidiu, ou o harness não chegou a rodar)."), "",
             *groups_markdown([r["verdict"] for r in results]),
             f"## Confirmados isolados ({len(confirmed)})", "",
             *(["confirmado no harness; a entrada usada pode não ser alcançável pelo código real; leia o código e reproduza fora do harness antes de reportar.",
                "Exige auditoria manual antes de reportar.", ""] if confirmed else []),
             *(_confirmed(r, root) for r in confirmed), "",
             *([f"## Confirmados só no programa de teste ({len(isolated)})", "",
                "O ESBMC quebrou a função no programa de teste, mas a checagem pela entrada pública não achou chamada "
                "pública que levante o mesmo erro (por exemplo, um `None` que o harness inventou). Pista, não bug.", "",
                *(f"- {_where(r, root)}: `{r['hypothesis'].get('suspect_expression', '')}`; "
                  f"{(r.get('public_entry') or {}).get('status')}: {(r.get('public_entry') or {}).get('reason', '')}"
                  + (f". Chamadores: {handler_text(r)}" if handler_text(r) else "")
                  for r in sorted(isolated, key=lambda r: -len(evidence(r)))), ""] if isolated else []),
             f"## Tratados pelo chamador ({len(handled)})", "",
             "O ESBMC confirmou a exceção na função isolada, mas todo chamador conhecido a captura. Não chega ao usuário "
             "por esse caminho.", "",
             *(f"- {_where(r, root)}: {r.get('reason', '')}" for r in handled), "",
             f"## Reproduzidos só no CPython ({len(cpython)})", "",
             "O ESBMC não chegou a um veredito; o CPython levantou o erro na expressão suspeita, com o corpo original e",
             "os mesmos controles. Evidência de execução, sem prova formal.", "",
             *(_confirmed(r, root) for r in cpython), "",
             f"## Confirmados em código simplificado ({len(simplified)})", "",
             "O agente mudou o corpo da função para o ESBMC aceitar: valem como pista, não como bug do código real.",
             "", *(f"- {_where(r, root)}: {r.get('reason', '')}" for r in simplified), "",
             f"## Falsos positivos barrados pelos controles ({len(rejected)})", "",
             *(f"- {_where(r, root)}: {r['verdict']}, {r.get('reason', '')}" for r in rejected), "",
             f"## Seguros com entrada estreitada ({len(narrowed)})", "",
             "O ESBMC disse seguro, mas o programa montado fixou ou restringiu uma entrada antes de chamar a função "
             "(constante, `__ESBMC_assume` ou saída antecipada). O ESBMC não viu os valores que ficaram de fora, "
             "então \"seguro\" vale só para os valores permitidos e não é prova. Esta lista só informa; nenhum "
             "veredito mudou.", "",
             *(f"- {_where(r, root)}: " + "; ".join(f"{n.kind} em `{n.name}`: `{n.text}`" for n in hits)
               for r, hits in narrowed), "",
             *([f"## Suspeitas do LLM que o ESBMC não verifica ({len(held)})", "",
                *(f"- {_place(h['file'], h['function'], root)}: `{h['expression']}`. {h['explanation']}"
                  + (" Hipótese original refeita com definições; preservada como histórico." if h.get("retried") else "")
                  + (f" Falha na refação: {h['retry_error']}" if h.get("retry_error") else "")
                  for h in held), ""] if held is not None else []),
             "## Suspeitas do LLM", ""]
    for group in sorted(suspicions):
        lines += [f"### {group} ({len(suspicions[group])})", "",
                  *(f"- {_where(r, root)}: {r['verdict']}, {r.get('reason', '')[:200]}" for r in suspicions[group]), ""]
    from ..scan.dedupe import duplicates_markdown
    return "\n".join(lines) + duplicates_markdown(duplicates or [], results)
