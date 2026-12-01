"""Figura do pipeline para o slide 9 (estilo de artigo): caixas com cabeçalho colorido, AST explícita,
contagens da rodada de referência de 16/11/2026 e o laço de reparo.

Uso: python figura_pipeline_slide.py [saida.png]
Cores: verde = etapa com LLM; cinza-azulado = programa sem LLM; azul = verificação.
Números (rodada de referência, artigo.tex, seção Método): 47 arquivos -> 53 unidades; 122 achados;
16 não verificáveis -> 106 seguem; 6 barradas na checagem inicial; 13 das 106 confirmadas.
"""
import sys
import textwrap

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

# Arial do Windows (WSL) ou equivalente; o texto da figura fica igual ao dos slides.
for f in ("arial.ttf", "arialbd.ttf", "ariali.ttf", "arialbi.ttf"):
    try:
        font_manager.fontManager.addfont("/mnt/c/Windows/Fonts/" + f)
    except OSError:
        pass
plt.rcParams["font.family"] = ["Arial", "Liberation Sans", "DejaVu Sans"]

LLM, PROG, VERIF = "#4C8C5A", "#6B7A8F", "#3B5B7A"
INK, MUTED = "#1F2937", "#5B6573"

W, H, GAP = 1.5, 1.5, 0.375
XS = [i * (W + GAP) for i in range(5)]
Y1, Y2 = 2.62, 0.98  # base das duas fileiras
HDR = 0.32

fig = plt.figure(figsize=(9.0, 4.15), dpi=300)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(-0.02, 9.02)
ax.set_ylim(0, 4.15)
ax.axis("off")


def box(x, y, w, h, color, num, title, body, note, dashed=False, wrap=20):
    shell = FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0,rounding_size=0.08",
                           fc="white", ec=color, lw=1.6, ls="--" if dashed else "-", zorder=2)
    ax.add_patch(shell)
    head = Rectangle((x, y + h - HDR), w, HDR, fc=color, ec="none", zorder=3)
    ax.add_patch(head)
    head.set_clip_path(shell)
    ax.text(x + 0.09, y + h - HDR / 2, f"{num}  {title}", ha="left", va="center", color="white",
            fontsize=10.5, fontweight="bold", zorder=4)
    ax.text(x + 0.09, y + h - HDR - 0.08, textwrap.fill(body, wrap), ha="left", va="top", color=INK,
            fontsize=9, linespacing=1.22, zorder=4)
    if note:
        ax.text(x + 0.09, y + 0.07, note, ha="left", va="bottom", color=color, fontsize=8.6,
                fontweight="bold", zorder=4)


def arrow(p, q, rad=0.0, color=MUTED, ls="-"):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle="-|>", mutation_scale=9, lw=1.3, color=color,
                                 connectionstyle=f"arc3,rad={rad}", ls=ls, zorder=1,
                                 shrinkA=0, shrinkB=0))


def line(xs, ys, color=MUTED, ls="-"):
    ax.plot(xs, ys, color=color, lw=1.3, ls=ls, solid_capstyle="butt", zorder=1)


# fileira 1: preparar e levantar hipóteses
box(XS[0], Y1, W, H, PROG, "1", "Entrada", "Arquivos Python: uma função ou o repositório inteiro", "")
box(XS[1], Y1, W, H, PROG, "2", "Unidades", "A árvore sintática (AST) divide o código: uma unidade por função", "47 → 53 unidades")
box(XS[2], Y1, W, H, LLM, "3", "Detecção", "O LLM aponta a linha, a expressão e a proteção que falta", "122 achados")
box(XS[3], Y1, W, H, LLM, "4", "Triagem", "O LLM marca o que o ESBMC consegue checar", "106 seguem")
box(XS[4], Y1, W, H, PROG, "5", "Recorte", "Confere a hipótese na AST, recorta o arquivo e troca bibliotecas por stubs", "6 barradas")
for i in range(4):
    arrow((XS[i] + W + 0.02, Y1 + H / 2), (XS[i + 1] - 0.02, Y1 + H / 2))

# fileira 2: montar o teste, verificar e confirmar
box(XS[0], Y2, W, H, LLM, "6", "Tipos", "O LLM devolve só os tipos das entradas, em JSON", "não escreve código")
box(XS[1], Y2, W, H, PROG, "7", "Harness", "Programa de teste gerado sem LLM, com entradas de valor qualquer", "")
box(XS[2], Y2, W, H, VERIF, "8", "ESBMC", "Procura uma entrada que cause o erro (BMC, laços até 5, 10, 20)", "")
box(XS[3], Y2, W, H, VERIF, "9", "CPython", "Repete o erro com o código original da função", "até 400 execuções")
box(XS[4], Y2, W, H, VERIF, "10", "Veredito", "Confirmado se o ESBMC e o CPython concordam", "13 de 106 hipóteses")
for i in range(4):
    arrow((XS[i] + W + 0.02, Y2 + H / 2), (XS[i + 1] - 0.02, Y2 + H / 2))

# da fileira 1 para a 2 (cotovelo)
ymid = (Y1 + Y2 + H) / 2
xa, xb = XS[4] + W / 2, XS[0] + W / 2
line([xa, xa], [Y1 - 0.0, ymid])
line([xa, xb], [ymid, ymid])
arrow((xb, ymid), (xb, Y2 + H + 0.02))

# laço de reparo: ESBMC recusa -> reparo -> tipos
RY, RH = 0.06, 0.58
rx0, rx1 = XS[1], XS[2] + W
rep = FancyBboxPatch((rx0, RY), rx1 - rx0, RH, boxstyle="round,pad=0,rounding_size=0.08", fc="white",
                     ec=LLM, lw=1.6, zorder=2)
ax.add_patch(rep)
ax.text(rx0 + 0.09, RY + RH - 0.09, "Reparo e self-healing", ha="left", va="top", color=LLM, fontsize=10.2,
        fontweight="bold", zorder=4)
ax.text(rx0 + 0.09, RY + 0.08, "O LLM corrige os tipos e o código em volta, até 3 vezes", ha="left", va="bottom",
        color=INK, fontsize=8.8, zorder=4)
xe = XS[2] + W / 2
arrow((xe, Y2 - 0.02), (xe, RY + RH + 0.02), color=LLM)
ax.text(xe + 0.07, (Y2 + RY + RH) / 2, "ESBMC recusa o teste", ha="left", va="center", color=LLM, fontsize=8.6,
        style="italic")
xt = XS[0] + W / 2
line([rx0, xt], [RY + RH / 2, RY + RH / 2], color=LLM)
arrow((xt, RY + RH / 2), (xt, Y2 - 0.02), color=LLM)

# legenda
lx, ly = XS[3] - 0.05, 0.62
for k, (c, t) in enumerate([(LLM, "etapa com LLM"), (PROG, "programa, sem LLM"), (VERIF, "verificação")]):
    ax.add_patch(Rectangle((lx, ly - k * 0.2), 0.16, 0.12, fc=c, ec="none", zorder=3))
    ax.text(lx + 0.22, ly - k * 0.2 + 0.06, t, ha="left", va="center", color=INK, fontsize=8.8)
ax.text(lx + 1.75, ly + 0.06, "Números: rodada de\nreferência (16/11/2026).\nRevisão de contrato\n(opcional) não mostrada.",
        ha="left", va="top", color=MUTED, fontsize=7.8, linespacing=1.2)

out = sys.argv[1] if len(sys.argv) > 1 else "figura_pipeline_slide.png"
fig.savefig(out, facecolor="white")
print("salvo em", out)
