import json
from pathlib import Path

from research_pipeline.llm.backends.codex import CodexAnalyzer
from research_pipeline.preprocess import preprocess_file


def test_codex_analyzer_parses_cli_json_and_normalizes(monkeypatch, tmp_path: Path) -> None:
    source = tmp_path / "sample.py"
    source.write_text("def divide(a: int, b: int) -> int:\n    return a // b\n", encoding="utf-8")
    unit = preprocess_file(source)[0]

    def fake_run(command, **kwargs):
        output_path = Path(command[command.index("-o") + 1])
        output_path.write_text(json.dumps({
            "findings": [{
                "finding_type": "suspected_bug",
                "category": "division_by_zero",
                "explanation": "divisor may be zero",
                "verifiable": True,
                "metadata": {"expression": "a // b"},
            }]
        }), encoding="utf-8")
        return type("Completed", (), {
            "returncode": 0,
            "stdout": '{"type":"turn.completed","usage":{"input_tokens":3,"output_tokens":4}}\n',
            "stderr": "",
        })()

    monkeypatch.setattr("research_pipeline.llm.backends.codex.subprocess.run", fake_run)

    analyzer = CodexAnalyzer(timeout_seconds=10)
    findings = analyzer.analyze(unit)

    assert len(findings) == 1
    assert findings[0].finding_type == "suspected_bug"
    assert findings[0].verifiable is True
    assert analyzer.telemetry_events[0]["provider"] == "codex"
    assert analyzer.telemetry_events[0]["total_tokens"] == 7


def test_lean_mode_is_off_by_default_and_adds_options_when_on(monkeypatch, tmp_path: Path) -> None:
    from research_pipeline.llm.codex_lean import ENV, lean_args

    assert lean_args({}) == []
    args = lean_args({ENV: "1"})
    assert "--ephemeral" in args and "--skip-git-repo-check" in args
    folder = Path(args[args.index("-C") + 1])
    assert not (folder / "AGENTS.md").exists() and (folder / "instructions.txt").is_file()
    assert "shell_tool" in args and "code_mode_host" not in args


def test_codex_analyzer_passes_lean_options_right_after_exec(monkeypatch, tmp_path: Path) -> None:
    from research_pipeline.llm.codex_lean import ENV

    source = tmp_path / "sample.py"
    source.write_text("def divide(a: int, b: int) -> int:\n    return a // b\n", encoding="utf-8")
    unit = preprocess_file(source)[0]
    seen = []

    def fake_run(command, **kwargs):
        seen.append(command)
        Path(command[command.index("-o") + 1]).write_text('{"findings": []}', encoding="utf-8")
        return type("Completed", (), {"returncode": 0, "stdout": "", "stderr": ""})()

    monkeypatch.setattr("research_pipeline.llm.backends.codex.subprocess.run", fake_run)
    monkeypatch.setenv(ENV, "1")
    CodexAnalyzer(timeout_seconds=10).analyze(unit)
    assert seen[0][1:3] == ["exec", "--ephemeral"]
    monkeypatch.delenv(ENV)
    CodexAnalyzer(timeout_seconds=10).analyze(unit)
    assert "--ephemeral" not in seen[1]
