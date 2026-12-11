import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from contar_publicas_com_suposicao import count


def hyp(function, verdict="CONFIRMED", assumed=False):
    return {"hypothesis": {"function": function}, "verdict": verdict,
            "attempts": [{"caller_assumptions": ["x > 0"] if assumed else []}]}


def test_counts_public_functions_with_assumption_or_handled_by_caller():
    total = count([hyp("read", assumed=True), hyp("_read", assumed=True),
                   hyp("Codec.decode", "HANDLED_BY_CALLER"), hyp("write")])
    assert total["hipoteses"] == 4 and total["publicas"] == 3
    assert total["publicas_com_suposicao"] == 1 and total["publicas_handled_by_caller"] == 1
