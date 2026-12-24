"""Folha para uma pessoa dar nota, às cegas, a 50 achados que o juiz LLM já avaliou. Não chama LLM.

    python scripts/folha_conferencia.py JUIZ AMOSTRA.json CHAVE SAIDA            cria folha.html e gabarito_nao_abrir.json
    python scripts/folha_conferencia.py --comparar SAIDA respostas.json          concordância e kappa

Sorteio com semente fixa: 20 achados que o juiz chamou de mesmo defeito, 15 de parecido e 15 de diferente, um por bug, metade
do Opus e metade do Sonnet. Como as três notas não aparecem na folha na proporção real, o kappa vale para esta folha. A
página não diz a versão, o modelo nem a nota do juiz. Escrito com Claude Code.
"""

from __future__ import annotations

import html
import json
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from julgar_causa import fix_diff, functions_text, parts_of  # noqa: E402

QUOTA = {"same_defect": 20, "related": 15, "different": 15}
VERSIONS = ("V0-", "V2-", "V8-")
SEED = 20261223


def draw(judged: dict[str, list[dict]]) -> list[dict]:
    """One finding per bug at most, with the quota of each grade split between the two models."""
    rng, used, out = random.Random(SEED), set(), []
    for verdict, quota in QUOTA.items():
        for model, size in (("opus", quota - quota // 2), ("sonnet", quota // 2)):
            pool = [(bug, f) for bug, rows in judged.items() for f in rows
                    if f["verdict"] == verdict and model in f["run"] and f["run"].startswith(VERSIONS)]
            rng.shuffle(pool)
            taken = 0
            for bug, finding in pool:
                if bug not in used and taken < size:
                    used.add(bug)
                    taken += 1
                    out.append({"bug": bug, **finding})
            if taken < size:
                raise ValueError(f"só {taken} de {size} achados {verdict} do {model}")
    rng.shuffle(out)
    return out


def kappa(pairs: list[tuple[str, str]]) -> float:
    """Cohen's kappa of two raters."""
    n = len(pairs)
    agree = sum(a == b for a, b in pairs) / n
    left, right = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    chance = sum(left[k] * right[k] for k in left) / n**2
    return 1.0 if chance == 1 else (agree - chance) / (1 - chance)


PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Conferência das notas</title><style>
body{font:16px/1.5 system-ui;max-width:900px;margin:auto;padding:16px;color:#1c1c1c;background:#fafafa}
pre{background:#f0f0f0;padding:10px;overflow:auto;font-size:13px;max-height:420px}.c{background:#fff;border:1px solid #ddd;
border-radius:8px;padding:16px;margin:20px 0}.a{color:#096b2c}.r{color:#a11515}label{display:block;padding:6px}
#t{position:sticky;top:0;background:#fafafa;padding:8px;border-bottom:1px solid #ddd}textarea{width:100%}
</style><div id="t"><b id="n"></b> <button onclick="baixar()">Salvar respostas</button></div>
<div translate="no"><h1>Conferência das notas</h1><p>Em cada item: leia qual é o bug, veja o conserto e diga se o palpite da IA
fala <b>desse mesmo bug</b>. Não precisa rodar nada. Na dúvida, escolha a que parece mais certa e escreva a dúvida. As
respostas ficam guardadas neste navegador; dá para parar e voltar. No fim, clique em Salvar respostas.</p></div>
<!--ITENS--><script>
const K='conferencia-20261223',R=JSON.parse(localStorage.getItem(K)||'{}'),N=document.querySelectorAll('.c').length;
function g(){localStorage.setItem(K,JSON.stringify(R));n.textContent=Object.values(R).filter(x=>x.nota).length+' de '+N}
document.querySelectorAll('.c').forEach(c=>{const i=c.id;R[i]=R[i]||{};c.querySelectorAll('input').forEach(e=>{
e.checked=R[i].nota==e.value;e.onchange=()=>{R[i].nota=e.value;g()}});const o=c.querySelector('textarea');o.value=R[i].obs||'';
o.oninput=()=>{R[i].obs=o.value;g()}});g();
function baixar(){const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(R,null,1)]));
a.download='respostas.json';a.click()}</script></html>"""


def _diff_html(text: str) -> str:
    rows = []
    for line in text.splitlines():
        css = "a" if line.startswith("+") else "r" if line.startswith("-") else ""
        rows.append(f'<span class="{css}">{html.escape(line)}</span>')
    return "\n".join(rows)


def item_html(number: int, row: dict, criteria: dict) -> str:
    folder, parts = parts_of(row["bug"])
    e = html.escape
    choices = "".join(f'<label><input type="radio" name="q{number}" value="{value}"> {text}</label>' for value, text in (
        ("same_defect", "<b>É o mesmo bug</b>: o palpite explica a causa certa"),
        ("related", "<b>Parecido</b>: mesmo lugar ou mesmo efeito, mas a causa está errada ou incompleta"),
        ("different", "<b>Diferente</b>: fala de outra coisa")))
    return (f'<div class="c" id="i{number}"><h2 translate="no">Item {number}</h2><h3 translate="no">O bug</h3>'
            f'<p>{e(criteria["defect"])}</p><p>{e(criteria["trigger"])}</p>'
            f'<details open><summary translate="no">O conserto (vermelho saiu, verde entrou)</summary>'
            f'<pre translate="no">{_diff_html(fix_diff(folder, parts))}</pre></details>'
            f'<details><summary translate="no">A função com bug</summary><pre translate="no">{e(functions_text(folder, parts))}</pre>'
            f'</details><h3 translate="no">O palpite da IA</h3><pre translate="no">{e(row["expression"])}</pre>'
            f'<p>{e(row["property"])}</p><p>{e(row["note"])}</p><div translate="no"><h3>Sua nota</h3>{choices}'
            f'<textarea rows="2" placeholder="Dúvida ou comentário (opcional)"></textarea></div></div>')


def main(argv: list[str]) -> int:
    if argv[:1] == ["--comparar"]:
        key = json.loads((Path(argv[1]) / "gabarito_nao_abrir.json").read_text(encoding="utf-8"))
        answers = json.loads(Path(argv[2]).read_text(encoding="utf-8"))
        pairs = [(answers[i]["nota"], row["verdict"]) for i, row in key.items() if answers.get(i, {}).get("nota")]
        if not pairs:
            print("nenhuma resposta")
            return 1
        binary = [(str(a == "same_defect"), str(b == "same_defect")) for a, b in pairs]
        print(f"{len(pairs)} de {len(key)} respondidos; iguais {sum(a == b for a, b in pairs)}; kappa das 3 notas "
              f"{kappa(pairs):.2f}; kappa de 'mesmo bug' ou não {kappa(binary):.2f}")
        print("pessoa x juiz:", dict(Counter(pairs)))
        return 0
    judge, sample, chave, out = Path(argv[0]), Path(argv[1]), argv[2], Path(argv[3])
    bugs = json.loads(sample.read_text(encoding="utf-8"))[chave]
    data = {b: json.loads((judge / f"{b}.json").read_text(encoding="utf-8")) for b in bugs}
    rows = draw({b: d.get("findings", []) for b, d in data.items()})
    out.mkdir(parents=True, exist_ok=True)
    if (out / "folha.html").exists():
        raise SystemExit("a folha já existe; não vou trocar uma que pode ter sido respondida")
    items = "\n".join(item_html(n, row, data[row["bug"]]["criteria"]) for n, row in enumerate(rows, 1))
    (out / "folha.html").write_text(PAGE.replace("<!--ITENS-->", items), encoding="utf-8")
    (out / "gabarito_nao_abrir.json").write_text(json.dumps({f"i{n}": row for n, row in enumerate(rows, 1)}, indent=1,
                                                            ensure_ascii=False), encoding="utf-8")
    print(f"{len(rows)} itens em {out / 'folha.html'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
