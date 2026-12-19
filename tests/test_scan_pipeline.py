import json
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

import main
from research_pipeline.llm.prompt_variants import apply_variants
from research_pipeline.llm.prompts import load_system_prompt
from research_pipeline.models import Finding
from research_pipeline.scan.pipeline import DEFAULT_VARIANTS, execute_scan, plan_scan

REPO = {
    "calc.py": "def ratio(a, b):\n    return a / b\n\n"
               "def first(xs):\n    return xs[0]\n\n"
               "def label(x):\n    return str(x)\n",
    "app.py": "from calc import ratio, first\n\n"
              "def mean(xs):\n    if not xs:\n        return 0\n    return ratio(sum(xs), len(xs))\n\n"
              "def head(xs):\n    return first(xs) + ratio(1, 2)\n",
}


@pytest.fixture(autouse=True)
def _no_focus_leaks():
    """--scan-focus sets a process-wide focus; no test may hand it to the next one."""
    from research_pipeline.llm.prompts import set_detection_focus
    yield
    set_detection_focus("")


def _repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    root.mkdir(exist_ok=True)
    for name, text in REPO.items():
        (root / name).write_text(text, encoding="utf-8")
    return root


def _finding(expression: str, verifiable: bool = True) -> Finding:
    return Finding(id="f", stage="llm_analysis", finding_type="suspected_bug", category="", title="",
                   explanation="may crash", evidence=[], verifiable=verifiable, confidence="high",
                   metadata={"expression": expression, "violated_property": "ZeroDivisionError"})


class _Analyzer:
    model = "fake-model"

    def __init__(self, fail_on: str = ""):
        self.units = []
        self.fail_on = fail_on
        self.telemetry_events = []

    def analyze(self, unit):
        self.units.append(unit)
        self.telemetry_events.append({"total_tokens": 10})
        if unit.qualname == self.fail_on:
            raise RuntimeError("usage limit")
        if unit.qualname == "ratio":
            return [_finding("a / b"), _finding("a / b"), _finding("b", verifiable=False)]
        return []


def _fake_verify(calls: list):
    def verify(hypotheses, *, llm, output_dir, completed, on_result, **kwargs):
        calls.append({"hypotheses": hypotheses, "llm": llm, "completed": completed, "kwargs": kwargs})
        results = []
        for index, h in enumerate(hypotheses):
            data = completed.get(index) or {
                "hypothesis": h.to_dict(), "verdict": "CONFIRMED", "reason": "", "attempts": [], "llm_calls": 1,
                "program_path": "p.py", "tokens": 5, "replay": {"exception_type": "ZeroDivisionError",
                                                                 "inputs": [1, 0]}}
            on_result(index, data)
            results.append(data)
        return results
    return verify


def test_malformed_chat_reply_persists_an_error_and_resume_retries(tmp_path):
    from research_pipeline.llm.backends.chat_completions import ChatCompletionsAnalyzer

    root = tmp_path / "single"
    root.mkdir()
    (root / "f.py").write_text("def f(x):\n    return 1 // x\n")
    plan = plan_scan(root, tmp_path / "out")
    analyzer = ChatCompletionsAnalyzer(v2_detection=True)
    replies = iter(["invalid JSON", '{"findings": []}'])
    analyzer._post_json = lambda payload: {"choices": [{"message": {"content": next(replies)}}]}
    first = execute_scan(plan, analyzer=analyzer, spec_llm=None)
    assert first["detection"]["failed"] == 1
    saved = json.loads((plan.output_dir / "scan_checkpoint.json").read_text())
    assert next(iter(saved["detection"].values()))["error"]
    second = execute_scan(plan, analyzer=analyzer, spec_llm=None, resume=True)
    assert second["detection"]["failed"] == 0


def test_plan_ranks_risky_and_called_functions_first_and_writes_the_selection(tmp_path: Path) -> None:
    out = tmp_path / "out"
    plan = plan_scan(_repo(tmp_path), out)
    assert [t.qualname for t in plan.targets] == ["ratio", "first", "mean", "head", "label"]
    assert plan.targets[0].callers == 2 and plan.targets[-1].risky_operations == 0
    selection = json.loads((out / "scan_selection.json").read_text(encoding="utf-8"))
    assert selection["selected"] == 5 and selection["estimated_detection_tokens"] == plan.estimated_tokens > 0
    assert json.loads((out / "scan_graph.json").read_text(encoding="utf-8"))["stats"]["resolved_calls"] == 3


def test_plan_limit_keeps_the_top_of_the_ranking_and_counts_the_rest(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out", limit=2)
    assert [t.qualname for t in plan.targets] == ["ratio", "first"] and plan.candidates_total == 5
    assert plan.estimated_tokens < plan_scan(_repo(tmp_path), tmp_path / "o2").estimated_tokens


def test_scan_prompt_is_a5_plus_the_caller_section() -> None:
    assert DEFAULT_VARIANTS == ("A1", "A2", "A12")
    prompt = load_system_prompt(include_smells=False, v2_detection=True, v2_variants=DEFAULT_VARIANTS)
    assert prompt == apply_variants(load_system_prompt(include_smells=False, v2_detection=True), DEFAULT_VARIANTS)
    assert "## CALLS IN THE REPOSITORY" in prompt and "## INPUT PARTITION" in prompt


def test_execute_sends_caller_context_and_only_verifiable_findings_to_verify(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    analyzer, calls = _Analyzer(), []
    report = execute_scan(plan, analyzer=analyzer, spec_llm="spec", verify=_fake_verify(calls), bound=7)
    ratio_unit = next(u for u in analyzer.units if u.qualname == "ratio")
    assert "if not xs:" in ratio_unit.caller_context
    assert "return target_function(sum(xs), len(xs))" in ratio_unit.caller_context
    [call] = calls
    assert [(h.function, h.suspect_expression) for h in call["hypotheses"]] == [("ratio", "a / b")]
    assert call["hypotheses"][0].file == str(plan.root / "calc.py")
    assert call["llm"] == "spec" and call["kwargs"] == {"bound": 7}
    assert report["detection"]["hypotheses"] == 1 and report["detection"]["held"] == 1
    assert report["detection"]["tokens"] == 50 and report["verification"]["by_verdict"]["CONFIRMED"] == 1
    summary = (tmp_path / "out" / "scan_summary.md").read_text(encoding="utf-8")
    assert "`calc.py` `ratio`: `a / b`; ZeroDivisionError; argumentos da função não registrados; escolhas nondet do replay: `[1, 0]`" in summary
    assert json.loads((tmp_path / "out" / "scan_report.json").read_text(encoding="utf-8"))["results"]


def test_resume_retries_only_failed_detections_and_keeps_verdicts(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    report = execute_scan(plan, analyzer=_Analyzer(fail_on="mean"), spec_llm=None, verify=_fake_verify([]))
    assert report["detection"]["failed"] == 1
    analyzer, calls = _Analyzer(), []
    report = execute_scan(plan, analyzer=analyzer, spec_llm=None, resume=True, verify=_fake_verify(calls))
    assert [u.qualname for u in analyzer.units] == ["mean"]
    assert report["detection"]["failed"] == 0 and 0 in calls[0]["completed"]


def test_resume_refuses_a_different_selection(tmp_path: Path) -> None:
    execute_scan(plan_scan(_repo(tmp_path), tmp_path / "out"), analyzer=_Analyzer(), spec_llm=None,
                 verify=_fake_verify([]))
    with pytest.raises(ValueError, match="cannot resume"):
        execute_scan(plan_scan(_repo(tmp_path), tmp_path / "out", limit=1), analyzer=_Analyzer(), spec_llm=None,
                     resume=True, verify=_fake_verify([]))


def _run_main(monkeypatch, argv: list[str]) -> int:
    monkeypatch.setattr(sys, "argv", ["main.py", *argv])
    return main.main()


def test_cli_without_yes_is_a_dry_run_that_builds_no_llm(tmp_path: Path, monkeypatch) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("an LLM was built during a dry run")
    monkeypatch.setattr(main, "build_analyzer", forbidden)
    monkeypatch.setattr(main, "LLMClient", forbidden)
    monkeypatch.setattr(main, "execute_scan", forbidden)
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir", str(out),
                                   "--backend", "openai", "--scan-limit", "2"]) == 0
    assert json.loads((out / "scan_selection.json").read_text(encoding="utf-8"))["selected"] == 2
    assert not (out / "scan_report.json").exists()


def test_cli_with_yes_runs_detection_and_verify(tmp_path: Path, monkeypatch) -> None:
    analyzer, built = _Analyzer(), {}

    def build(**kwargs):
        built["analyzer"] = kwargs
        return analyzer

    class Client:
        def __init__(self, **kwargs):
            built["spec"] = kwargs
            self.model = kwargs["model"]

    calls = []
    monkeypatch.setattr(main, "build_analyzer", build)
    monkeypatch.setattr(main, "LLMClient", Client)
    monkeypatch.setattr("research_pipeline.scan.pipeline.run_verify", _fake_verify(calls))
    out = tmp_path / "out"
    code = _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir", str(out),
                                   "--backend", "openai", "--model", "gpt-5.5", "--yes", "--bound", "9",
                                   "--esbmc-command", "esbmc"])
    assert code == 0
    assert built["analyzer"]["v2_variants"] == DEFAULT_VARIANTS and built["analyzer"]["v2_detection"]
    assert built["spec"]["backend"] == "openai" and built["spec"]["model"] == "gpt-5.5"
    assert calls[0]["kwargs"]["bound"] == 9 and calls[0]["kwargs"]["esbmc_command"] == ["esbmc"]
    assert calls[0]["kwargs"]["spec_context"] == "callers"
    assert "calc:ratio" in calls[0]["kwargs"]["graph"].functions
    assert (out / "scan_report.json").exists()


def test_cli_rejects_more_than_one_input(tmp_path: Path, monkeypatch) -> None:
    root = _repo(tmp_path)
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(root), str(root)]) == 1


def test_select_targets_by_pagerank_keeps_risky_first(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out", rank="pagerank")
    names = [t.qualname for t in plan.targets]
    assert names[-1] == "label" and set(names[:2]) == {"ratio", "first"}
    assert plan.targets[0].centrality >= plan.targets[1].centrality
    selection = json.loads((tmp_path / "out" / "scan_selection.json").read_text(encoding="utf-8"))
    assert selection["rank"] == "pagerank" and "centrality" in selection["targets"][0]


def test_default_rank_is_unchanged(tmp_path: Path) -> None:
    assert [t.qualname for t in plan_scan(_repo(tmp_path), tmp_path / "out").targets] == \
        ["ratio", "first", "mean", "head", "label"]


def test_cli_scan_rank_reaches_the_selection(tmp_path: Path, monkeypatch) -> None:
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir", str(out),
                                   "--backend", "openai", "--scan-rank", "pagerank"]) == 0
    assert json.loads((out / "scan_selection.json").read_text(encoding="utf-8"))["rank"] == "pagerank"


def test_scan_smells_sends_only_candidates_to_the_llm(tmp_path: Path) -> None:
    from types import SimpleNamespace

    from research_pipeline.scan.pipeline import judge_smells
    root = tmp_path / "repo"
    root.mkdir()
    (root / "loja.py").write_text("class Pedido:\n    def total(self, c):\n        return c.a + c.b\n\n"
                                  "    def ok(self):\n        return self.x\n", encoding="utf-8")
    plan = plan_scan(root, tmp_path / "out", smells=True)
    asked = []

    class LLM:
        def complete(self, system, user, *, json_mode=False):
            asked.append(user)
            return SimpleNamespace(raw_response='{"feature_envy": true, "move_to": "c", "reason": "uses c"}')

    report = judge_smells(plan, LLM())
    assert len(asked) == 1 and "total" in asked[0]
    saved = json.loads((tmp_path / "out" / "scan_smells.json").read_text(encoding="utf-8"))
    assert saved["exploratory"] is True and saved["feature_envy"][0]["llm"]["move_to"] == "c" == \
        report["feature_envy"][0]["llm"]["move_to"]


def test_cli_scan_smells_dry_run_writes_the_candidates_without_an_llm(tmp_path: Path, monkeypatch) -> None:
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir", str(out),
                                   "--backend", "openai", "--scan-smells"]) == 0
    saved = json.loads((out / "scan_smells.json").read_text(encoding="utf-8"))
    assert saved["exploratory"] is True and saved["architecture"] == [] and saved["feature_envy"] == []


def test_judge_smells_saves_each_answer_and_resumes_without_asking_again(tmp_path: Path) -> None:
    from types import SimpleNamespace

    from research_pipeline.scan.pipeline import judge_smells
    root = tmp_path / "repo"
    root.mkdir()
    (root / "loja.py").write_text("class P:\n    def a(self, c):\n        return c.x + c.y\n\n"
                                  "    def b(self, d):\n        return d.x + d.y\n", encoding="utf-8")
    plan = plan_scan(root, tmp_path / "out", smells=True)
    asked = []

    class Flaky:
        def complete(self, system, user, *, json_mode=False):
            asked.append(user)
            if len(asked) == 2:
                raise KeyError("backend broke")
            return SimpleNamespace(raw_response='{"feature_envy": true, "move_to": "c", "reason": "r"}')

    report = judge_smells(plan, Flaky())
    assert "error" in report["feature_envy"][1]["llm"]
    asked.clear()
    judge_smells(plan, Flaky())
    assert len(asked) == 1  # only the entry that failed is asked again


def test_default_selection_does_not_report_a_centrality_it_never_measured(tmp_path: Path) -> None:
    plan_scan(_repo(tmp_path), tmp_path / "out")
    selection = json.loads((tmp_path / "out" / "scan_selection.json").read_text(encoding="utf-8"))
    assert selection["targets"][0]["centrality"] is None


def _fake_esbmc(tmp_path: Path) -> str:
    binary = tmp_path / "bin" / "esbmc"
    binary.parent.mkdir(exist_ok=True)
    binary.write_text("#!/bin/sh\n", encoding="utf-8")
    binary.chmod(0o755)
    return str(binary)


def test_cli_scan_verify_agent_uses_the_agent_verifier(tmp_path: Path, monkeypatch) -> None:
    seen = {}

    class Client:
        def __init__(self, **kwargs):
            self.model = kwargs["model"]

    monkeypatch.setattr(main, "build_analyzer", lambda **kw: _Analyzer())
    monkeypatch.setattr(main, "LLMClient", Client)
    monkeypatch.setattr(main, "make_agent", lambda backend, **kw: seen.setdefault("agent", (backend, kw)) and
                        ((lambda *a: "DONE"), True))
    monkeypatch.setattr(main, "execute_scan", lambda plan, **kw: seen.setdefault("scan", kw) and
                        {"detection": {"failed": 0}})
    monkeypatch.setattr(main, "agent_verifier", lambda agent, **kw: seen.setdefault("verifier", kw) and (lambda: 0))
    esbmc = _fake_esbmc(tmp_path)
    code = _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir",
                                   str(tmp_path / "out"), "--backend", "openai", "--model", "gpt-5.5", "--yes",
                                   "--esbmc-command", f"{esbmc} --python python3", "--scan-verify", "agent"])
    assert code == 0
    assert seen["agent"][0] == "claude" and seen["agent"][1]["graph_tool"] is True
    assert seen["agent"][1]["esbmc"] == esbmc
    assert seen["verifier"]["esbmc_command"] == [esbmc, "--python", "python3"]
    assert callable(seen["scan"]["verify"]) and "rules" not in seen["scan"]


def test_cli_scan_verify_agent_respects_codex_backend(tmp_path: Path, monkeypatch) -> None:
    seen = {}
    monkeypatch.setattr(main, "build_analyzer", lambda **kw: _Analyzer())
    monkeypatch.setattr(main, "LLMClient", lambda **kw: type("Client", (), {"model": kw["model"]})())
    monkeypatch.setattr(main, "make_agent", lambda backend, **kw: seen.setdefault("agent", (backend, kw)) and
                        ((lambda *a: "DONE"), False))
    monkeypatch.setattr(main, "agent_verifier", lambda agent, **kw: seen.setdefault("verifier", kw) and (lambda: 0))
    monkeypatch.setattr(main, "execute_scan", lambda plan, **kw: {"detection": {"failed": 0}})
    esbmc = _fake_esbmc(tmp_path)
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir",
                     str(tmp_path / "out"), "--backend", "codex", "--agent-backend", "codex", "--yes",
                     "--esbmc-command", esbmc, "--scan-verify", "agent"]) == 0
    assert seen["agent"][0] == "codex" and seen["agent"][1]["graph_tool"] is True
    assert seen["verifier"]["project_skills"] is True
    assert seen["verifier"]["skill"] is False


def test_cli_scan_verify_agent_fails_clearly_without_the_esbmc_binary(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(main, "build_analyzer", lambda **kw: _Analyzer())
    monkeypatch.setattr(main, "LLMClient", lambda **kw: type("C", (), {"model": kw["model"]})())
    monkeypatch.setattr(main, "make_agent", lambda *a, **kw: pytest.fail("agent built without an ESBMC"))
    missing = str(tmp_path / "no" / "esbmc")
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir",
                                   str(tmp_path / "out"), "--backend", "openai", "--model", "gpt-5.5", "--yes",
                                   "--esbmc-command", missing, "--scan-verify", "agent"]) == 1
    assert missing in capsys.readouterr().err


def test_cli_scan_engine_uses_the_capability_probes_like_hybrid(tmp_path: Path, monkeypatch) -> None:
    from research_pipeline.verify.rules import ALL_RULES
    probed = {"reason": "sondas", "key": "k", "identity": {}, "active_rules": [],
              "disabled_rules": ["compat_percent_format"], "results": {}}
    seen, calls = {}, []

    class Client:
        def __init__(self, **kwargs):
            self.model = kwargs["model"]

    monkeypatch.setattr(main, "build_analyzer", lambda **kw: _Analyzer())
    monkeypatch.setattr(main, "LLMClient", Client)
    monkeypatch.setattr(main, "resolve_rules", lambda command, **kw: seen.setdefault("probe", (command, kw)) and probed)
    monkeypatch.setattr("research_pipeline.scan.pipeline.run_verify", _fake_verify(calls))
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir", str(out),
                                   "--backend", "openai", "--model", "gpt-5.5", "--yes", "--bound", "4",
                                   "--esbmc-command", "esbmc", "--no-capability-probes"]) == 0
    command, kwargs = seen["probe"]
    assert command == ["esbmc"] and kwargs["enabled"] is False and kwargs["bound"] == 4
    assert calls[0]["kwargs"]["rules"] == ALL_RULES - {"compat_percent_format"}
    assert json.loads((out / "scan_report.json").read_text(encoding="utf-8"))["config"]["capabilities"] == probed


def test_focus_changes_the_scan_fingerprint(tmp_path: Path) -> None:
    from research_pipeline.scan.pipeline import _detection_fingerprint
    a = plan_scan(_repo(tmp_path), tmp_path / "a", focus="parsing")
    b = plan_scan(_repo(tmp_path), tmp_path / "b", focus="math")
    assert _detection_fingerprint(a, "m") != _detection_fingerprint(b, "m")


def test_cli_scan_focus_reaches_the_selection(tmp_path: Path, monkeypatch) -> None:
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir", str(out),
                                   "--backend", "openai", "--scan-focus", "only parsing"]) == 0
    assert json.loads((out / "scan_selection.json").read_text(encoding="utf-8"))["focus"] == "only parsing"


def test_execute_scan_writes_relatorio_md(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    execute_scan(plan, analyzer=_Analyzer(), spec_llm=None, verify=_fake_verify([]))
    text = (tmp_path / "out" / "relatorio_detalhado.md").read_text(encoding="utf-8")
    assert "## Confirmados isolados (1)" in text and "## Suspeitas do LLM que o ESBMC não verifica (1)" in text
    page = (tmp_path / "out" / "relatorio.html").read_text(encoding="utf-8")
    assert "Bugs confirmados pelo ESBMC (1)" in page and "Suspeitas que o ESBMC não verifica (1)" in page


def test_agent_results_without_tokens_report_cost_as_unmeasured(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")

    def verify(hypotheses, *, llm, output_dir, completed, on_result, **kw):
        return [{"hypothesis": h.to_dict(), "verdict": "AGENT_FAILED", "reason": "x"} for h in hypotheses]

    report = execute_scan(plan, analyzer=_Analyzer(), spec_llm=None, verify=verify)
    assert report["verification_tokens"] is None
    assert "AGENT_FAILED" in (tmp_path / "out" / "scan_summary.md").read_text(encoding="utf-8")


def test_a_different_verifier_keeps_the_detection_and_reruns_verify_from_scratch(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    execute_scan(plan, analyzer=_Analyzer(), spec_llm=None, verify=_fake_verify([]))
    calls, analyzer = [], _Analyzer()

    def agent(hypotheses, **kw):
        calls.append(kw["completed"])
        return _fake_verify([])(hypotheses, **kw)
    agent.label = "agent:x"
    execute_scan(plan, analyzer=analyzer, spec_llm=None, resume=True, verify=agent)
    assert analyzer.units == [] and calls == [{}]
    [moved] = (tmp_path / "out").glob("scan_verify_discarded_*.json")
    assert json.loads(moved.read_text(encoding="utf-8"))["verify_results"]


def test_failed_detection_is_reported_not_read_as_a_clean_repo(tmp_path: Path) -> None:
    class Broken(_Analyzer):
        def analyze(self, unit):
            raise RuntimeError("usage limit")

    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    execute_scan(plan, analyzer=Broken(), spec_llm=None, verify=_fake_verify([]))
    text = (tmp_path / "out" / "relatorio_detalhado.md").read_text(encoding="utf-8")
    assert text.index("## A detecção falhou em 5 de 5 funções") < text.index("## Confirmados")
    assert "usage limit" in text


class _FirstToo(_Analyzer):
    def analyze(self, unit):
        found = super().analyze(unit)
        return [_finding("xs[0]")] if unit.qualname == "first" else found


def test_resume_keeps_each_verdict_with_its_hypothesis_when_a_new_one_appears(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    execute_scan(plan, analyzer=_FirstToo(fail_on="ratio"), spec_llm=None, verify=_fake_verify([]))
    calls = []
    execute_scan(plan, analyzer=_FirstToo(), spec_llm=None, resume=True, verify=_fake_verify(calls))
    [call] = calls
    assert [h.function for h in call["hypotheses"]] == ["ratio", "first"]
    assert list(call["completed"]) == [1]
    assert call["completed"][1]["hypothesis"]["function"] == "first"


def test_resume_refuses_a_checkpoint_saved_by_position(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    (tmp_path / "out" / "scan_checkpoint.json").write_text(json.dumps(
        {"fingerprint": "old", "detection": {}, "verify_results": {"0": {"verdict": "CONFIRMED"}}}), encoding="utf-8")
    with pytest.raises(ValueError, match="cannot resume"):
        execute_scan(plan, analyzer=_Analyzer(), spec_llm=None, resume=True, verify=_fake_verify([]))


def test_prompt_change_changes_the_scan_fingerprint(tmp_path: Path, monkeypatch) -> None:
    from research_pipeline.scan import pipeline
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    before = pipeline._detection_fingerprint(plan, "m")
    monkeypatch.setattr(pipeline, "load_system_prompt", lambda **kw: "another prompt")
    assert pipeline._detection_fingerprint(plan, "m") != before


def test_verify_config_change_reruns_verify_but_never_mixes_verdicts(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    execute_scan(plan, analyzer=_Analyzer(), spec_llm=None, verify=_fake_verify([]), bound=5)
    calls, analyzer = [], _Analyzer()
    execute_scan(plan, analyzer=analyzer, spec_llm=None, resume=True, verify=_fake_verify(calls), bound=9)
    assert analyzer.units == [] and calls[0]["completed"] == {}
    calls.clear()
    execute_scan(plan, analyzer=analyzer, spec_llm=None, resume=True, verify=_fake_verify(calls), bound=9)
    assert list(calls[0]["completed"]) == [0]


def test_spec_model_and_probe_rules_enter_the_verify_fingerprint() -> None:
    from research_pipeline.scan.pipeline import _verify_fingerprint
    assert _verify_fingerprint(spec_model="openai:a") != _verify_fingerprint(spec_model="openai:b")
    assert (_verify_fingerprint(verify_config={"rules": frozenset({"x", "y"})})
            != _verify_fingerprint(verify_config={"rules": frozenset({"x"})}))


def test_a_detection_change_still_refuses_the_resume(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    execute_scan(plan, analyzer=_Analyzer(), spec_llm=None, verify=_fake_verify([]))

    class Other(_Analyzer):
        model = "another-model"
    with pytest.raises(ValueError, match="cannot resume"):
        execute_scan(plan, analyzer=Other(), spec_llm=None, resume=True, verify=_fake_verify([]))


def test_verify_objects_do_not_break_a_resume(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    execute_scan(plan, analyzer=_Analyzer(), spec_llm=None, verify=_fake_verify([]), graph=object(), healer=object())
    execute_scan(plan, analyzer=_Analyzer(), spec_llm=None, resume=True, verify=_fake_verify([]),
                 graph=object(), healer=object())


def _product_and_examples(tmp_path: Path) -> Path:
    root = _repo(tmp_path)
    for folder in ("examples", "docs"):
        (root / folder).mkdir()
        (root / folder / "demo.py").write_text("from calc import ratio\n\ndef demo(n):\n    return ratio(1, n)\n",
                                               encoding="utf-8")
    (root / "setup.py").write_text("def version(parts):\n    return parts[0]\n", encoding="utf-8")
    (root / "aio.py").write_text("async def fetch(xs):\n    return xs[0]\n"
                                 "class Client:\n    async def get(self, xs):\n        return xs[0]\n", encoding="utf-8")
    return root


def test_selection_skips_examples_docs_setup_and_async_but_keeps_them_as_callers(tmp_path: Path) -> None:
    plan = plan_scan(_product_and_examples(tmp_path), tmp_path / "out")
    assert sorted(t.qualname for t in plan.targets) == ["fetch", "first", "head", "label", "mean", "ratio"]
    assert plan.to_dict()["excluded"] == {"examples": 2, "setup": 1, "async_esbmc": 1, "async_harness": 0}
    ratio = next(t for t in plan.targets if t.qualname == "ratio")
    assert ratio.callers == 4


def test_selection_with_only_examples_is_empty_and_says_how_to_include(tmp_path: Path, capsys) -> None:
    root = tmp_path / "samples"
    (root / "examples").mkdir(parents=True)
    (root / "examples" / "s3.py").write_text("def size(xs):\n    return xs[0]\n", encoding="utf-8")
    plan = plan_scan(root, tmp_path / "out")
    assert plan.targets == [] and "--scan-include-examples" in capsys.readouterr().out
    assert [t.qualname for t in plan_scan(root, tmp_path / "o2", include_examples=True).targets] == ["size"]


def test_cli_scan_include_examples_reaches_the_selection(tmp_path: Path, monkeypatch) -> None:
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_product_and_examples(tmp_path)), "--output-dir",
                                   str(out), "--backend", "openai", "--scan-include-examples"]) == 0
    assert json.loads((out / "scan_selection.json").read_text(encoding="utf-8"))["excluded"]["examples"] == 0


def test_scan_report_has_levels_for_the_engine_and_for_the_agent(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    report = execute_scan(plan, analyzer=_Analyzer(), spec_llm=None, verify=_fake_verify([]))
    assert report["levels"]["summary"]["by_level"] == {"esbmc_engine": 1}

    def agent(hypotheses, *, completed, on_result, **kw):
        return [{"hypothesis": h.to_dict(), "verdict": "CONFIRMED", "reason": "", "target_preserved": True}
                for h in hypotheses]
    agent.label = "agent:x"
    report = execute_scan(plan_scan(_repo(tmp_path), tmp_path / "o2"), analyzer=_Analyzer(), spec_llm=None,
                          verify=agent)
    assert report["levels"]["summary"]["by_level"] == {"esbmc_agent": 1}
    assert "- Nível que decidiu: ESBMC pelo agente: 1." in (tmp_path / "o2" / "scan_summary.md").read_text(
        encoding="utf-8")


def test_heal_mode_and_paths_change_the_scan_fingerprint(tmp_path: Path) -> None:
    from research_pipeline.scan.pipeline import _verify_fingerprint
    from research_pipeline.verify.healing import build_healer
    error = build_healer("error", llm=None, esbmc_command=None)
    kb = build_healer("error+kb", llm=None, esbmc_command=None, cache_dir=tmp_path / "kb")
    assert _verify_fingerprint(verify_config={"healer": error}) != _verify_fingerprint(verify_config={"healer": kb})
    assert (_verify_fingerprint(verify_config={"p": tmp_path / "a"})
            != _verify_fingerprint(verify_config={"p": tmp_path / "b"}))


def test_example_folders_are_excluded_whatever_their_case_and_samples_too(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    for folder in ("Examples", "samples", "Sample", "pkg/Docs"):
        (root / folder).mkdir(parents=True)
        (root / folder / "demo.py").write_text("def demo(xs):\n    return xs[0]\n", encoding="utf-8")
    plan = plan_scan(root, tmp_path / "out")
    assert "demo" not in {t.qualname for t in plan.targets} and plan.excluded["examples"] == 4


def test_caller_depth_reaches_the_prompt_context_and_the_selection(tmp_path: Path, monkeypatch) -> None:
    root = _repo(tmp_path)
    (root / "top.py").write_text("from app import mean\n\ndef report(xs):\n    return mean(xs)\n", encoding="utf-8")
    shallow = next(t for t in plan_scan(root, tmp_path / "a").targets if t.qualname == "ratio")
    deep_plan = plan_scan(root, tmp_path / "b", caller_depth=2)
    deep = next(t for t in deep_plan.targets if t.qualname == "ratio")
    assert "# call in report" not in shallow.unit.caller_context
    assert "# call in report, top.py, line 4 (to mean" in deep.unit.caller_context
    assert deep_plan.to_dict()["caller_depth"] == 2
    out = tmp_path / "cli"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(root), "--output-dir", str(out),
                                   "--backend", "openai", "--scan-caller-depth", "2"]) == 0
    assert json.loads((out / "scan_selection.json").read_text(encoding="utf-8"))["caller_depth"] == 2


def test_setup_py_is_left_out_only_at_the_root(tmp_path: Path) -> None:
    root = _repo(tmp_path)
    (root / "pkg").mkdir()
    (root / "pkg" / "setup.py").write_text("def configure(xs):\n    return xs[0]\n", encoding="utf-8")
    (root / "setup.py").write_text("def version(parts):\n    return parts[0]\n", encoding="utf-8")
    names = [t.qualname for t in plan_scan(root, tmp_path / "out").targets]
    assert "configure" in names and "version" not in names


def test_summary_lists_cpython_only_reproductions_apart_from_esbmc_confirmations() -> None:
    from research_pipeline.scan.pipeline import summary_markdown

    def result(verdict, function):
        return {"verdict": verdict, "reason": "", "replay": {"exception_type": "IndexError", "inputs": [0]},
                "hypothesis": {"file": "/r/a.py", "function": function, "suspect_expression": "x[0]"}}
    report = {"config": {"root": "/r"},
              "graph": {"functions": 1, "modules": 1, "resolved_calls": 0, "call_sites": 0},
              "detection": {"functions": 1, "failed": 0, "hypotheses": 2, "held": 0},
              "verification": {"by_verdict": {"CONFIRMED": 1, "REPRODUCED_CPYTHON": 1}},
              "levels": {"summary": {"by_level": {}}},
              "results": [result("CONFIRMED", "f"), result("REPRODUCED_CPYTHON", "g")]}
    text = summary_markdown(report)
    esbmc, cpython = text.split("## Reproduzidos só no CPython")
    assert "`f`" in esbmc and "`g`" not in esbmc and "`g`: `x[0]`; IndexError" in cpython


def test_summary_lists_held_hypotheses_that_name_a_concrete_valid_input() -> None:
    from research_pipeline.scan.pipeline import summary_markdown

    def held(expression, **review):
        return {"expression": expression, "explanation": "x", "review": review}
    rows = [{"file": "a.py", "function": "f", "held": [
        held("keep()", concrete=True, valid_for_contract=True, input="value='{a=b, c}'", reason="drops c"),
        held("skip_invalid()", concrete=True, valid_for_contract=False, input="None", reason="bad type"),
        held("skip_vague()", concrete=False, valid_for_contract=True, input="", reason="depends on caller"),
        {"expression": "skip_unreviewed()", "explanation": "x"}]}]
    report = {"config": {"root": "/r"},
              "graph": {"functions": 1, "modules": 1, "resolved_calls": 0, "call_sites": 0},
              "detection": {"functions": 1, "failed": 0, "hypotheses": 0, "held": 4, "functions_detail": rows},
              "verification": {"by_verdict": {}}, "levels": {"summary": {"by_level": {}}}, "results": []}
    text = summary_markdown(report)
    section = text.split("## Retidas pela LLM com entrada concreta")[1].split("## Confirmados")[0]
    assert "`a.py::f` `keep()`: entrada `value='{a=b, c}'`; drops c" in section
    assert "skip_" not in section


def test_summary_identifies_harness_state_and_unknown_for_old_results() -> None:
    from research_pipeline.scan.pipeline import summary_markdown

    hypothesis = {"file": "/r/a.py", "function": "f", "suspect_expression": "self.options['control']"}
    report = {"config": {"root": "/r"},
              "graph": {"functions": 1, "modules": 1, "resolved_calls": 0, "call_sites": 0},
              "detection": {"functions": 1, "failed": 0, "hypotheses": 2, "held": 0},
              "verification": {"by_verdict": {"CONFIRMED": 2}},
              "levels": {"summary": {"by_level": {}}},
              "results": [{"verdict": "CONFIRMED", "reason": "", "hypothesis": hypothesis,
                           "harness_state": {"generated_attributes": {"options": "dict[str, int]"},
                                             "dict_assignments": [{"attribute": "options", "method": "open",
                                                                   "line": 3, "keys": ["control"]}]}},
                          {"verdict": "CONFIRMED", "reason": "", "hypothesis": hypothesis}]}
    text = summary_markdown(report)
    assert "estado alcançável" in text
    assert "options" in text and "dict[str, int]" in text
    assert "open" in text and "control" in text and "linha 3" in text
    assert "não comprovam" in text
    assert "estado do harness não registrado" in text


def test_scan_only_keeps_the_named_functions_with_their_rank_in_the_full_selection(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out", only=("head", "mean"))
    assert [(t.qualname, t.position) for t in plan.targets] == [("mean", 3), ("head", 4)]
    assert plan.candidates_total == 5
    selection = json.loads((tmp_path / "out" / "scan_selection.json").read_text(encoding="utf-8"))
    assert selection["only"] == ["head", "mean"] and selection["targets"][0]["position"] == 3


def test_scan_only_refuses_a_name_that_is_not_selectable(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="missing"):
        plan_scan(_repo(tmp_path), tmp_path / "out", only=("missing",))


def test_cli_scan_only_reaches_the_selection(tmp_path: Path, monkeypatch) -> None:
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir", str(out),
                                   "--backend", "openai", "--scan-only", "head", "--scan-only", "ratio"]) == 0
    selection = json.loads((out / "scan_selection.json").read_text(encoding="utf-8"))
    assert [t["function"] for t in selection["targets"]] == ["ratio", "head"]


def test_cli_scan_only_with_an_unknown_name_fails_with_a_message(tmp_path: Path, monkeypatch, capsys) -> None:
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir",
                                   str(tmp_path / "out"), "--backend", "openai", "--scan-only", "nope"]) == 1
    assert "nope" in capsys.readouterr().err


def test_scan_smells_send_ruff_candidates_through_the_llm_filter(tmp_path: Path) -> None:
    from types import SimpleNamespace

    from research_pipeline.scan.pipeline import judge_smells, smells_section

    root = tmp_path / "repo"
    root.mkdir()
    (root / "m.py").write_text("def f(a, b, c, d, e, g, h):\n    return a\n", encoding="utf-8")
    plan = plan_scan(root, tmp_path / "out", smells=True)
    [entry] = json.loads((tmp_path / "out" / "scan_smells.json").read_text(encoding="utf-8"))["tool_candidates"]
    assert entry["smell"] == "LongParameterList" and entry["rule"] == "PLR0913"

    class LLM:
        def complete(self, system, user, *, json_mode=False):
            return SimpleNamespace(raw_response=json.dumps(
                {"verdicts": [{"id": entry["id"], "smell": True, "reason": "seven parameters"}]}))

    judge_smells(plan, LLM())
    saved = json.loads((tmp_path / "out" / "scan_smells.json").read_text(encoding="utf-8"))
    assert saved["tool_candidates"][0]["llm"] == {"smell": True, "reason": "seven parameters"}
    section = smells_section(tmp_path / "out")
    assert "exploratório" in section and "LongParameterList" in section and "seven parameters" in section


def test_scan_smells_judge_the_code_seen_at_plan_time_and_count_what_was_not_kept(tmp_path: Path) -> None:
    from types import SimpleNamespace

    from research_pipeline.scan.pipeline import judge_smells, smells_section

    root = tmp_path / "repo"
    root.mkdir()
    (root / "m.py").write_text("def f(a, b, c, d, e, g, h):\n    return a\n", encoding="utf-8")
    plan = plan_scan(root, tmp_path / "out", smells=True)
    (root / "m.py").write_text("import os\n" + (root / "m.py").read_text(encoding="utf-8"), encoding="utf-8")

    class LLM:
        def complete(self, system, user, *, json_mode=False):
            assert "def f(a, b" in user
            return SimpleNamespace(raw_response="not json")

    judge_smells(plan, LLM())
    [entry] = json.loads((tmp_path / "out" / "scan_smells.json").read_text(encoding="utf-8"))["tool_candidates"]
    assert "error" in entry["llm"]
    section = smells_section(tmp_path / "out")
    assert "1 mantidos" in section and "1 sem resposta da LLM" in section


def test_scan_report_adds_up_the_cost_of_the_priced_calls(tmp_path: Path) -> None:
    from types import SimpleNamespace
    spec_llm = SimpleNamespace(telemetry_events=[{"cost_usd": 0.5}, {"cost_usd": None}, {"cost_usd": 0.25}])
    report = execute_scan(plan_scan(_repo(tmp_path), tmp_path / "out"), analyzer=_Analyzer(), spec_llm=spec_llm,
                          verify=_fake_verify([]))
    assert report["cost_usd"] == {"detection": None, "spec": 0.75}


from research_pipeline.scan import pipeline


class _ReviewingAnalyzer:
    def __init__(self, verdicts):
        self.verdicts = verdicts
        self.calls = []

    def review_held(self, unit, expression, explanation):
        self.calls.append(expression)
        verdict = self.verdicts[expression]
        if isinstance(verdict, Exception):
            raise verdict
        return verdict


def _held_target():
    return SimpleNamespace(unit=SimpleNamespace(source="def f(x): return 1 / x"))


def test_held_without_concrete_input_is_dropped_by_review():
    analyzer = _ReviewingAnalyzer({"1 / x": {"concrete": False, "input": "", "reason": "guarded"}})
    held = pipeline._review_held(analyzer, _held_target(), [{"expression": "1 / x", "explanation": "e"}])
    assert held[0]["reason"] == "revisão: sem entrada concreta válida pelo contrato"
    assert held[0]["review"]["concrete"] is False


def test_held_with_concrete_input_is_kept_without_reason():
    analyzer = _ReviewingAnalyzer({"1 / x": {"concrete": True, "valid_for_contract": True, "input": "x=0", "reason": "zero"}})
    held = pipeline._review_held(analyzer, _held_target(), [{"expression": "1 / x", "explanation": "e"}])
    assert "reason" not in held[0]
    assert held[0]["review"]["input"] == "x=0"


def test_prefiltered_entries_are_not_reviewed_again():
    analyzer = _ReviewingAnalyzer({})
    held = pipeline._review_held(analyzer, _held_target(), [{"expression": "a", "explanation": "e", "reason": "r"}])
    assert analyzer.calls == []
    assert held[0]["reason"] == "r"


def test_concrete_but_invalid_for_contract_is_dropped():
    analyzer = _ReviewingAnalyzer({"1 / x": {"concrete": True, "valid_for_contract": False, "input": "x=-1", "reason": "neg"}})
    held = pipeline._review_held(analyzer, _held_target(), [{"expression": "1 / x", "explanation": "e"}])
    assert held[0]["reason"] == "revisão: sem entrada concreta válida pelo contrato"


def test_failed_review_keeps_entry_and_records_error():
    analyzer = _ReviewingAnalyzer({"1 / x": RuntimeError("cli down")})
    held = pipeline._review_held(analyzer, _held_target(), [{"expression": "1 / x", "explanation": "e"}])
    assert "reason" not in held[0]
    assert "cli down" in held[0]["review"]["error"]


def test_analyzer_without_review_leaves_held_unchanged():
    entry = {"expression": "1 / x", "explanation": "e"}
    assert pipeline._review_held(object(), _held_target(), [dict(entry)]) == [entry]


def test_scan_report_records_the_commit_of_the_scanned_repository(tmp_path: Path, monkeypatch) -> None:
    repo = _repo(tmp_path)
    git = ["git", "-C", str(repo), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "x"], check=True)
    head = subprocess.run([*git, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
    monkeypatch.setattr(main, "build_analyzer", lambda **kw: _Analyzer())
    monkeypatch.setattr(main, "LLMClient", lambda **kw: type("C", (), {"model": kw["model"]})())
    monkeypatch.setattr("research_pipeline.scan.pipeline.run_verify", _fake_verify([]))
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(repo), "--output-dir", str(out),
                                   "--backend", "openai", "--model", "gpt-5.5", "--yes",
                                   "--esbmc-command", "esbmc", "--no-capability-probes"]) == 0
    config = json.loads((out / "scan_report.json").read_text(encoding="utf-8"))["config"]
    assert config["repository"] == {"commit": head, "dirty": False}
    assert config["pipeline"] == {} or len(config["pipeline"]["commit"]) == 40


class _ConfirmedReviewer(_Analyzer):
    def __init__(self, answer):
        super().__init__()
        self.answer, self.asked = answer, []

    def review_confirmed(self, unit, expression, exception, message, arguments, draws):
        self.asked.append((unit.qualname, expression, exception))
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer


def _scan_with(tmp_path: Path, monkeypatch, analyzer) -> dict:
    monkeypatch.setattr(main, "build_analyzer", lambda **kw: analyzer)
    monkeypatch.setattr(main, "LLMClient", lambda **kw: type("C", (), {"model": kw["model"]})())
    monkeypatch.setattr("research_pipeline.scan.pipeline.run_verify", _fake_verify([]))
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir", str(out),
                                   "--backend", "openai", "--model", "gpt-5.5", "--yes",
                                   "--esbmc-command", "esbmc", "--no-capability-probes"]) == 0
    return json.loads((out / "scan_report.json").read_text(encoding="utf-8")), (out / "scan_summary.md").read_text(encoding="utf-8")


def test_confirmed_results_get_a_contract_review_that_the_summary_shows(tmp_path: Path, monkeypatch) -> None:
    analyzer = _ConfirmedReviewer({"plausible": False, "cause": "library_contract", "reason": "the service always sets it"})
    report, summary = _scan_with(tmp_path, monkeypatch, analyzer)
    confirmed = [r for r in report["results"] if r["verdict"] == "CONFIRMED"]
    assert confirmed and all(r["contract_review"]["cause"] == "library_contract" for r in confirmed)
    assert analyzer.asked and all(asked[2] == "ZeroDivisionError" for asked in analyzer.asked)
    assert "provável falso positivo (library_contract: the service always sets it)" in summary
    assert all(r["verdict"] == "CONFIRMED" for r in confirmed)


def test_a_failed_contract_review_is_recorded_and_the_scan_goes_on(tmp_path: Path, monkeypatch) -> None:
    report, summary = _scan_with(tmp_path, monkeypatch, _ConfirmedReviewer(RuntimeError("boom")))
    confirmed = [r for r in report["results"] if r["verdict"] == "CONFIRMED"]
    assert confirmed and all("RuntimeError: boom" in r["contract_review"]["error"] for r in confirmed)
    assert "provável falso positivo" not in summary and "plausível" not in summary


def test_summary_lists_plausible_confirmations_before_probable_false_positives() -> None:
    from research_pipeline.scan.pipeline import summary_markdown

    def result(function, review):
        return {"verdict": "CONFIRMED", "reason": "", "contract_review": review,
                "replay": {"exception_type": "KeyError"},
                "hypothesis": {"file": "/r/a.py", "function": function, "suspect_expression": "d[k]"}}
    report = {"config": {"root": "/r"},
              "graph": {"functions": 1, "modules": 1, "resolved_calls": 0, "call_sites": 0},
              "detection": {"functions": 1, "failed": 0, "hypotheses": 3, "held": 0},
              "verification": {"by_verdict": {"CONFIRMED": 3}}, "levels": {"summary": {"by_level": {}}},
              "results": [result("bad", {"plausible": False, "cause": "invalid_input", "reason": "None"}),
                          result("unreviewed", None),
                          result("good", {"plausible": True, "cause": "reachable", "reason": "x"})]}
    text = summary_markdown(report)
    assert text.index("`good`") < text.index("`bad`") and "**plausível** `a.py`" in text
    assert "**provável falso positivo (invalid_input: None)** `a.py` `bad`" in text


class _FullReviewer(_ConfirmedReviewer):
    def review_held(self, unit, expression, explanation):
        return {"concrete": True, "valid_for_contract": True, "input": "b=0", "reason": "zero"}


def _scan_with_duplicates(tmp_path: Path, monkeypatch, analyzer):
    looked_up: list[str] = []

    def lookup(repository: str, function: str) -> dict:
        looked_up.append(function)
        return {"checked": True, "items": [{"kind": "pr", "number": 9, "state": "open", "title": "same", "url": "u"}]}
    monkeypatch.setattr(main, "github_repository", lambda root: "o/r")
    monkeypatch.setattr(main, "find_remote_duplicates", lookup)
    monkeypatch.setattr(main, "build_analyzer", lambda **kw: analyzer)
    monkeypatch.setattr(main, "LLMClient", lambda **kw: type("C", (), {"model": kw["model"]})())
    monkeypatch.setattr("research_pipeline.scan.pipeline.run_verify", _fake_verify([]))
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir", str(out),
                                   "--backend", "openai", "--model", "gpt-5.5", "--yes", "--esbmc-command", "esbmc",
                                   "--no-capability-probes", "--scan-duplicates"]) == 0
    return json.loads((out / "scan_report.json").read_text(encoding="utf-8")), \
        (out / "scan_summary.md").read_text(encoding="utf-8"), looked_up


def test_scan_duplicates_flag_searches_plausible_confirmations_and_concrete_held_findings(tmp_path: Path, monkeypatch) -> None:
    analyzer = _FullReviewer({"plausible": True, "cause": "reachable", "reason": "ok"})
    report, summary, looked_up = _scan_with_duplicates(tmp_path, monkeypatch, analyzer)
    assert looked_up == ["ratio"]
    confirmed = [r for r in report["results"] if r["verdict"] == "CONFIRMED"]
    assert confirmed and all(r["remote_duplicates"]["items"][0]["number"] == 9 for r in confirmed)
    assert summary.count("possível duplicata: pr #9 (open) same") >= 2


def test_scan_duplicates_flag_skips_confirmations_the_review_rejected(tmp_path: Path, monkeypatch) -> None:
    class _Rejecting(_FullReviewer):
        def review_held(self, unit, expression, explanation):
            return {"concrete": False, "valid_for_contract": False, "input": "", "reason": "x"}
    analyzer = _Rejecting({"plausible": False, "cause": "invalid_input", "reason": "x"})
    report, _, looked_up = _scan_with_duplicates(tmp_path, monkeypatch, analyzer)
    assert looked_up == [] and all("remote_duplicates" not in r for r in report["results"])


def test_scan_annotates_presented_findings_with_the_tests_that_name_the_function(tmp_path: Path, monkeypatch) -> None:
    repo = _repo(tmp_path)
    (repo / "tests").mkdir(exist_ok=True)
    (repo / "tests" / "test_ratio.py").write_text("def test_ratio():\n    assert ratio(4, 2) == 2\n", encoding="utf-8")
    analyzer = _FullReviewer({"plausible": True, "cause": "reachable", "reason": "ok"})
    monkeypatch.setattr(main, "build_analyzer", lambda **kw: analyzer)
    monkeypatch.setattr(main, "LLMClient", lambda **kw: type("C", (), {"model": kw["model"]})())
    monkeypatch.setattr("research_pipeline.scan.pipeline.run_verify", _fake_verify([]))
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(repo), "--output-dir", str(out), "--backend", "openai",
                                   "--model", "gpt-5.5", "--yes", "--esbmc-command", "esbmc", "--no-capability-probes",
                                   "--scan-include-tests"]) == 0
    summary = (out / "scan_summary.md").read_text(encoding="utf-8")
    assert "`tests/test_ratio.py:2` `assert ratio(4, 2) == 2`" in summary


def _git_repo(path: Path) -> None:
    git = ["git", "-C", str(path), "-c", "user.name=t", "-c", "user.email=t@t"]
    subprocess.run([*git, "init", "-q"], check=True)
    subprocess.run([*git, "add", "-A"], check=True)
    subprocess.run([*git, "commit", "-q", "-m", "x"], check=True)


def test_git_state_at_root_ignores_a_directory_that_only_sits_inside_another_repository(tmp_path: Path) -> None:
    from research_pipeline.scan.pipeline import _git_state
    (tmp_path / "vendored").mkdir()
    (tmp_path / "vendored" / "m.py").write_text("x = 1\n", encoding="utf-8")
    _git_repo(tmp_path)
    assert _git_state(tmp_path, at_root=True)["dirty"] is False
    assert _git_state(tmp_path / "vendored", at_root=True) == {}
    assert "commit" in _git_state(tmp_path / "vendored")


def _scan_twice_args(tmp_path: Path, *extra: str) -> list[str]:
    return ["--mode", "scan", "--input", str(_repo(tmp_path)), "--output-dir", str(tmp_path / "out"), "--backend",
            "openai", "--model", "gpt-5.5", "--yes", "--esbmc-command", "esbmc", "--no-capability-probes", *extra]


def _prepare_scan(monkeypatch, analyzer) -> None:
    monkeypatch.setattr(main, "build_analyzer", lambda **kw: analyzer)
    monkeypatch.setattr(main, "LLMClient", lambda **kw: type("C", (), {"model": kw["model"]})())
    monkeypatch.setattr("research_pipeline.scan.pipeline.run_verify", _fake_verify([]))


def test_a_resumed_scan_does_not_ask_for_the_contract_reviews_it_already_has(tmp_path: Path, monkeypatch) -> None:
    answer = {"plausible": True, "cause": "reachable", "reason": "ok"}
    first = _ConfirmedReviewer(answer)
    _prepare_scan(monkeypatch, first)
    assert _run_main(monkeypatch, _scan_twice_args(tmp_path)) == 0
    assert first.asked
    second = _ConfirmedReviewer(answer)
    _prepare_scan(monkeypatch, second)
    assert _run_main(monkeypatch, _scan_twice_args(tmp_path, "--resume")) == 0
    assert second.asked == []
    report = json.loads((tmp_path / "out" / "scan_report.json").read_text(encoding="utf-8"))
    assert all(r["contract_review"]["plausible"] for r in report["results"] if r["verdict"] == "CONFIRMED")


def test_a_failed_contract_review_is_asked_again_on_resume(tmp_path: Path, monkeypatch) -> None:
    _prepare_scan(monkeypatch, _ConfirmedReviewer(RuntimeError("boom")))
    assert _run_main(monkeypatch, _scan_twice_args(tmp_path)) == 0
    retry = _ConfirmedReviewer({"plausible": True, "cause": "reachable", "reason": "ok"})
    _prepare_scan(monkeypatch, retry)
    assert _run_main(monkeypatch, _scan_twice_args(tmp_path, "--resume")) == 0
    assert retry.asked


def test_no_contract_review_flag_skips_the_review_calls(tmp_path: Path, monkeypatch) -> None:
    analyzer = _ConfirmedReviewer({"plausible": False, "cause": "invalid_input", "reason": "x"})
    _prepare_scan(monkeypatch, analyzer)
    assert _run_main(monkeypatch, _scan_twice_args(tmp_path, "--no-contract-review")) == 0
    report = json.loads((tmp_path / "out" / "scan_report.json").read_text(encoding="utf-8"))
    assert analyzer.asked == [] and all("contract_review" not in r for r in report["results"])


def test_a_lookup_that_raises_is_recorded_as_not_checked_and_the_report_is_still_written(tmp_path: Path, monkeypatch) -> None:
    def broken(repository: str, function: str) -> dict:
        raise TypeError("unexpected gh output")
    monkeypatch.setattr(main, "github_repository", lambda root: "o/r")
    monkeypatch.setattr(main, "find_remote_duplicates", broken)
    _prepare_scan(monkeypatch, _FullReviewer({"plausible": True, "cause": "reachable", "reason": "ok"}))
    assert _run_main(monkeypatch, _scan_twice_args(tmp_path, "--scan-duplicates")) == 0
    report = json.loads((tmp_path / "out" / "scan_report.json").read_text(encoding="utf-8"))
    confirmed = [r for r in report["results"] if r["verdict"] == "CONFIRMED"]
    assert confirmed and all(r["remote_duplicates"] == {"checked": False, "items": []} for r in confirmed)


def test_scan_duplicates_outside_github_says_so_and_searches_nothing(tmp_path: Path, monkeypatch, capsys) -> None:
    monkeypatch.setattr(main, "github_repository", lambda root: None)
    monkeypatch.setattr(main, "find_remote_duplicates", lambda *a: pytest.fail("searched without a GitHub origin"))
    _prepare_scan(monkeypatch, _FullReviewer({"plausible": True, "cause": "reachable", "reason": "ok"}))
    assert _run_main(monkeypatch, _scan_twice_args(tmp_path, "--scan-duplicates")) == 0
    assert "duplicatas não serão buscadas" in capsys.readouterr().out


def test_scan_files_keeps_only_the_functions_of_that_file(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out", files=("calc.py",))
    assert sorted(t.qualname for t in plan.targets) == ["first", "label", "ratio"]
    assert all(Path(t.file).name == "calc.py" for t in plan.targets)


def test_scan_files_refuses_a_file_with_no_selectable_function(tmp_path: Path) -> None:
    with pytest.raises(ValueError, match="nada.py"):
        plan_scan(_repo(tmp_path), tmp_path / "out", files=("nada.py",))


def test_cli_scan_accepts_a_file(tmp_path: Path, monkeypatch) -> None:
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", str(_repo(tmp_path) / "app.py"),
                                   "--output-dir", str(out), "--backend", "openai"]) == 0
    selection = json.loads((out / "scan_selection.json").read_text(encoding="utf-8"))
    assert sorted(t["function"] for t in selection["targets"]) == ["head", "mean"]


def test_cli_scan_accepts_file_and_function(tmp_path: Path, monkeypatch) -> None:
    out = tmp_path / "out"
    assert _run_main(monkeypatch, ["--mode", "scan", "--input", f"{_repo(tmp_path) / 'app.py'}::head",
                                   "--output-dir", str(out), "--backend", "openai"]) == 0
    selection = json.loads((out / "scan_selection.json").read_text(encoding="utf-8"))
    assert [t["function"] for t in selection["targets"]] == ["head"]


class _ManyAnalyzer(_Analyzer):
    def analyze(self, unit):
        self.units.append(unit)
        self.telemetry_events.append({"total_tokens": 10})
        if unit.qualname == "ratio":
            return [_finding("a / b"), _finding("a + b"), _finding("a - b")]
        return []


def test_scan_cap_sends_only_n_hypotheses_per_function_and_reports_the_rest(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out", max_per_function=1)
    calls: list = []
    report = execute_scan(plan, analyzer=_ManyAnalyzer(), spec_llm=None, verify=_fake_verify(calls))
    assert [h.suspect_expression for h in calls[0]["hypotheses"]] == ["a / b"]
    assert [c["expression"] for c in report["detection"]["capped"]] == ["a + b", "a - b"]
    assert plan.to_dict()["max_per_function"] == 1
    assert "Fora da fila por economia (2)" in (tmp_path / "out" / "relatorio.html").read_text(encoding="utf-8")


def test_scan_without_cap_sends_every_hypothesis(tmp_path: Path) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    calls: list = []
    report = execute_scan(plan, analyzer=_ManyAnalyzer(), spec_llm=None, verify=_fake_verify(calls))
    assert len(calls[0]["hypotheses"]) == 3 and "capped" not in report["detection"]
    assert "max_per_function" not in plan.to_dict()


class _WrongResultAnalyzer(_Analyzer):
    def analyze(self, unit):
        self.units.append(unit)
        self.telemetry_events.append({"total_tokens": 10})
        if unit.qualname != "ratio":
            return []
        wrong = _finding("a / b", verifiable=False)
        wrong.metadata["failure_mode"] = "wrong_result"
        other = _finding("b", verifiable=False)
        other.metadata["failure_mode"] = "other"
        return [wrong, other]


@pytest.mark.parametrize("enabled", [True, False])
def test_scan_value_held_sends_wrong_result_findings_to_the_value_oracle(tmp_path: Path, enabled) -> None:
    plan = plan_scan(_repo(tmp_path), tmp_path / "out", value_held=enabled)
    calls: list = []
    report = execute_scan(plan, analyzer=_WrongResultAnalyzer(), spec_llm=None, verify=_fake_verify(calls))
    sent = calls[0]["hypotheses"] if calls else []
    if enabled:
        assert [(h.suspect_expression, h.oracle) for h in sent] == [("a / b", "value")]
        assert "A15" in plan.variants and plan.to_dict()["value_held"] is True
        assert report["detection"]["held"] == 1
    else:
        assert sent == [] and "A15" not in plan.variants and "value_held" not in plan.to_dict()


def test_each_session_appends_how_it_ran_before_any_llm_call(tmp_path: Path, monkeypatch) -> None:
    """execucoes.jsonl: one line per session (first run and resume), with the command, so a scan that stops
    halfway still records its configuration; the report carries the command too."""
    monkeypatch.setattr(sys, "argv", ["main.py", "--mode", "scan", "--profile", "completo"])
    plan = plan_scan(_repo(tmp_path), tmp_path / "out")
    report = execute_scan(plan, analyzer=_Analyzer(fail_on="mean"), spec_llm=None, verify=_fake_verify([]))
    execute_scan(plan, analyzer=_Analyzer(), spec_llm=None, resume=True, verify=_fake_verify([]))
    rows = [json.loads(line) for line in (tmp_path / "out" / "execucoes.jsonl").read_text().splitlines()]
    assert [row["resumed"] for row in rows] == [False, True]
    assert rows[0]["argv"][-2:] == ["--profile", "completo"]
    assert rows[0]["targets"] == len(plan.targets) and rows[0]["detection_fingerprint"]
    assert "commit" in rows[0]["pipeline"]
    assert report["config"]["argv"] == sys.argv
    # S2: whether replays ran cut from the network is part of how the scan ran
    assert isinstance(rows[0]["network"]["isolated"], bool) and report["config"]["network"] == rows[0]["network"]
