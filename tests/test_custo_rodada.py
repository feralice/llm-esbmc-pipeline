import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from custo_rodada import cost_of, noise_of


def res(function, verdict, tokens=None, calls=1, seconds=None):
    out = {"hypothesis": {"file": "a.py", "function": function}, "verdict": verdict, "llm_calls": calls}
    if tokens is not None:
        out["tokens"] = tokens
    if seconds is not None:
        out["seconds"] = seconds
    return out


def test_cost_counts_what_the_report_has():
    report = {"results": [res("f", "CONFIRMED", 100, 2, 3.5), res("f", "UNSUPPORTED", 50, 3, 1.5), res("g", "CONFIRMED", 10)]}
    cost = cost_of(report)
    assert cost["hypotheses"] == 3 and cost["functions"] == 2 and cost["hypotheses_per_function"] == 1.5
    assert cost["llm_calls"] == 6 and cost["tokens"] == 160 and cost["seconds"] == 5.0
    assert cost["verdicts"] == {"CONFIRMED": 2, "UNSUPPORTED": 1}


def test_a_number_the_report_lacks_is_not_invented():
    cost = cost_of({"results": [res("f", "CONFIRMED")]})
    assert cost["tokens"] == "n/d" and cost["seconds"] == "n/d"


def test_noise_is_min_max_mean_over_repetitions():
    a = cost_of({"results": [res("f", "CONFIRMED", 10), res("g", "CONFIRMED", 10)]})
    b = cost_of({"results": [res("f", "CONFIRMED", 30), res("g", "NOT_CONFIRMED", 10)]})
    noise = noise_of([a, b])
    assert noise["CONFIRMED"] == {"min": 1, "max": 2, "mean": 1.5}
    assert noise["NOT_CONFIRMED"] == {"min": 0, "max": 1, "mean": 0.5}
    assert noise["tokens"] == {"min": 20, "max": 40, "mean": 30.0}


def test_detection_tokens_and_cost_come_from_the_telemetry_of_a_dataset_run():
    report = {"results": [res("f", "CONFIRMED", 100)],
              "telemetry": {"detection": {"tokens": 1000, "cost_usd": 0.25},
                            "synthesis": {"tokens": 4000, "cost_usd": 1.0}}}
    cost = cost_of(report)
    assert cost["detection_tokens"] == 1000 and cost["synthesis_tokens"] == 4000
    assert cost["cost_usd_reported"] == 1.25


def test_detection_tokens_of_a_scan_and_missing_cost_stays_unknown():
    report = {"results": [res("f", "CONFIRMED")], "detection": {"tokens": 700},
              "cost_usd": {"detection": None, "spec": None}}
    cost = cost_of(report)
    assert cost["detection_tokens"] == 700 and cost["synthesis_tokens"] == "n/d"
    assert cost["cost_usd_reported"] == "n/d"


def test_main_reads_a_scan_folder(tmp_path, capsys):
    import json

    from custo_rodada import main
    (tmp_path / "scan_report.json").write_text(json.dumps({"results": [], "detection": {"tokens": 5}}))
    assert main(["x", str(tmp_path)]) == 0
    assert '"detection_tokens": 5' in capsys.readouterr().out
