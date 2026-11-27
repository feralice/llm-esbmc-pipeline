import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

plt.rcParams["font.family"] = "DejaVu Sans"
fig, ax = plt.subplots(figsize=(7.16, 2.9))
ax.set_xlim(0, 100); ax.set_ylim(0, 40); ax.axis("off")

W, H = 17.0, 9.5
def box(x, y, num, title, sub, llm, dashed=False):
    ax.add_patch(FancyBboxPatch((x, y), W, H, boxstyle="round,pad=0.25,rounding_size=1.2",
                 fc="#d9d9d9" if llm else "white", ec="black", lw=0.9, ls="--" if dashed else "-"))
    ax.text(x + W/2, y + H*0.66, f"{num}  {title}", ha="center", va="center", fontsize=7.2, fontweight="bold")
    ax.text(x + W/2, y + H*0.28, sub, ha="center", va="center", fontsize=5.3)

def arrow(p, q, style="-|>", rad=0.0, dashed=False):
    ax.add_patch(FancyArrowPatch(p, q, arrowstyle=style, mutation_scale=7, lw=0.9, color="black",
                 connectionstyle=f"arc3,rad={rad}", ls="--" if dashed else "-"))

xs = [2, 22, 42, 62]
row1 = [("1", "Entrada", "função ou repositório", False),
        ("2", "Detecção", "hipóteses de bug", True),
        ("3", "Triagem", "verificável ou não", True),
        ("4", "Tipos", "JSON das entradas", True)]
for x, (n, t, s, l) in zip(xs, row1):
    box(x, 27, n, t, s, l)
for a, b in zip(xs[:-1], xs[1:]):
    arrow((a + W + 0.3, 27 + H/2), (b - 0.3, 27 + H/2))

xs2 = [2, 22, 42, 62, 82]
row2 = [("5", "Harness", "programa de teste", False),
        ("6", "ESBMC", "verificação limitada", False),
        ("7", "Replay", "no CPython", False),
        ("8", "Revisão", "de contrato", True)]
for x, (n, t, s, l) in zip(xs2, row2):
    box(x, 10, n, t, s, l, dashed=(n == "8"))
for a, b in zip(xs2[:2], xs2[1:3]):
    arrow((a + W + 0.3, 10 + H/2), (b - 0.3, 10 + H/2))
# 7 -> 8 é opcional (tracejado); 7 -> veredito direto, por cima da caixa 8
arrow((42 + W + 0.3, 10 + H/2), (62 - 0.3, 10 + H/2), dashed=True)
ax.plot([42 + W/2, 42 + W/2], [10 + H + 0.3, 21.3], color="black", lw=0.9)
ax.plot([42 + W/2, 82 + W/2], [21.3, 21.3], color="black", lw=0.9)
arrow((82 + W/2, 21.3), (82 + W/2, 10 + H + 0.3))

# 4 -> 5 (volta para a linha de baixo)
ax.plot([62 + W/2, 62 + W/2], [27 - 0.3, 23.2], color="black", lw=0.9)
ax.plot([62 + W/2, 2 + W/2], [23.2, 23.2], color="black", lw=0.9)
arrow((2 + W/2, 23.2), (2 + W/2, 10 + H + 0.3))

# veredito
box(82, 10, "", "Veredito", "", False)
ax.texts[-1].remove(); ax.texts[-1].remove()
ax.text(82 + W/2, 10 + H*0.70, "Veredito", ha="center", va="center", fontsize=7.2, fontweight="bold")
ax.text(82 + W/2, 10 + H*0.30, "confirmado, só CPython\nou só hipótese", ha="center", va="center", fontsize=5.6)
arrow((62 + W + 0.3, 10 + H/2), (82 - 0.3, 10 + H/2), dashed=True)

# reparo: ESBMC -> reparo -> harness
ax.add_patch(FancyBboxPatch((22, 0.8), W, 6.2, boxstyle="round,pad=0.25,rounding_size=1.0", fc="#d9d9d9", ec="black", lw=0.9))
ax.text(22 + W/2, 4.7, "Reparo", ha="center", va="center", fontsize=7.0, fontweight="bold")
ax.text(22 + W/2, 2.6, "ajusta o harness", ha="center", va="center", fontsize=5.8)
arrow((22 + W/2, 10 - 0.3), (22 + W/2, 7.3))
ax.text(22 + W/2 + 1.0, 8.55, "recusa", fontsize=5.6, va="center")
ax.plot([22 - 0.3, 2 + W/2], [3.9, 3.9], color="black", lw=0.9)
arrow((2 + W/2, 3.9), (2 + W/2, 10 - 0.3))

# legenda
ax.add_patch(FancyBboxPatch((66, 1.2), 4, 3, boxstyle="round,pad=0.1,rounding_size=0.5", fc="#d9d9d9", ec="black", lw=0.7))
ax.text(71.5, 2.7, "etapa com modelo de linguagem", fontsize=5.8, va="center")
ax.add_patch(FancyBboxPatch((66, -2.6), 4, 3, boxstyle="round,pad=0.1,rounding_size=0.5", fc="white", ec="black", lw=0.7, clip_on=False))
ax.text(71.5, -1.1, "etapa determinística", fontsize=5.8, va="center", clip_on=False)
ax.add_patch(FancyBboxPatch((66, -6.4), 4, 3, boxstyle="round,pad=0.1,rounding_size=0.5", fc="white", ec="black", lw=0.7, ls="--", clip_on=False))
ax.text(71.5, -4.9, "opcional, fora da rodada de referência", fontsize=5.8, va="center", clip_on=False)
fig.savefig("pipeline.pdf", bbox_inches="tight", pad_inches=0.03)
fig.savefig("pipeline.png", dpi=300, bbox_inches="tight", pad_inches=0.03)
