import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from contar_confirmados_com_stub import invented_in_expression, summarize  # noqa: E402


def _result(expression, spec, verdict="CONFIRMED", state=None):
    return {"verdict": verdict, "hypothesis": {"hypothesis_id": "h", "expression": expression},
            "attempts": [{"spec": json.dumps(spec)}], "harness_state": state or {}}


def test_expression_using_a_stub_is_flagged():
    spec = {"params": {"p": "object"}, "stubs": {"p.iterdir": "list[object]"}}
    assert invented_in_expression("for x in p.iterdir(): pass", spec, {}) == ["p.iterdir"]


def test_expression_using_only_parameters_is_not_flagged():
    spec = {"params": {"n": "int"}, "stubs": {"other.read": "str"}}
    assert invented_in_expression("100 // n", spec, {}) == []


def test_generated_attribute_counts_as_invented():
    assert invented_in_expression("self.size // 2", {"params": {}}, {"generated_attributes": {"size": "int"}}) == ["size"]


def test_summary_counts_only_confirmed():
    rows = [_result("p.iterdir()", {"stubs": {"p.iterdir": "x"}}), _result("1 // n", {"params": {"n": "int"}}),
            _result("p.iterdir()", {"stubs": {"p.iterdir": "x"}}, verdict="LLM_ONLY")]
    out = summarize(rows)
    assert (out["confirmados"], out["com_valor_inventado"]) == (2, 1)
