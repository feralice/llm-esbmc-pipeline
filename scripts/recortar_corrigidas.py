"""Recorta de cada arquivo corrigido a mesma função que a LLM lê na versão com bug (controle de alarme falso).

    python scripts/recortar_corrigidas.py       # escreve funcao_corrigida/ nos dois conjuntos; não chama LLM

A função que o conserto apagou ou renomeou fica de fora e é listada. Escrito com Claude Code.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "scripts"), str(ROOT / "src")]

from coletar_bugsinpy_completo import excerpt  # noqa: E402


def cut(folder: Path, items: list[dict]) -> tuple[int, list[str]]:
    target, missing = folder / "funcao_corrigida", []
    target.mkdir(exist_ok=True)
    for item in items:
        fixed = folder / "arquivo_corrigido" / item["file"]
        text = excerpt(fixed.read_text(encoding="utf-8"), item["function"]) if fixed.exists() else None
        buggy = (folder / "funcao_com_bug" / item["file"]).read_text(encoding="utf-8")
        if text is None:
            missing.append(f"{item['id']}: {item['function']}")
        elif text.strip() == buggy.strip():
            missing.append(f"{item['id']}: igual à versão com bug")
        else:
            (target / item["file"]).write_text(text, encoding="utf-8")
    return len(items) - len(missing), missing


def main() -> None:
    for name, source in (("bugs_reais", "ground_truths.json"), ("bugsinpy_completo", "partes.json")):
        folder = ROOT / "dataset" / name
        done, missing = cut(folder, json.loads((folder / source).read_text(encoding="utf-8"))["items"])
        print(f"{name}: {done} recortadas, {len(missing)} fora", *missing, sep="\n  ")


if __name__ == "__main__":
    main()
