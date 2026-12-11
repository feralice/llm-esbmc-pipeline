import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from auditar_rodada import audit, stage_of

ITEMS = [{"id": "b1", "file": "a.py", "function": "C.f / g", "expected_type": "KeyError"},
         {"id": "b2", "file": "b.py", "function": "h", "expected_type": "IndexError"}]


def result(file, function, verdict, replay=None):
    return {"hypothesis": {"file": f"dir/{file}", "function": function}, "verdict": verdict, "replay": replay}


def test_confirmed_needs_the_expected_exception():
    assert stage_of(result("a.py", "g", "CONFIRMED", {"exception_type": "KeyError"}), "KeyError") == "confirmado"
    assert stage_of(result("a.py", "g", "CONFIRMED", {"exception_type": "TypeError"}), "KeyError") == "esbmc_outra_excecao"


def test_each_bug_counts_once_at_its_best_stage():
    report = {"results": [result("a.py", "g", "LLM_ONLY"),
                          result("a.py", "C.f", "CONFIRMED", {"exception_type": "KeyError"})]}
    best = audit(report, ITEMS)
    assert best == {"b1": "confirmado", "b2": "sem_hipotese"}


def test_three_counting_levels_from_loosest_to_strictest():
    from auditar_rodada import count_levels

    items = [{"id": "b1", "file": "a.py", "function": "f", "expected_type": "KeyError", "expression": "x = d[k]"},
             {"id": "b2", "file": "b.py", "function": "h", "expected_type": "IndexError", "expression": "y = xs[i]"},
             {"id": "b3", "file": "c.py", "function": "k", "expected_type": "KeyError", "expression": "z = d[q]"}]

    def res(file, function, expression, verdict, exc=None):
        out = result(file, function, verdict, {"exception_type": exc} if exc else None)
        out["hypothesis"]["suspect_expression"] = expression
        return out

    report = {"results": [
        res("a.py", "f", "x = d[k]", "CONFIRMED", "KeyError"),  # right function, line and exception
        res("b.py", "h", "y = xs[i]", "CONFIRMED", "TypeError"),  # right line, other exception
        res("c.py", "k", "w = 1", "LLM_ONLY"),  # right function only
    ]}
    levels = count_levels(report, items)
    assert levels == {"funcao": 3, "linha": 2, "linha_e_excecao": 1}
    assert levels["linha_e_excecao"] <= levels["linha"] <= levels["funcao"]
