"""Five groups for the table of results; the verdict names themselves are kept in the JSON.

Grouping chosen by the assistant on 13/12/2026 at Fernanda's request ("ok"); she may change it.
"""

from __future__ import annotations

from . import outcome as o

CONFIRMED_GROUP = "confirmado"
VIOLATION_UNCONFIRMED = "violação sem confirmação completa"
NOT_CONFIRMED_GROUP = "não confirmado"
NOT_VERIFIED = "não deu para verificar"
LLM_ONLY_GROUP = "só a LLM disse"

GROUPS = (CONFIRMED_GROUP, VIOLATION_UNCONFIRMED, NOT_CONFIRMED_GROUP, NOT_VERIFIED, LLM_ONLY_GROUP)

_BY_GROUP = {
    CONFIRMED_GROUP: (o.CONFIRMED, o.VALUE_CONFIRMED),
    VIOLATION_UNCONFIRMED: (o.UNVALIDATED, o.OTHER_FAILURE, o.ESBMC_MISSED, o.BOUND_INCONCLUSIVE,
                            o.HANDLED_BY_CALLER, o.DEPENDS_ON_LIBRARY, o.INVENTED_NONE, o.INVENTED_KEY,
                            o.VALUE_VIOLATION, o.REPRODUCED_CPYTHON),
    NOT_CONFIRMED_GROUP: (o.NOT_CONFIRMED, o.NOT_CONFIRMED_VACUOUS, o.PROPERTY_REJECTED, o.SIMPLIFIED_INCONCLUSIVE,
                          o.NOT_REPRODUCED_CPYTHON),
    NOT_VERIFIED: (o.UNSUPPORTED, o.ESBMC_TIMEOUT, o.ESBMC_OUT_OF_MEMORY, o.ESBMC_ERROR, o.MISSING_DEPENDENCY, o.SPEC_FAILED,
                   o.GROUNDING_FAILED, o.NO_SOURCE, o.PIPELINE_ERROR),
    LLM_ONLY_GROUP: (o.LLM_ONLY,),
}
GROUP_OF = {verdict: group for group, verdicts in _BY_GROUP.items() for verdict in verdicts}


def group_of(verdict: str) -> str:
    """Group of a verdict name; an unknown name is an error, so a new verdict cannot go uncounted."""
    return GROUP_OF[verdict]


def count_groups(verdicts: list[str]) -> dict[str, int]:
    counts = dict.fromkeys(GROUPS, 0)
    for verdict in verdicts:
        counts[group_of(verdict)] += 1
    return counts


def split_groups(verdicts: list[str]) -> tuple[dict[str, int], dict[str, int]]:
    """For a report: counts per group, and apart, by name, the verdicts no group maps (those of the agent arm
    and of the validation levels). They are shown as they are, never put in a group nobody chose."""
    counts: dict[str, int] = dict.fromkeys(GROUPS, 0)
    unmapped: dict[str, int] = {}
    for verdict in verdicts:
        if verdict in GROUP_OF:
            counts[GROUP_OF[verdict]] += 1
        else:
            unmapped[verdict] = unmapped.get(verdict, 0) + 1
    return counts, unmapped


def groups_markdown(verdicts: list[str]) -> list[str]:
    counts, unmapped = split_groups(verdicts)
    lines = ["**Resumo em 5 grupos**", "", "| Grupo | Hipóteses |", "|---|---|",
             *(f"| {group} | {counts[group]} |" for group in GROUPS)]
    if unmapped:
        lines += ["", "Vereditos fora dos 5 grupos (braço do agente ou níveis de validação; ainda sem grupo): "
                  + ", ".join(f"`{name}` ({n})" for name, n in sorted(unmapped.items())) + "."]
    return lines + [""]
