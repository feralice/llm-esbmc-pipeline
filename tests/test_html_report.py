from research_pipeline.verify.html_report import render_html
from research_pipeline.verify.run_report import render_run_report


def _result(verdict, expression="xs[0]", **extra):
    return {"verdict": verdict, "reason": "motivo <x>",
            "hypothesis": {"file": "/r/m.py", "function": "f", "suspect_expression": expression}, **extra}


def _report(results, **extra):
    return {"config": {"root": "/r", "model": "m"},
            "detection": {"functions": 2, "failed": 0, "hypotheses": len(results), "held": 0, "tokens": 1200,
                          "functions_detail": []},
            "cost_usd": {"detection": 0.5, "spec": None}, "verification_tokens": None,
            "results": results, **extra}


def test_html_shows_confirmed_with_counterexample_and_escapes_text():
    confirmed = _result("CONFIRMED", "a < b", replay={"exception_type": "IndexError", "arguments": "([],)"},
                        pytest={"path": "tests/t.py", "status": "reproduces"})
    page = render_html(_report([confirmed, _result("NOT_CONFIRMED")]))
    assert page.startswith("<!DOCTYPE html>")
    assert "a &lt; b" in page and "a < b" not in page
    assert "IndexError" in page and "([],)" in page and "tests/t.py" in page
    assert "motivo &lt;x&gt;" in page


def test_html_has_the_five_groups_and_the_cost():
    page = render_html(_report([_result("CONFIRMED"), _result("ESBMC_TIMEOUT"), _result("LLM_ONLY")]))
    for group in ("confirmado", "violação sem confirmação completa", "não confirmado", "não deu para verificar",
                  "só a LLM disse"):
        assert group in page
    assert "1200" in page and "não medido" in page


def test_html_lists_agent_verdicts_outside_the_groups_by_name():
    page = render_html(_report([_result("HARNESS_BROKEN")]))
    assert "HARNESS_BROKEN" in page and "fora dos 5 grupos" in page


def test_html_says_when_detection_failed():
    report = _report([])
    report["detection"].update(failed=1, functions_detail=[{"function": "g", "error": "timeout"}])
    assert "A detecção falhou em 1 de 2" in render_html(report)


def test_markdown_report_has_the_group_table():
    text = render_run_report([_result("CONFIRMED"), _result("UNSUPPORTED"), _result("HARNESS_BROKEN")])
    assert "| confirmado | 1 |" in text and "| não deu para verificar | 1 |" in text
    assert "HARNESS_BROKEN" in text


def test_confirmed_that_the_public_api_did_not_reproduce_is_a_lead_not_a_bug():
    public = _result("CONFIRMED", "a", public_entry={"checked": True, "status": "confirmed_public", "call": "api(0)"})
    isolated = _result("CONFIRMED", "b", public_entry={"checked": True, "status": "not_reproduced", "reason": "r"})
    unchecked = _result("CONFIRMED", "c")
    page = render_html(_report([public, isolated, unchecked]))
    assert "Bugs confirmados pelo ESBMC (2)" in page and "api(0)" in page
    assert "Confirmados só no programa de teste (1)" in page
    text = render_run_report([public, isolated, unchecked])
    assert "## Confirmados isolados (2)" in text and "## Confirmados só no programa de teste (1)" in text


def test_markdown_report_has_summary_cards_and_no_empty_sections():
    from research_pipeline.verify.md_report import render_markdown

    confirmed = _result("CONFIRMED", "a|b", replay={"exception_type": "KeyError", "message": "'x'"},
                        public_entry={"checked": True, "status": "confirmed_public", "call": "api({})"})
    isolated = _result("CONFIRMED", "c", public_entry={"checked": True, "status": "not_reproduced", "reason": "r"})
    text = render_markdown(_report([confirmed, isolated, _result("NOT_CONFIRMED"), _result("NOT_CONFIRMED")]))
    assert "**1 bug(s) para olhar primeiro**" in text and "### 1. `m.py::f` · `KeyError`" in text
    assert "a\\|b" in text and "`api({})`" in text
    assert "## 🔍 Pistas (não são bugs)" in text and "nenhuma chamada pública" in text
    assert "o ESBMC disse seguro (até o limite de laços e de tempo; não é prova) (2)" in text
    assert "Barrados pelos controles" not in text.split("## Resumo")[1].split("## 🐞")[1]


def test_markdown_report_without_bugs_says_so():
    from research_pipeline.verify.md_report import render_markdown

    assert "Nenhum bug confirmado nesta rodada." in render_markdown(_report([_result("LLM_ONLY")]))
