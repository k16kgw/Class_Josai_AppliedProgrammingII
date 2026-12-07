"""第10回のベクトル場と成分の模式図を作成する．"""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

plt.rcParams["font.family"] = "Hiragino Sans"
plt.rcParams["font.size"] = 12

output = Path(__file__).resolve().parents[1] / "contents/figs/10/vector_field_concept.png"
a, b, c, d = 0.6, 0.02, 0.9, 0.02
X, Y = np.meshgrid(np.arange(10.0, 100.0, 10.0), np.arange(10.0, 80.0, 10.0))
DX = a * X - b * X * Y
DY = -c * Y + d * X * Y
display_scale = 0.25

fig, axes = plt.subplots(1, 2, figsize=(12, 5.3))
field, components = axes

field.quiver(
    X, Y, display_scale * DX, display_scale * DY,
    angles="xy", scale_units="xy", scale=1, color="C0", alpha=0.45,
    width=0.004,
)
field.quiver(
    [60], [20], [display_scale * 12], [display_scale * 6],
    angles="xy", scale_units="xy", scale=1, color="C1", width=0.009,
)
field.plot(60, 20, "o", color="C1")
field.annotate(
    "注目する状態\n" + r"$P=(60,20)$",
    xy=(60, 20), xytext=(45, 43),
    arrowprops={"arrowstyle": "-", "color": "gray"},
    ha="center", va="center",
)
field.set(xlim=(0, 100), ylim=(0, 80), xlabel="被食者数 x [千体]",
          ylabel="捕食者数 y [千体]", title="相平面の各点に変化率の矢印を対応")
field.set_aspect("equal", adjustable="box")

components.annotate("", xy=(12, 6), xytext=(0, 0),
                    arrowprops={"arrowstyle": "->", "color": "C1", "lw": 3})
components.annotate("", xy=(12, 0), xytext=(0, 0),
                    arrowprops={"arrowstyle": "->", "color": "C0", "lw": 2})
components.annotate("", xy=(0, 6), xytext=(0, 0),
                    arrowprops={"arrowstyle": "->", "color": "C0", "lw": 2})
components.plot([0, 12], [6, 6], linestyle=":", color="gray")
components.plot([12, 12], [0, 6], linestyle=":", color="gray")
components.plot(0, 0, "o", color="black", markersize=4)
components.text(5.3, 4.2, r"$\boldsymbol{F}(60,20)=(12,6)$", ha="center", color="C1")
components.text(6, -0.9, r"$F_1(60,20)=12$", ha="center", color="C0")
components.text(0.7, 6.5, r"$F_2(60,20)=6$", va="bottom", color="C0")
components.set(xlim=(-2, 18), ylim=(-2, 10), xlabel="横方向の変化率 [千体/年]",
               ylabel="縦方向の変化率 [千体/年]", title="点Pでのベクトルを横・縦成分に分解")
components.set_xticks([0, 6, 12, 18])
components.set_yticks([0, 3, 6, 9])
components.set_aspect("equal", adjustable="box")
for ax in axes:
    ax.grid(True, alpha=0.2)
    ax.set_axisbelow(True)

fig.tight_layout(w_pad=3)
fig.savefig(output, dpi=180)
