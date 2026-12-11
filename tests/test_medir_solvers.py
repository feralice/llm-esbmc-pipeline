import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from medir_solvers import summarize, verdict_of


def test_verdict_of_reads_esbmc_output():
    assert verdict_of("...\nVERIFICATION SUCCESSFUL\n", 0) == "seguro"
    assert verdict_of("Counterexample:\nVERIFICATION FAILED\n", 1) == "violacao"
    assert verdict_of("VERIFICATION UNKNOWN\n", 1) == "desconhecido"
    assert verdict_of("ERROR: Timed out\n", 1) == "tempo_esgotado"
    assert verdict_of("ERROR: The z3 solver has not been built into this version of ESBMC, sorry\n", 1) == "solver_ausente"
    assert verdict_of("", 139) == "erro"


def test_summarize_counts_decided_and_time_per_solver():
    rows = [{"task": "a", "solver": "z3", "verdict": "seguro", "seconds": 1.0},
            {"task": "b", "solver": "z3", "verdict": "tempo_esgotado", "seconds": 20.0},
            {"task": "a", "solver": "cvc5", "verdict": "violacao", "seconds": 3.0},
            {"task": "b", "solver": "cvc5", "verdict": "seguro", "seconds": 5.0}]
    out = summarize(rows)
    assert out["z3"] == {"tarefas": 2, "decididas": 1, "tempo_total": 21.0}
    assert out["cvc5"] == {"tarefas": 2, "decididas": 2, "tempo_total": 8.0}
