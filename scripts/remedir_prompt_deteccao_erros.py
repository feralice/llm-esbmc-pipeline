"""Refaz só as funções que deram erro numa medição de prompt de detecção e grava o resultado completo corrigido.

Uso: remedir_prompt_deteccao_erros.py VARIANTES ENTRADA.json SAIDA.json"""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from medir_prompt_deteccao import ClaudeCliAnalyzer, dataset_units, run  # noqa: E402


def main(variants: tuple[str, ...], source: Path, output: Path) -> None:
    data = json.loads(source.read_text(encoding="utf-8"))
    rows = data["rows"]["dataset"]
    failed = {(r["group"], r["function"]) for r in rows if r["error"]}
    analyzer = ClaudeCliAnalyzer(model="sonnet", v2_detection=True, v2_variants=variants)
    redone = {(r["group"], r["function"]): r
              for r in run(analyzer, ((n, t) for n, t in dataset_units() if (n, t.qualname) in failed))}
    data["rows"]["dataset"] = [redone.get((r["group"], r["function"]), r) for r in rows]
    output.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main(tuple(v for v in sys.argv[1].split(",") if v), Path(sys.argv[2]), Path(sys.argv[3]))
