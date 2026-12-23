"""Sorteia os bugs da comparação de prompts (docs/experimentos/plano_comparacao_prompts_2026-12-22.md).

    python scripts/sortear_comparacao.py > docs/experimentos/amostras/comparacao_prompts_2026-12-22.json

``ensaio`` (5), ``triagem`` (100, base dos ajustes) e ``confirmacao`` (200, que ninguém lê antes do congelamento), sem
bug repetido e com a proporção de projetos do conjunto. Bugs já lidos ou já usados para ajustar prompts só podem cair no
ensaio ou na triagem. Fora do sorteio: bugs com mais de 8 funções mudadas e os sem versão corrigida. Escrito com Claude Code.
"""

from __future__ import annotations

import json
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BLOCKS = ROOT / "docs/experimentos/amostras/bugsinpy_completo_blocos_2026-12-22.json"
SEED, SIZES = 20261223, {"confirmacao": 200, "triagem": 100, "ensaio": 5}
READ = ("bloco_00", "novo_00", "bloco_01", "novo_01")


def draw(pool: dict[str, str], size: int, rng: random.Random) -> list[str]:
    """``size`` bugs with the project shares of ``pool`` (largest remainder), in random order."""
    groups = defaultdict(list)
    for bug, project in sorted(pool.items()):
        groups[project].append(bug)
    exact = {p: size * len(b) / len(pool) for p, b in groups.items()}
    count = {p: int(x) for p, x in exact.items()}
    for project in sorted(exact, key=lambda p: (count[p] - exact[p], p))[:size - sum(count.values())]:
        count[project] += 1
    picked = [b for p in sorted(groups) for b in rng.sample(groups[p], count[p])]
    rng.shuffle(picked)
    return picked


def main() -> None:
    blocks = json.loads(BLOCKS.read_text(encoding="utf-8"))
    truth = json.loads((ROOT / "dataset/bugs_reais/ground_truths.json").read_text(encoding="utf-8"))["items"]
    parts = json.loads((ROOT / "dataset/bugsinpy_completo/partes.json").read_text(encoding="utf-8"))["items"]
    project = {i["id"]: i["provenance"]["project"] for i in truth} | {i["bug"]: i["provenance"]["project"] for i in parts}
    fixed = ROOT / "dataset/bugs_reais/arquivo_corrigido"
    pool = {b: project[b] for name, bugs in blocks.items() if name.startswith(("bloco", "novo")) for b in bugs
            if name.startswith("novo") or (fixed / f"{b}.py").exists()}
    used = {b for name in READ for b in blocks[name]}
    pilot = json.loads((ROOT / "dataset/bugs_reais/amostra_deteccao.json").read_text(encoding="utf-8"))
    used |= {case["id"] for case in pilot["cases"]}
    rng = random.Random(SEED)
    out: dict = {"regra": __doc__, "semente": SEED, "ja_vistos": sorted(used & set(pool))}
    for name, size in SIZES.items():
        free = {b: p for b, p in pool.items() if name != "confirmacao" or b not in used}
        out[name] = draw(free, size, rng)
        pool = {b: p for b, p in pool.items() if b not in out[name]}
    out["sobra"] = sorted(pool)
    out["projetos"] = {name: dict(Counter(project[b] for b in out[name]).most_common()) for name in SIZES}
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
