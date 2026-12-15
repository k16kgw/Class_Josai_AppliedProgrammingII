"""第11回のSIRモデルで状態が取り得る三角形の領域を描く．"""

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Polygon


plt.rcParams["font.family"] = "Hiragino Sans"
plt.rcParams["font.size"] = 13
plt.rcParams["mathtext.fontset"] = "cm"

output = Path(__file__).resolve().parents[1] / "contents/figs/11/state_region.png"
output.parent.mkdir(parents=True, exist_ok=True)

fig, ax = plt.subplots(figsize=(7, 6))
main_color = "steelblue"
accent_color = "darkorange"

# Nを軸上の1の位置に置き，総人数によらない模式図にする．
region = Polygon([(0, 0), (1, 0), (0, 1)], facecolor="lightblue",
                 edgecolor=main_color, linewidth=2)
ax.add_patch(region)
ax.plot([0, 1], [1, 0], color=accent_color, linewidth=2.5)
ax.plot([0, 1, 0], [0, 0, 1], "o", color=main_color)

ax.text(0.29, 0.30, "状態が取り得る領域\n$S \\geq 0,\\ I \\geq 0$\n$R=N-S-I \\geq 0$",
        ha="center", va="center", linespacing=1.7)
ax.annotate("境界\n$S+I=N$\n$R=0$", xy=(0.58, 0.42), xytext=(0.78, 0.76),
            ha="center", va="center", color=accent_color,
            arrowprops={"arrowstyle": "->", "color": accent_color})
ax.annotate("$(0,N)$", xy=(0, 1), xytext=(10, 7), textcoords="offset points")
ax.annotate("$(N,0)$", xy=(1, 0), xytext=(7, 10), textcoords="offset points")

ax.set_xticks([0, 1], ["$0$", "$N$"])
ax.set_yticks([0, 1], ["$0$", "$N$"])
ax.set_xlim(-0.03, 1.22)
ax.set_ylim(-0.03, 1.12)
ax.set_aspect("equal")
ax.set_title("SIRモデルで状態が取り得る領域")
ax.set_xlabel("感受性者数 $S$ [人]")
ax.set_ylabel("感染性を持つ人数 $I$ [人]")
ax.spines[["top", "right"]].set_visible(False)
ax.spines[["left", "bottom"]].set_position(("data", 0))
fig.tight_layout()
fig.savefig(output, dpi=180)
plt.close(fig)
print(output)
