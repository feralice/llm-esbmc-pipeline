"""Compara, nas hipóteses cuja 1ª resposta de especificação foi rejeitada por formato, o prompt atual com o mesmo
prompt mais um esqueleto do JSON com todas as chaves exigidas. Conta quantas respostas passam na checagem de formato
(`prepare_spec`), sem rodar o ESBMC na especificação. Chama o claude_cli, uma chamada por hipótese e por braço.

Uso: medir_esqueleto_especificacao.py SAIDA.json [N]   (N = quantas hipóteses; padrão 16)"""

import glob
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from research_pipeline.llm.failure_policy import FailurePolicy  # noqa: E402
from research_pipeline.verify.attempts import prepare_spec  # noqa: E402
from research_pipeline.verify.caller_facts import collect_facts, render_section  # noqa: E402
from research_pipeline.verify.hypothesis import BugHypothesis  # noqa: E402
from research_pipeline.verify.llm_client import LLMClient  # noqa: E402
from research_pipeline.verify.loop import SYSTEM_PROMPT, _user_prompt, precheck  # noqa: E402
from research_pipeline.verify.rules import ALL_RULES  # noqa: E402

ESBMC = [str(Path.home() / "esbmc-master/build/src/esbmc/esbmc")]
REPORTS = [*sorted(glob.glob(str(ROOT / "artifacts/scan_amazon_2026-11-22/*/scan_report.json"))),
           str(ROOT / "artifacts/pgene601/congelado-2026-11-16-r1/v2_verify_report.json")]


def rejected_first_attempts() -> list[dict]:
    found = {}
    for path in REPORTS:
        for result in json.loads(Path(path).read_text(encoding="utf-8"))["results"]:
            attempts = result.get("attempts") or []
            if attempts and attempts[0].get("problems"):
                found[result["hypothesis"]["hypothesis_id"]] = result["hypothesis"]
    return [found[key] for key in sorted(found)]


def skeleton(grounded) -> str:
    from research_pipeline.verify.spec import InputSpec, resolved_types
    params, attrs = resolved_types(InputSpec({}, {}, ()), grounded)
    shape = {"params": {n: "" for n, t in params.items() if not t},
             "attributes": {n: "" for n, t in attrs.items() if not t},
             "stubs": {key: "" for key in grounded.stub_keys}, "assumptions": []}
    return json.dumps(shape, ensure_ascii=False)


def main(output: Path, limit: int) -> None:
    llm = LLMClient(backend="claude_cli", model="sonnet", api_key="ollama", base_url="https://api.openai.com/v1/responses",
                    timeout_seconds=600, request_delay=0.0, isolated=False, policy=FailurePolicy())
    rows = []
    for raw in rejected_first_attempts():
        if len(rows) >= limit:
            break
        h = BugHypothesis(**{k: v for k, v in raw.items() if k in BugHypothesis.__dataclass_fields__})
        path = Path(h.file) if Path(h.file).is_absolute() else ROOT / h.file
        if not path.exists():
            continue
        source = path.read_text(encoding="utf-8", errors="replace")
        grounded, verdict, reason = precheck(h, source, ESBMC, ALL_RULES)
        if grounded is None:
            continue
        facts = collect_facts(h, grounded, source, graph=None)
        context = render_section(facts, grounded)
        base = _user_prompt(grounded, "", "", context)
        with_skeleton = base + "\n\nFill in this JSON: keep every key, give a type for every empty value, " \
                               "and leave assumptions empty unless the code or its callers guarantee one:\n" \
                               + skeleton(grounded)
        row = {"function": h.function, "stubs_exigidos": len(grounded.stub_keys)}
        for arm, prompt in (("sem_esqueleto", base), ("com_esqueleto", with_skeleton)):
            try:
                reply = llm.complete(SYSTEM_PROMPT, prompt, json_mode=True)
                _, problems, _ = prepare_spec(reply.harness, grounded, facts, require_property=False)
                row[arm] = {"passa": not problems, "problemas": problems[:3],
                            "tokens": int((reply.telemetry or {}).get("total_tokens") or 0)}
            except Exception as exc:  # noqa: BLE001
                row[arm] = {"passa": None, "erro": f"{type(exc).__name__}: {exc}"[:200]}
        rows.append(row)
        print(json.dumps(row, ensure_ascii=False)[:400], flush=True)
        output.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 16)
