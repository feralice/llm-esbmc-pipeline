from research_pipeline.llm.prompt_variants import VARIANTS
from research_pipeline.llm.prompts import load_system_prompt


def _system(*variants: str) -> str:
    return load_system_prompt(include_smells=False, v2_detection=True, v2_variants=variants)


def test_a23_says_that_no_finding_is_a_valid_answer_and_keeps_the_output_format_last() -> None:
    assert "A23" in VARIANTS
    system = _system("A23")
    assert "NO FINDING IS A VALID ANSWER" in system
    assert system.index("NO FINDING IS A VALID ANSWER") < system.index("## OUTPUT: valid JSON")
    assert system != _system()


def test_a23_does_not_ask_to_report_without_context_unlike_a1() -> None:
    assert "report the finding anyway" in _system("A1")
    assert "report the finding anyway" not in _system("A2", "A12", "A23")
