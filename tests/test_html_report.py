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
