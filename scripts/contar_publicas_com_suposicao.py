"""How many hypotheses on a public function got an assumption taken from callers, or HANDLED_BY_CALLER (plan item 8).

    python scripts/contar_publicas_com_suposicao.py REPORT.json [REPORT.json ...]

Reads the "results" of a v2_verify_report.json or scan_report.json. A hypothesis counts as "com suposicao" when
one of its attempts has ``caller_assumptions``; "HANDLED_BY_CALLER" is its verdict. "Public" follows
research_pipeline.scan.exposure.is_public by the function name only (no ``__all__``: the sources are not in the
report), so the count is an upper bound. No LLM. Written with Claude Code on 07/12/2026.
"""

from __future__ import annotations

import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from research_pipeline.scan.exposure import is_public


def classify(result: dict) -> tuple[bool, bool, bool]:
    """(public, has caller assumption, handled by caller)."""
    function = result["hypothesis"]["function"]
    assumed = any(a.get("caller_assumptions") for a in result.get("attempts") or [])
    return is_public(function), assumed, result.get("verdict") == "HANDLED_BY_CALLER"


def count(results: list[dict]) -> Counter:
    total: Counter = Counter()
    for result in results:
        public, assumed, handled = classify(result)
        total["hipoteses"] += 1
        total["publicas"] += public
        total["com_suposicao"] += assumed
        total["handled_by_caller"] += handled
        total["publicas_com_suposicao"] += public and assumed
        total["publicas_handled_by_caller"] += public and handled
    return total


def main(paths: list[str]) -> int:
    for path in paths:
        results = json.loads(Path(path).read_text())["results"]
        print(path, dict(count([r for r in results if "hypothesis" in r])))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
