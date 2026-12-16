from __future__ import annotations

import pytest

from research_pipeline.verify import outcome
from research_pipeline.verify.verdict_groups import GROUP_OF, GROUPS, count_groups, group_of


def test_every_verdict_of_the_main_list_has_a_group():
    # Verdicts of the agent arm and of the validation levels (STUB_INDUCED, HARNESS_BROKEN, FUZZ_*...) are not mapped yet.
    assert set(outcome.VERDICTS) <= set(GROUP_OF)
    assert outcome.NOT_CONFIRMED_VACUOUS in GROUP_OF


def test_groups_are_the_five_listed():
    assert len(GROUPS) == 5 and set(GROUP_OF.values()) == set(GROUPS)


def test_examples():
    assert group_of(outcome.CONFIRMED) == "confirmado"
    assert group_of(outcome.UNVALIDATED) == "violação sem confirmação completa"
    assert group_of(outcome.SIMPLIFIED_INCONCLUSIVE) == "não confirmado"
    assert group_of(outcome.ESBMC_TIMEOUT) == "não deu para verificar"
    assert group_of(outcome.LLM_ONLY) == "só a LLM disse"


def test_count_groups_includes_empty_groups():
    counts = count_groups([outcome.CONFIRMED, outcome.CONFIRMED, outcome.UNSUPPORTED])
    assert counts["confirmado"] == 2 and counts["não deu para verificar"] == 1 and counts["só a LLM disse"] == 0


def test_unknown_verdict_is_an_error():
    with pytest.raises(KeyError):
        group_of("NEW_VERDICT")
