"""第11回の区画間移動の図を作成する．"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams["font.family"] = "Hiragino Sans"
fig, ax = plt.subplots(figsize=(10, 2.8))
ax.set(xlim=(0, 1), ylim=(0, 1))
ax.axis("off")

for x, label, color in [
    (0.04, "感受性者\n$S(t)$", "C0"),
    (0.40, "感染性を持つ\n人数 $I(t)$", "C1"),
    (0.76, "除去者\n$R(t)$", "C0"),
]:
    ax.add_patch(FancyBboxPatch(
        (x, 0.28), 0.19, 0.40, boxstyle="round,pad=0.015",
        facecolor="white", edgecolor=color, linewidth=2,
    ))
    ax.text(x + 0.095, 0.48, label, ha="center", va="center", fontsize=19)

for left, right, formula in [
    (0.25, 0.38, r"$\dfrac{\beta SI}{N}$"),
    (0.61, 0.74, r"$\gamma I$"),
]:
    ax.annotate("", xy=(right, 0.48), xytext=(left, 0.48),
                arrowprops={"arrowstyle": "->", "lw": 2})
    ax.text((left + right) / 2, 0.74, formula, ha="center", fontsize=18)

ax.text(0.5, 0.06, "移動元から出る人数と，移動先へ入る人数は同じ", ha="center", fontsize=14)
fig.tight_layout()
output = Path(__file__).resolve().parents[1] / "contents/figs/11/compartments.png"
fig.savefig(output, dpi=180)
