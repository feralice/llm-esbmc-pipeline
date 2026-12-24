"""Where each result of a scan goes in the reports a person reads (``relatorio.md`` and ``relatorio.html``).

One place for the rule, so the page and the Markdown never disagree. Reads results only; changes no verdict.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .run_report import evidence, public_api_missed

CONFIRMED = {"CONFIRMED", "VALUE_CONFIRMED"}
LEADS = {"CONFIRMED_SIMPLIFIED": "confirmado só em código simplificado pelo agente",
         "REPRODUCED_CPYTHON": "reproduzido só no CPython, sem veredito do ESBMC",
         "HANDLED_BY_CALLER": "todo chamador conhecido captura a exceção",
         "DEPENDS_ON_LIBRARY": "depende de valor inventado por stub de função chamada",
         "INVENTED_NONE": "depende de None inventado: o código não mostra que esse valor pode ser None",
         "INVENTED_KEY": "depende de chave ausente inventada: o código não trata essa chave como opcional"}
REJECTED = {"FIXED_ALSO_FAILS", "BEHAVIOUR_CHANGED", "STUB_INDUCED"}
ISOLATED_REASON = "confirmado só no programa de teste: nenhuma chamada pública levantou o mesmo erro"

# Plain words for the verdicts of the suspicions that were not confirmed.
UNCONFIRMED_WHY = {
    "NOT_CONFIRMED": "o ESBMC disse seguro (até o limite de laços e de tempo; não é prova)",
    "NOT_CONFIRMED_VACUOUS": "o ESBMC disse seguro, mas o programa não chegou à expressão",
    "SIMPLIFIED_INCONCLUSIVE": "seguro só no programa simplificado: inconclusivo",
    "NOT_REPRODUCED_CPYTHON": "a execução em Python, sem o ESBMC, não reproduziu a falha",
    "PROPERTY_REJECTED": "a propriedade escrita pela LLM foi recusada",
    "LLM_ONLY": "o ESBMC não conseguiu verificar o programa montado",
    "UNSUPPORTED": "o ESBMC não aceitou o programa montado",
    "ESBMC_TIMEOUT": "o ESBMC esgotou o tempo",
    "ESBMC_OUT_OF_MEMORY": "o ESBMC foi morto por falta de memória da máquina",
    "BOUND_INCONCLUSIVE": "o limite de laços não bastou",
    "UNVALIDATED": "o ESBMC achou violação, mas o Python não reproduziu",
    "OTHER_FAILURE": "o ESBMC achou outra falha, não a suspeita",
    "HARNESS_BROKEN": "o programa de teste montado estava quebrado",
}


@dataclass
class Buckets:
    confirmed: list[dict] = field(default_factory=list)  # ESBMC and CPython agree, and no check says otherwise
    leads: list[tuple[dict, str]] = field(default_factory=list)  # with the reason it is only a lead
    rejected: list[dict] = field(default_factory=list)  # stopped by the controls
    unconfirmed: list[dict] = field(default_factory=list)


def buckets(results: list[dict]) -> Buckets:
    out = Buckets()
    for result in results:
        verdict = result.get("verdict", "")
        if verdict in CONFIRMED:
            if public_api_missed(result):
                out.leads.append((result, ISOLATED_REASON))
            else:
                out.confirmed.append(result)
        elif verdict in LEADS:
            out.leads.append((result, LEADS[verdict]))
        elif verdict in REJECTED:
            out.rejected.append(result)
        else:
            out.unconfirmed.append(result)
    out.confirmed.sort(key=lambda r: -len(evidence(r)))
    return out


def why_unconfirmed(result: dict) -> str:
    return UNCONFIRMED_WHY.get(result.get("verdict", ""), result.get("verdict", "") or "sem veredito")
