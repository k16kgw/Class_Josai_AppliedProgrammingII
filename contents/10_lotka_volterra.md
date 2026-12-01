---
downloads:
  - file: ../data/lynx_hare_pelts.csv
    filename: lynx_hare_pelts.csv
    title: カンジキウサギとオオヤマネコの毛皮取引数（CSV）
---

# 第10回　生態系と連立微分方程式

### 今回の位置付け

1. 現象の理解
2. <span style="color:red">仮定の設定</span>
3. <span style="color:red">数理モデルの構築</span>
4. <span style="color:red">数値シミュレーション</span>
5. データとの比較
6. パラメタ推定
7. モデルの検証と改善

- **第8回**：二つの貯留量の変化を連立して計算した．
- **第9回**：周期関数を入力として応答を計算し，応答のデータから緩和係数を推定した．
- **第10回**：被食者と捕食者の増減を結び付け，二つの個体群の相互作用から生じる変動を計算する．

### 到達目標

今回は**二つの個体群の相互作用**と，**相平面による解の表示**を扱う．

- **立式**：増加・減少と接触による項を区別し，連立微分方程式を実装できる．
- **平衡点**：二つの変化率がともに0となる状態を求め，増減の条件を説明できる．
- **可視化**：時系列と相平面を対応させ，初期値や係数を変えた結果を比較できる．

<!--
105分の目安：準備・データの確認15分，仮定・立式と演習1に25分，平衡点・相平面と演習2に25分，係数の比較と演習3に20分，まとめ・課題説明10分，操作・質問の予備10分．発展課題は自主学習用．
本文は仮想の個体数と係数による数値実験で完結する．毛皮取引数は現象の確認に使い，観測モデルを含む実測データへの推定は追加しない．
-->

## 準備

````{note} 演習0：作業フォルダとNotebookの準備

1. 第10回の作業フォルダを作成せよ．

```bash
mkdir -p ~/applied_programming_ii/10/notebooks
mkdir -p ~/applied_programming_ii/10/reports/figures
cd ~/applied_programming_ii/10
```

作成するディレクトリ構成は次のとおりである．

```text
applied_programming_ii/
├── data/
│   └── lynx_hare_pelts.csv
└── 10/
    ├── README.md
    ├── notebooks/
    │   └── lotka_volterra.ipynb
    └── reports/
        └── figures/
```

2. 講義タイトル右上のダウンロードボタンから`lynx_hare_pelts.csv`を取得し，共通の`data`フォルダに保存せよ．
3. `~/applied_programming_ii/10/notebooks/`にPythonのNotebookを新規作成し，ファイル名を`lotka_volterra.ipynb`として保存せよ．以降のコードはこのNotebookに入力せよ．
4. `10`フォルダに`README.md`を作成し，次の解答欄を記入せよ．

```markdown
# 応用プログラミングII 第10回

- 氏名：
- 学籍番号：

## 演習1：相互作用の実装
1. （Notebookに関数を定義）
2. （Notebookに数値解を計算するコードを記載して実行）

## 演習2：平衡点からの出発
1. （Notebookに比較図を出力）
2. 平衡点での変化：

## 演習3：捕食者の減少率の変更
1. （Notebookに比較図を出力）

## 課題1：初期個体数の変更
1. （Notebookに比較図を出力）

## 課題2：被食者の資源制約
1. （Notebookに関数と数値解を計算するコードを記載して実行）
2. （Notebookに比較図を出力）
3. 毛皮数と比較するために必要な情報：
```

5. `lotka_volterra.ipynb`の最初のコードセルに，ライブラリと保存先の設定をまとめて入力し，実行せよ．

<!-- cell:setup -->
```python
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp

plt.rcParams["font.family"] = "Hiragino Sans"
PROJECT_DIR = Path.home() / "applied_programming_ii" / "10"
DATA_DIR = Path.home() / "applied_programming_ii" / "data"
FIGURE_DIR = PROJECT_DIR / "reports" / "figures"
FIGURE_DIR.mkdir(parents=True, exist_ok=True)
print("データの有無:", (DATA_DIR / "lynx_hare_pelts.csv").exists())
```

````

## 復習とデータの準備

- **連立微分方程式**：第8回と同じく，複数の状態変数の変化を同時に計算する．初期値のリストと右辺が返す変化率の順番をそろえる．
- **観測モデル**：第7・8回と同じく，状態変数をデータと比較する量へ換算する関係を考える．今回は個体数と毛皮取引数を区別する．

### 毛皮取引数の確認

毛皮を取引した商社ハドソン湾会社の記録から，カンジキウサギとカナダオオヤマネコの年ごとの毛皮数を見る．出典はデータを配布するRパッケージの[説明資料](https://tsibbledata.tidyverts.org/reference/pelt.html)で確認できる．授業用CSVは千枚へ換算してある．

年と二種類の毛皮取引数を`pelts`へ読み込む．

<!-- cell:read -->
```python
pelts = pd.read_csv(DATA_DIR / "lynx_hare_pelts.csv")
```

先頭の行・期間・欠損値を確認する．

<!-- cell:inspect -->
```python
print(pelts.head())
print("期間:", pelts["year"].min(), "〜", pelts["year"].max(), "行数:", len(pelts))
print("欠損値の数:")
print(pelts.isna().sum().to_string())
```

<!-- output:inspect -->
```text
   year  hare_pelts_thousand  lynx_pelts_thousand
0  1845                19.58                30.09
1  1846                19.60                45.15
2  1847                19.61                49.15
3  1848                11.99                39.52
4  1849                28.04                21.23
期間: 1845 〜 1935 行数: 91
欠損値の数:
year                   0
hare_pelts_thousand    0
lynx_pelts_thousand    0
```

- `year`：年．
- `hare_pelts_thousand`：カンジキウサギの毛皮取引数（千枚）．
- `lynx_pelts_thousand`：カナダオオヤマネコの毛皮取引数（千枚）．

二種類の毛皮数を，同じ時間軸に描く．

<!-- cell:data_plot -->
```python
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(pelts["year"], pelts["hare_pelts_thousand"], color="tab:blue", label="カンジキウサギ")
ax.plot(pelts["year"], pelts["lynx_pelts_thousand"], color="tab:orange", label="カナダオオヤマネコ")
ax.set_xlabel("年")
ax.set_ylabel("毛皮取引数 [千枚]")
ax.set_title("二種類の毛皮取引数の変動")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "data.png", dpi=150)
plt.show()
```

![毛皮取引数の時系列](figs/10/data.png)

**繰り返す増減と，二種類の山の時刻のずれ**に注目する．毛皮取引数には，生息する個体数に加えて，捕獲にかけた人手や時間，取引条件が影響する．

- **データで確認すること**：二種類の取引数が変動し，山の時刻にもずれがあること．
- **数値実験で調べること**：二種の相互作用から，増減と山の時刻のずれが生じる仕組み．以下では仮想の個体数と係数を与える．

実測データに係数を合わせる際は，個体数から捕獲・取引される毛皮数への換算も設定する．課題2では，この対応に必要な情報を考える．

## 相互作用の仮定と方程式

### 二つの個体群の増減

- **個体群**：同じ地域に生息する同じ種の個体の集まり．
- **被食者**：他の動物に食べられる側の個体群．ここではカンジキウサギに対応させる．捕食者がいなければ，現在の個体数に比例して増えると仮定する．
- **捕食者**：被食者を食べる側の個体群．ここではカナダオオヤマネコに対応させる．被食者がいなければ，現在の個体数に比例して減ると仮定する．
- **二種の接触**：生息範囲と接触条件が一定で，二種が十分に混ざっていると仮定する．一個体の被食者が捕食者と接触する頻度を捕食者数に比例させると，被食者全体での接触の頻度は両者の個体数の積に比例する．

これらを組み合わせた**Lotka–Volterraモデル**は，次の連立微分方程式である．

$$
\begin{aligned}
\frac{dx}{dt}&=ax-bxy,\\
\frac{dy}{dt}&=-cy+dxy.
\end{aligned}
$$

- $t$ ：経過時間（年）．
- $x(t)$ ：被食者の個体数（千個体）．
- $y(t)$ ：捕食者の個体数（千個体）．
- $a>0$ ：被食者の自然増加率（1/年）．
- $c>0$ ：捕食者の自然減少率（1/年）．
- $b,d>0$ ：接触に伴う被食者の減少と捕食者の増加を，それぞれ決める係数（1／千個体／年）．

| 項 | 個体数の変化との対応 |
| --- | --- |
| $ax$ | 第3回の指数成長と同じ，現在の被食者数に比例する増加 |
| $-bxy$ | 捕食者との接触による，被食者の減少 |
| $-cy$ | 第2回の指数減衰と同じ，現在の捕食者数に比例する減少 |
| $dxy$ | 餌を得ることによる，捕食者の増加 |

**捕食による被食者の減少と，捕食者の繁殖による増加を別々の係数で表す**．そのため，接触の頻度に同じ積 $xy$ を使っても，係数 $b,d$ は分ける．背景は[サンディエゴ州立大学の講義資料](https://jmahaffy.sdsu.edu/courses/f17/math636/beamer/lotvol.pdf)も参照できる．

### 計算条件と右辺の実装

仮想の条件として，初期個体数を被食者40千個体・捕食者9千個体とし，30年間の変化を計算する．出力する時刻を0〜30年の601点に設定する．

係数・初期値・出力時刻を準備する．

<!-- cell:conditions -->
```python
a, b, c, d = 0.6, 0.02, 0.9, 0.02
state0 = [40.0, 9.0]  # 被食者・捕食者の初期個体数 [千個体]
t_eval = np.linspace(0.0, 30.0, 601)  # 出力時刻 [年]
```

第8回の2タンクと同じく，右辺の関数は状態を受け取り，二つの変化率をリストで返す．初期値・状態変数・変化率の順番を，**被食者，捕食者**でそろえる．

````{note} 演習1：相互作用の実装

1. 各項の符号を確認して【】を埋め，<span style="color:red">右辺の関数をNotebookに定義せよ</span>．

二つの変化率を，被食者・捕食者の順に並べる．

```python
def lotka_volterra_rhs(t, state, a, b, c, d):
    x, y = state
    dxdt = 【被食者の変化率】
    dydt = 【捕食者の変化率】
    return [dxdt, dydt]
```

2. 第8回と同じ`solve_ivp`の呼び出し方で【】を埋め，<span style="color:red">数値解を計算するコードを実行せよ</span>．

右辺・計算区間・初期値を指定し，解の配列から二種の個体数を取り出す．

```python
sol = solve_ivp(
    【右辺の関数・計算区間・初期値】,
    t_eval=t_eval, args=(a, b, c, d), rtol=1e-8, atol=1e-9,
)
x, y = 【二種の数値解の配列】
```
````

````{hidden-answer} 演習1の解答例

**1．右辺の関数**

増加項と減少項を，方程式と同じ符号で書く．

<!-- cell:rhs -->
```python
def lotka_volterra_rhs(t, state, a, b, c, d):
    x, y = state
    dxdt = a * x - b * x * y
    dydt = -c * y + d * x * y
    return [dxdt, dydt]
```

**2．数値解の計算**

準備した右辺と初期値を渡す．`args`の係数は，右辺の関数の`state`以降の引数と同じ順に並べる．

<!-- cell:simulate -->
```python
sol = solve_ivp(
    lotka_volterra_rhs, (0.0, 30.0), state0,
    t_eval=t_eval, args=(a, b, c, d), rtol=1e-8, atol=1e-9,
)
x, y = sol.y
```

- **コードの補足**：`sol.y`の1行目が被食者，2行目が捕食者の解である．`x, y = sol.y`で，それぞれを時刻順の配列として取り出す．
````

## 時系列と相平面

### 計算結果の確認

計算の成否，解の配列の形，二種の個体数の最小値を確認する．

<!-- cell:simulate_report -->
```python
print("計算の成否:", sol.success)
print("解の配列の形:", sol.y.shape)
print(f"被食者の最小個体数: {x.min():.2f} 千個体")
print(f"捕食者の最小個体数: {y.min():.2f} 千個体")
```

<!-- output:simulate_report -->
```text
計算の成否: True
解の配列の形: (2, 601)
被食者の最小個体数: 17.24 千個体
捕食者の最小個体数: 8.87 千個体
```

二つの状態変数について，601時点の値が得られる．以下では，**同じ計算結果を時刻ごとの増減と二種の個体数の組の両方から読む**．

### 平衡点と相平面の定義

- **平衡点**：右辺のすべての変化率が0となる状態．その状態を初期値にすると，解は一定のままとなる．
- **相平面**：二つの状態変数を横軸・縦軸に取った平面．今回は横軸を被食者数 $x$ ，縦軸を捕食者数 $y$ とする．
- **軌道**：相平面上で，時刻ごとの組 $(x(t),y(t))$ を順につないだ曲線．軌道上の一点が，同じ時刻の二種の個体数を表す．

平衡点は $x(a-by)=0$ と $y(-c+dx)=0$ を同時に満たすため，

$$
(x,y)=(0,0),\qquad (x_*,y_*)=\left(\frac{c}{d},\frac{a}{b}\right)
$$

となる．添字 $*$ は正の平衡点の座標を表す．本文の係数では $(x_*,y_*)=(45,30)$ である．

二種の個体数が正のとき，各変化率の符号は次の条件で決まる．等号が成り立つときは，対応する種の変化率が0になる．

| 変化する個体群 | 増加する条件 | 減少する条件 |
| --- | --- | --- |
| 被食者 | 捕食者数 $y<a/b=30$ | 捕食者数 $y>a/b=30$ |
| 捕食者 | 被食者数 $x>c/d=45$ | 被食者数 $x<c/d=45$ |

**一方の個体数が，もう一方の増減を決める**．相平面では，この条件を軌道の進む向きと対応させられる．

左に二種の時系列，右に同じ解の相平面を描く．

<!-- cell:base_plot -->
```python
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(t_eval, x, color="tab:blue", label="被食者")
axes[0].plot(t_eval, y, color="tab:orange", label="捕食者")
axes[0].set_xlabel("経過時間 [年]")
axes[0].set_ylabel("個体数 [千個体]")
axes[1].plot(x, y, color="tab:blue", label="基準条件")
axes[1].plot(x[0], y[0], marker="o", linestyle="none", color="black", label="開始点")
axes[1].plot(c / d, a / b, marker="x", linestyle="none", color="tab:orange", label="正の平衡点")
axes[1].axvline(c / d, color="gray", linestyle=":", linewidth=0.8)
axes[1].axhline(a / b, color="gray", linestyle=":", linewidth=0.8)
axes[1].annotate("", xy=(x[20], y[20]), xytext=(x[10], y[10]),
                 arrowprops={"arrowstyle": "->", "color": "tab:blue", "mutation_scale": 14})
axes[1].set_xlabel("被食者 x [千個体]")
axes[1].set_ylabel("捕食者 y [千個体]")
for ax in axes:
    ax.grid(True)
    ax.legend(loc="upper right")
fig.suptitle("時系列と相平面")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "base.png", dpi=150)
plt.show()
```

````{dropdown} コードの補足：相平面の描画

- `axes[1].plot(x, y)`：同じ時刻の被食者数と捕食者数を組にして順につなぐ．黒丸は開始点，×は正の平衡点である．
- `axvline`・`axhline`：捕食者の増減が切り替わる $x=c/d$ と，被食者の増減が切り替わる $y=a/b$ を点線で示す．
- `annotate`：`xytext`から`xy`へ矢印を描く．ここでは0.5年後の点から1年後の点への向きを示す．`arrowprops`内の`arrowstyle`・`color`・`mutation_scale`は，矢印の形・色・先端の大きさを指定する．
````

![二種の時系列と相平面](figs/10/base.png)

被食者の山の後に捕食者の山が現れる流れを，増減の条件から読む．

- **初期状態**： $(x,y)=(40,9)$ では，被食者が増加し，捕食者が減少する．
- **捕食者の増加への切替**：被食者が45千個体を超えると，餌を得ることによる増加が自然減少を上回り，捕食者も増加する．
- **被食者の減少への切替**：捕食者が30千個体を超えると，捕食による減少が自然増加を上回り，被食者が減少する．
- **次の増加への移行**：被食者が45千個体を下回ると捕食者が減少し，その後に捕食者が30千個体を下回ると，被食者が再び増加する．

第9回では入力に周期を指定した．この計算では，**二種が互いの増減を変えることで，繰り返す変動が生じている**．

````{note} 演習2：平衡点からの出発

1. 本文の`solve_ivp`による計算を使い，初期条件を正の平衡点に変更せよ．結果を`x_eq, y_eq`に保存し，本文の描画に重ねた<span style="color:red">時系列と相平面の比較図をNotebookに出力せよ</span>．相平面では，平衡点からの解を点で表示せよ．
2. 二つの変化率に基づき，平衡点から出発したときの<span style="color:red">個体数の変化を1文で説明せよ</span>．

````

````{hidden-answer} 演習2の解答例

本文の初期条件だけを平衡点の式に置き換える．

<!-- cell:ex2_calc -->
```{code-block} python
:linenos:
:emphasize-lines: 1
:class: code-focus

state0_eq = [c / d, a / b]
sol_eq = solve_ivp(
    lotka_volterra_rhs, (0.0, 30.0), state0_eq,
    t_eval=t_eval, args=(a, b, c, d), rtol=1e-8, atol=1e-9,
)
x_eq, y_eq = sol_eq.y
```

本文の図に平衡点からの解を重ねる．

<!-- cell:ex2_plot -->
```{code-block} python
:linenos:
:emphasize-lines: 4,5,9
:class: code-focus

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(t_eval, x, color="tab:blue", label="被食者")
axes[0].plot(t_eval, y, color="tab:orange", label="捕食者")
axes[0].plot(t_eval, x_eq, color="tab:blue", linestyle="--", label="被食者・平衡点")
axes[0].plot(t_eval, y_eq, color="tab:orange", linestyle="--", label="捕食者・平衡点")
axes[0].set_xlabel("経過時間 [年]")
axes[0].set_ylabel("個体数 [千個体]")
axes[1].plot(x, y, color="tab:blue", label="基準条件")
axes[1].plot(x_eq[0], y_eq[0], marker="o", linestyle="none", color="gray", label="平衡点からの解")
axes[1].plot(x[0], y[0], marker="o", linestyle="none", color="black", label="開始点")
axes[1].plot(c / d, a / b, marker="x", linestyle="none", color="tab:orange", label="正の平衡点")
axes[1].set_xlabel("被食者 x [千個体]")
axes[1].set_ylabel("捕食者 y [千個体]")
for ax in axes:
    ax.grid(True)
    ax.legend(loc="upper right")
fig.suptitle("初期条件による解の違い")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise2.png", dpi=150)
plt.show()
```

![平衡点と変動する解の比較](figs/10/exercise2.png)

**2．変化**：両方の変化率が0なので，被食者45千個体，捕食者30千個体のまま一定となる．

````

### 係数と平衡点の関係

捕食者の自然減少率 $c$ を変えると，被食者の平衡点 $x_*=c/d$ が変わる．それに伴う軌道全体の変化を数値計算で確認する．

````{note} 演習3：捕食者の減少率の変更

1. 初期条件`state0`と係数 $a,b,d$ を固定し，被食者が30千個体を超えると捕食者が増加するように，自然減少率を設定せよ．変更後の係数を`c_changed`とし，本文の`solve_ivp`で計算した結果を`x_changed, y_changed`へ保存せよ．本文の描画に変更後の解と平衡点を追加した<span style="color:red">時系列と相平面の比較図をNotebookに出力せよ</span>．

````

````{hidden-answer} 演習3の解答例

捕食者の増加条件は $x>c/d$ なので， $c_{\mathrm{changed}}/d=30$ となる係数を求める． $c_{\mathrm{changed}}$ は変更後の自然減少率であり，コードでは`c_changed`に対応する．

<!-- cell:ex3_calc -->
```{code-block} python
:linenos:
:emphasize-lines: 1
:class: code-focus

c_changed = 30.0 * d
sol_changed = solve_ivp(
    lotka_volterra_rhs, (0.0, 30.0), state0,
    t_eval=t_eval, args=(a, b, c_changed, d), rtol=1e-8, atol=1e-9,
)
x_changed, y_changed = sol_changed.y
```

本文の図へ変更後の解と平衡点を追加する．

<!-- cell:ex3_plot -->
```{code-block} python
:linenos:
:emphasize-lines: 4,5,9,14
:class: code-focus

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(t_eval, x, color="tab:blue", label="被食者")
axes[0].plot(t_eval, y, color="tab:orange", label="捕食者")
axes[0].plot(t_eval, x_changed, color="tab:blue", linestyle="--", label="被食者・変更後")
axes[0].plot(t_eval, y_changed, color="tab:orange", linestyle="--", label="捕食者・変更後")
axes[0].set_xlabel("経過時間 [年]")
axes[0].set_ylabel("個体数 [千個体]")
axes[1].plot(x, y, color="tab:blue", label="基準条件")
axes[1].plot(x_changed, y_changed, color="gray", linestyle="--", label="変更後")
axes[1].plot(x[0], y[0], marker="o", linestyle="none", color="black", label="開始点")
axes[1].plot(c / d, a / b, marker="x", linestyle="none", color="tab:orange", label="正の平衡点")
axes[1].set_xlabel("被食者 x [千個体]")
axes[1].set_ylabel("捕食者 y [千個体]")
axes[1].plot(c_changed / d, a / b, marker="s", linestyle="none", color="tab:orange", label="変更後の平衡点")
for ax in axes:
    ax.grid(True)
    ax.legend(loc="upper right")
fig.suptitle("捕食者の自然減少率の変更")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise3.png", dpi=150)
plt.show()
```

![係数の変更による軌道の変化](figs/10/exercise3.png)

被食者の平衡点 $x_*=c/d$ は45から30千個体へ変わり，捕食者の平衡点 $y_*=a/b=30$ は共通である．捕食者の自然減少率が下がるため，捕食者が増加に転じるのに必要な被食者数も小さくなる．

````

## まとめ

- **相互作用による変動**：二種の個体数の積に比例する項を通じて，互いの増減を変えることで繰り返す変動が生じる．
- **平衡点と増減の条件**：正の平衡点は $(c/d,a/b)$ であり，捕食者数が $a/b$ より小さいと被食者が増え，被食者数が $c/d$ より大きいと捕食者が増える．
- **二つの表示**：時系列は増減や山の時刻を，相平面は二種の個体数の関係と変化の順序を示す．

## 課題

````{warning} 課題1：初期個体数の変更

1. 本文の係数と計算期間を固定し，初期個体数を被食者20千個体・捕食者40千個体に変更せよ．初期値を`state0_initial`，計算結果を`x_initial, y_initial`に保存し，本文の描画に変更後の解を追加した<span style="color:red">時系列と相平面の比較図をNotebookに出力せよ</span>．

````

````{hidden-answer} 課題1の解答例

本文の計算で，初期値のリストを変更する．

<!-- cell:hw1_calc -->
```{code-block} python
:linenos:
:emphasize-lines: 1
:class: code-focus

state0_initial = [20.0, 40.0]
sol_initial = solve_ivp(
    lotka_volterra_rhs, (0.0, 30.0), state0_initial,
    t_eval=t_eval, args=(a, b, c, d), rtol=1e-8, atol=1e-9,
)
x_initial, y_initial = sol_initial.y
```

本文の時系列と相平面に，変更後の解を追加する．初期値を変更しても，係数から求まる平衡点は共通である．

<!-- cell:hw1_plot -->
```{code-block} python
:linenos:
:emphasize-lines: 4,5,9
:class: code-focus

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(t_eval, x, color="tab:blue", label="被食者")
axes[0].plot(t_eval, y, color="tab:orange", label="捕食者")
axes[0].plot(t_eval, x_initial, color="tab:blue", linestyle="--", label="被食者・変更後")
axes[0].plot(t_eval, y_initial, color="tab:orange", linestyle="--", label="捕食者・変更後")
axes[0].set_xlabel("経過時間 [年]")
axes[0].set_ylabel("個体数 [千個体]")
axes[1].plot(x, y, color="tab:blue", label="基準条件")
axes[1].plot(x_initial, y_initial, color="gray", linestyle="--", label="変更後")
axes[1].plot(x[0], y[0], marker="o", linestyle="none", color="black", label="開始点")
axes[1].plot(c / d, a / b, marker="x", linestyle="none", color="tab:orange", label="正の平衡点")
axes[1].set_xlabel("被食者 x [千個体]")
axes[1].set_ylabel("捕食者 y [千個体]")
for ax in axes:
    ax.grid(True)
    ax.legend(loc="upper right")
fig.suptitle("初期個体数の変更")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework1.png", dpi=150)
plt.show()
```

![初期個体数を変更した解](figs/10/homework1.png)

初期状態 $(20,40)$ では，被食者数が45未満，捕食者数が30より大きいため，両方の個体数が減少する．初期値によって，変動の幅と山の現れる時刻が変わる．

````

### 課題2の準備：資源制約の追加

被食者の餌や生息場所による制約を，第4回のLogistic項で表す．被食者の自然増加項 $ax$ を $ax(1-x/K)$ に変更すると，

$$
\begin{aligned}
\frac{dx}{dt}&=ax\left(1-\frac{x}{K}\right)-bxy,\\
\frac{dy}{dt}&=-cy+dxy
\end{aligned}
$$

となる． $K>0$ は被食者の環境収容力（千個体）であり，他の記号は本文と同じ量を表す．ここでは $K=100$ を与え，初期条件と他の係数を本文と同じにする．

正の平衡点では捕食者の式から $x_*=c/d$ となる．これを被食者の式に代入すると，

$$
(x_*,y_*)=\left(\frac{c}{d},\frac{a}{b}\left(1-\frac{c}{dK}\right)\right).
$$

この平衡点で両種が正になる条件は $K>c/d$ である．今回の係数では $(x_*,y_*)=(45,16.5)$ となる．

````{warning} 課題2：被食者の資源制約

1. 本文の右辺をコピーし，関数名を`logistic_predator_rhs`，引数を`(t, state, a, b, c, d, K)`として，被食者の式を変更せよ．本文の`solve_ivp`による計算に`K`を加えて渡し，結果を`x_limited, y_limited`に保存するように，<span style="color:red">関数と数値解を計算するコードをNotebookに記載して実行せよ</span>．
2. 本文の描画を使い，二つのモデルの解とそれぞれの正の平衡点を示した<span style="color:red">時系列と相平面の比較図をNotebookに出力せよ</span>．
3. このモデルを毛皮取引数と比較するために，<span style="color:red">個体数と毛皮数の関係について必要な情報を一つ述べよ</span>．

````

````{hidden-answer} 課題2の解答例

**1．右辺の変更と数値解**

被食者の自然増加項に環境収容力を加える．捕食の項と捕食者の式は本文と共通である．

<!-- cell:hw2_rhs -->
```{code-block} python
:linenos:
:emphasize-lines: 3
:class: code-focus

def logistic_predator_rhs(t, state, a, b, c, d, K):
    x, y = state
    dxdt = a * x * (1 - x / K) - b * x * y
    dydt = -c * y + d * x * y
    return [dxdt, dydt]
```

環境収容力を100千個体に設定する．

<!-- cell:hw2_conditions -->
```python
K = 100.0
```

本文の計算で右辺の関数を変更し，`args`の末尾に`K`を加える．

<!-- cell:hw2_calc -->
```python
sol_limited = solve_ivp(
    logistic_predator_rhs, (0.0, 30.0), state0,
    t_eval=t_eval, args=(a, b, c, d, K), rtol=1e-8, atol=1e-9,
)
x_limited, y_limited = sol_limited.y
```

**2．二つのモデルの比較図**

本文の時系列と相平面に，資源制約を加えた解を重ねる．相平面には，準備節で求めた変更後の平衡点も加える．

<!-- cell:hw2_plot -->
```{code-block} python
:linenos:
:emphasize-lines: 4,5,9,12
:class: code-focus

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(t_eval, x, color="tab:blue", label="被食者")
axes[0].plot(t_eval, y, color="tab:orange", label="捕食者")
axes[0].plot(t_eval, x_limited, color="tab:blue", linestyle="--", label="被食者・変更後")
axes[0].plot(t_eval, y_limited, color="tab:orange", linestyle="--", label="捕食者・変更後")
axes[0].set_xlabel("経過時間 [年]")
axes[0].set_ylabel("個体数 [千個体]")
axes[1].plot(x, y, color="tab:blue", label="基準条件")
axes[1].plot(x_limited, y_limited, color="gray", linestyle="--", label="変更後")
axes[1].plot(x[0], y[0], marker="o", linestyle="none", color="black", label="開始点")
axes[1].plot(c / d, a / b, marker="x", linestyle="none", color="tab:orange", label="基本モデルの平衡点")
axes[1].plot(c / d, (a / b) * (1 - c / (d * K)), marker="s", linestyle="none", color="tab:orange", label="資源制約ありの平衡点")
axes[1].set_xlabel("被食者 x [千個体]")
axes[1].set_ylabel("捕食者 y [千個体]")
for ax in axes:
    ax.grid(True)
    ax.legend(loc="upper right")
fig.suptitle("被食者への資源制約の追加")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework2.png", dpi=150)
plt.show()
```

![資源制約を追加した場合](figs/10/homework2.png)

この条件では，資源制約を加えた解の変動は次第に小さくなり，正の平衡点 $(45,16.5)$ に近づく．被食者の自然増加の仮定を変えると，軌道の形と長時間の変化も変わる．

**3．必要な情報**：例えば，**各年の罠の延べ設置日数**が考えられる．同じ個体数でも，罠の設置数や使用期間が変われば捕獲数も変わるため，個体数から毛皮取引数への換算に関係する．

````

### 提出先・期限

- 提出場所：WebClass「第10回課題」．
- 提出物：`README.md`とNotebookファイル`lotka_volterra.ipynb`．
- 提出期限：2026年12月12日(土)23:59．

## 自主学習用の発展課題

### 基本モデルの保存量

**保存量**は，解に沿って時間が進んでも値が変わらない量をいう．基本モデルの正の解について，基準量 $x_{\mathrm{ref}}=y_{\mathrm{ref}}=1$ 千個体を置き，次の関数を考える．

$$
H(x,y)=dx-c\log(x/x_{\mathrm{ref}})+by-a\log(y/y_{\mathrm{ref}})
$$

対数は自然対数であり，個体数を同じ単位の基準量で割ることで，その引数を無次元にしている． $H$ の単位は1/年である．

````{note} 発展課題：保存量と数値計算

1. 連鎖律と基本モデルの方程式から，<span style="color:red">$dH(x(t),y(t))/dt=0$ を証明せよ</span>．
2. 本文の`x, y`から保存量を計算し，<span style="color:red">初期値との差のグラフをNotebookに出力せよ</span>．

````

````{hidden-answer} 発展課題の解答例

**1．主張**

定数 $a,b,c,d>0$ の基本モデルの正の解 $(x(t),y(t))$ に対して， $H(x(t),y(t))$ は解の定義される区間で一定である．

**証明・ステップ1：連鎖律**

基準量は定数なので， $\log(x/x_{\mathrm{ref}})$ の時間微分は $x'/x$ ， $\log(y/y_{\mathrm{ref}})$ の時間微分は $y'/y$ となる．各項を微分すると，

$$
\frac{dH}{dt}=(d-c/x)x'+(b-a/y)y'.
$$

**証明・ステップ2：方程式の代入**

基本モデルの右辺を代入し， $x,y$ を各因子に掛ける．

$$
\begin{aligned}
\frac{dH}{dt}
&=(d-c/x)x(a-by)+(b-a/y)y(-c+dx)\\
&=(dx-c)(a-by)+(by-a)(dx-c).
\end{aligned}
$$

**証明・ステップ3：共通因子による整理**

共通の因子 $dx-c$ をくくると，

$$
\frac{dH}{dt}=(dx-c)\bigl((a-by)+(by-a)\bigr)=0.
$$

したがって $H$ は解に沿って一定である．

**初期条件と定義域の確認**

時刻0の値を使うと $H(x(t),y(t))=H(x(0),y(0))$ となる．この関数は $x,y>0$ で定義される．本文の数値解も，各出力時刻で両種の個体数が正となっている．

**2．数値解での確認**

数値解では近似誤差により保存量に小さなずれが生じる．基準量を与え，本文の解から保存量と初期値との差を計算する．


<!-- cell:advanced_calc -->
```python
x_ref, y_ref = 1.0, 1.0
H = d * x - c * np.log(x / x_ref) + b * y - a * np.log(y / y_ref)
H_error = H - H[0]
print(f"保存量の最大のずれ: {np.max(np.abs(H_error)):.2e} 1/年")
```

- **コードの補足**：`np.log`は自然対数を計算する．`H[0]`は計算開始時の保存量であり，`H - H[0]`で全時刻の値との差を求める．

<!-- output:advanced_calc -->
```text
保存量の最大のずれ: 2.62e-08 1/年
```

保存量のずれがどの程度かを時間順に描く．

<!-- cell:advanced_plot -->
```python
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.plot(t_eval, H_error, color="tab:blue")
ax.set_xlabel("経過時間 [年]")
ax.set_ylabel("Hの初期値からの差 [1/年]")
ax.set_title("数値解における保存量のずれ")
ax.grid(True)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "advanced.png", dpi=150)
plt.show()
```

![保存量の数値誤差](figs/10/advanced.png)

````
