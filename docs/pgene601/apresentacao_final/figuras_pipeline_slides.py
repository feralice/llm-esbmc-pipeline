"""Figuras do pipeline para os slides 9 (visão geral) e 10 (exemplo SimpleIO), no estilo de artigo.

Uso: python figuras_pipeline_slides.py PASTA_DE_SAIDA
Gera pipeline_visao_geral.png e pipeline_exemplo.png. Cores: verde = etapa com LLM; cinza-azulado = programa
sem LLM; azul = verificação. Números da visão geral: rodada de referência (artigo.tex, seção Método):
47 arquivos -> 53 unidades; 122 achados; 106 seguem; 6 barradas; 13 de 106 confirmadas.
Exemplo: caso cps_simpleio_43 (artifacts/pgene601/congelado-2026-11-16-r1/v2_verify_report.json).
"""
import os
import sys
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

for f in ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"):
    try:
        font_manager.fontManager.addfont("/mnt/c/Windows/Fonts/" + f)
    except OSError:
        pass
plt.rcParams["font.family"] = ["Arial", "Liberation Sans", "DejaVu Sans"]

LLM, PROG, VERIF = "#4C8C5A", "#6B7A8F", "#3B5B7A"
INK, MUTED = "#1F2937", "#5B6573"
W, GAP, HDR = 1.5, 0.375, 0.34
XS = [i * (W + GAP) for i in range(5)]


def draw(path, steps, H, height, y1, y2, extra=None, wrap=18, body=10.5, head=11.5, note=9.5):
    fig = plt.figure(figsize=(9.0, height), dpi=220)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-0.02, 9.02)
    ax.set_ylim(0, height)
    ax.axis("off")

    def box(x, y, color, num, title, text, n):
        shell = FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0,rounding_size=0.08", fc="white", ec=color,
                               lw=1.6, zorder=2)
        ax.add_patch(shell)
        hd = Rectangle((x, y + H - HDR), W, HDR, fc=color, ec="none", zorder=3)
        ax.add_patch(hd)
        hd.set_clip_path(shell)
        ax.text(x + 0.09, y + H - HDR / 2, f"{num}  {title}", ha="left", va="center", color="white",
                fontsize=head, fontweight="bold", zorder=4)
        ax.text(x + 0.09, y + H - HDR - 0.08, textwrap.fill(text, wrap), ha="left", va="top", color=INK,
                fontsize=body, linespacing=1.22, zorder=4)
        if n:
            ax.text(x + 0.09, y + 0.07, n, ha="left", va="bottom", color=color, fontsize=note, fontweight="bold",
                    zorder=4)

    def arrow(p, q, color=MUTED):
        ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=9, lw=1.3, color=color, zorder=1,
                                     shrinkA=0, shrinkB=0))

    def line(xs, ys, color=MUTED):
        ax.plot(xs, ys, color=color, lw=1.3, solid_capstyle="butt", zorder=1)

    colors = {"L": LLM, "P": PROG, "V": VERIF}
    for i, (k, num, title, text, n) in enumerate(steps):
        x = XS[i % 5]
        y = y1 if i < 5 else y2
        box(x, y, colors[k], num, title, text, n)
    for row_y in (y1, y2):
        for i in range(4):
            arrow((XS[i] + W + 0.02, row_y + H / 2), (XS[i + 1] - 0.02, row_y + H / 2))
    ymid = (y1 + y2 + H) / 2
    xa, xb = XS[4] + W / 2, XS[0] + W / 2
    line([xa, xa], [y1, ymid])
    line([xa, xb], [ymid, ymid])
    arrow((xb, ymid), (xb, y2 + H + 0.02))
    if extra:
        extra(ax, arrow, line)
    fig.savefig(path, facecolor="white")


def reparo(ax, arrow, line):
    y2, H = 0.98, 1.5
    ry, rh = 0.06, 0.58
    x0, x1 = XS[1], XS[2] + W
    ax.add_patch(FancyBboxPatch((x0, ry), x1 - x0, rh, boxstyle="round,pad=0,rounding_size=0.08", fc="white",
                                ec=LLM, lw=1.6, zorder=2))
    ax.text(x0 + 0.09, ry + rh - 0.09, "Reparo e self-healing", ha="left", va="top", color=LLM, fontsize=10.8,
            fontweight="bold", zorder=4)
    ax.text(x0 + 0.09, ry + 0.08, "O LLM corrige os tipos e o código em volta, até 3 vezes", ha="left",
            va="bottom", color=INK, fontsize=9.2, zorder=4)
    xe = XS[2] + W / 2
    arrow((xe, y2 - 0.02), (xe, ry + rh + 0.02), color=LLM)
    ax.text(xe + 0.07, (y2 + ry + rh) / 2, "ESBMC recusa o teste", ha="left", va="center", color=LLM, fontsize=9,
            style="italic")
    xt = XS[0] + W / 2
    line([x0, xt], [ry + rh / 2, ry + rh / 2], color=LLM)
    arrow((xt, ry + rh / 2), (xt, y2 - 0.02), color=LLM)
    lx, ly = XS[3] - 0.05, 0.62
    for k, (c, t) in enumerate([(LLM, "etapa com LLM"), (PROG, "programa, sem LLM"), (VERIF, "verificação")]):
        ax.add_patch(Rectangle((lx, ly - k * 0.2), 0.16, 0.12, fc=c, ec="none", zorder=3))
        ax.text(lx + 0.22, ly - k * 0.2 + 0.06, t, ha="left", va="center", color=INK, fontsize=9.2)
    ax.text(lx + 1.75, ly + 0.06, "Números: rodada de\nreferência (16/11/2026).\nRevisão de contrato\n(opcional) não mostrada.",
            ha="left", va="top", color=MUTED, fontsize=8, linespacing=1.2)


GERAL = [
    ("P", "1", "Entrada", "Arquivos Python: uma função ou o repositório inteiro", ""),
    ("P", "2", "Unidades", "A árvore sintática (AST) divide o código: uma unidade por função", "47 → 53 unidades"),
    ("L", "3", "Detecção", "O LLM aponta a linha, a expressão e a proteção que falta", "122 achados"),
    ("L", "4", "Triagem", "O LLM separa o que o ESBMC consegue testar", "106 seguem"),
    ("P", "5", "Recorte", "Confere na AST, recorta o arquivo e troca bibliotecas por stubs", "6 barradas"),
    ("L", "6", "Tipos", "O LLM devolve só os tipos das entradas, em JSON", "não escreve código"),
    ("P", "7", "Harness", "Programa de teste gerado sem LLM, com entradas de valor qualquer", ""),
    ("V", "8", "ESBMC", "Procura uma entrada que cause o erro (BMC)", ""),
    ("V", "9", "CPython", "Repete o erro com o código original da função", "até 400 execuções"),
    ("V", "10", "Veredito", "Confirmado se o ESBMC e o CPython concordam", "13 de 106 hipóteses"),
]
EXEMPLO = [
    ("P", "1", "Entrada", "Função map_range: converte entre duas faixas", ""),
    ("P", "2", "Unidades", "A AST separa a função: 1 unidade", ""),
    ("L", "3", "Detecção", "Suspeita: se in_min e in_max forem iguais, divide por zero", ""),
    ("L", "4", "Triagem", "Dá para testar: é um erro que quebra o programa", ""),
    ("P", "5", "Recorte", "Corta o que vem depois da conta suspeita", ""),
    ("L", "6", "Tipos", "Todas as entradas são float", ""),
    ("P", "7", "Harness", "Chama map_range com cinco números quaisquer", ""),
    ("V", "8", "ESBMC", "Acha valores que dão ZeroDivisionError", ""),
    ("V", "9", "CPython", "Com zeros, o erro se repete: float division by zero", ""),
    ("V", "10", "Veredito", "Confirmado; o PR #43 do SimpleIO corrigiu o defeito", ""),
]

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    os.makedirs(out, exist_ok=True)
    draw(os.path.join(out, "pipeline_visao_geral.png"), GERAL, 1.5, 4.15, 2.62, 0.98, extra=reparo, body=10, wrap=19)
    draw(os.path.join(out, "pipeline_exemplo.png"), EXEMPLO, 1.25, 2.95, 1.6, 0.08, body=11, head=11.5, wrap=16)
    print("ok", out)
