"""Monta o DATASET de rodar_tres_bracos.sh com bugs da triagem do BugsInPy (conjunto de ajuste, não de teste).

    python scripts/montar_piloto_bracos.py SAIDA [N]    (N par, padrão 20)

Metade dos N bugs quebra o programa (com a exceção esperada no gabarito) e metade dá resultado errado, todos da triagem e com
as duas versões no disco. A escolha
é um sorteio com semente fixa e não olha resultado de rodada nenhuma. Escrito com Claude Code.
"""
import json
import random
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SEED = 20261224
FOLDERS = ("funcao_com_bug", "funcao_corrigida", "arquivo_com_bug", "arquivo_corrigido")
PROJECTS = {"com_bug": Path.home() / ".cache/llm_esbmc/projetos",
            "corrigida": Path.home() / ".cache/llm_esbmc/projetos_corrigidos"}


def main(out: Path, size: int) -> None:
    data = ROOT / "dataset/bugs_reais"
    sample = json.loads((ROOT / "docs/experimentos/amostras/comparacao_prompts_2026-12-22.json").read_text())["triagem"]
    labels = {i["id"]: i for i in json.loads((data / "ground_truths.json").read_text())["items"]}
    known = [labels[b] for b in sample if b in labels]
    kinds = {"quebra": [i for i in known if i.get("expected_type") and i.get("failure_kind", "").startswith("excecao")],
             "resultado errado": [i for i in known if i.get("failure_kind") == "resultado_errado"]}
    chosen = []
    for kind, items in kinds.items():
        ready = [i for i in items if all((data / f / i["file"]).exists() for f in FOLDERS)
                 and all((p / i["id"]).is_dir() for p in PROJECTS.values())]
        chosen += sorted(random.Random(SEED).sample(sorted(ready, key=lambda i: i["id"]), size // 2), key=lambda i: i["id"])
        print(f"{kind}: {len(items)} na triagem, {len(ready)} com tudo no disco, {size // 2} sorteados (semente {SEED})")
    out.mkdir(parents=True)  # refuses to overwrite a dataset a run may be using
    for folder in FOLDERS:
        (out / folder).mkdir()
        for item in chosen:
            shutil.copy(data / folder / item["file"], out / folder)
    for version, source in PROJECTS.items():
        (out / "projetos" / version).mkdir(parents=True)
        for item in chosen:
            (out / "projetos" / version / item["id"]).symlink_to(source / item["id"])
    (out / "ground_truths.json").write_text(json.dumps({"items": chosen}, indent=1, ensure_ascii=False))
    for item in chosen:
        print(item["id"], item.get("expected_type") or "-", item["failure_kind"], item["function"], item["expression"][:70], sep=" | ")


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), int(sys.argv[2]) if len(sys.argv) > 2 else 20)
