---
downloads:
  - file: ../data/lynx_hare_pelts.csv
    filename: lynx_hare_pelts.csv
    title: lynx_hare_pelts.csv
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
- **第9回**：外部から周期入力を与えて応答を調べた．
- **第10回**：外部から周期を指定せず，被食者と捕食者の相互作用による変動を計算する．

### 到達目標

今回は**二つの個体群の相互作用**と，**相平面による解の表示**を扱う．

- **立式**：増加・減少と接触による項を区別し，連立微分方程式を実装できる．
- **平衡点**：二つの変化率がともに0となる状態を求められる．
- **可視化**：時系列と相平面を対応させ，初期値や係数の変更を比較できる．

<!--
105分の目安：準備・データの確認15分，仮定・立式と演習1に25分，平衡点・相平面と演習2に25分，係数の比較と演習3に20分，まとめ・課題説明10分，予備10分．発展課題は自主学習用．
-->

## 準備

````{note} 演習0：作業フォルダとNotebookの準備

1. 第10回のフォルダを作成せよ．

```bash
mkdir -p ~/applied_programming_ii/10/notebooks
mkdir -p ~/applied_programming_ii/10/reports/figures
cd ~/applied_programming_ii/10
```

作成するファイルは次のとおりである．データは共通の`data`フォルダに保存する．

```text
applied_programming_ii/
├── data/
│   └── lynx_hare_pelts.csv
└── 10/
    ├── README.md
    ├── notebooks/
    │   └── lotka_volterra.ipynb
    └── reports/figures/
```

2. ページタイトル右上のダウンロードボタンからCSVを取得し，共通の`data`フォルダに保存せよ．
3. `notebooks`フォルダにPythonのNotebookを新規作成し，`lotka_volterra.ipynb`として保存せよ．以下のコードはこのNotebookで実行せよ．
4. `10`フォルダに`README.md`を作成し，次の解答欄を記入せよ．

```markdown
# 応用プログラミングII 第10回

- 氏名：
- 学籍番号：

## 演習1：相互作用の実装
1. （Notebookに関数を定義）
## 演習2：平衡点からの出発
1. （Notebookに比較図を出力）
2. 平衡点での変化：
## 演習3：捕食者の減少率の変更
1. （Notebookに比較図を出力）
## 課題1：初期個体数の変更
1. （Notebookに比較図を出力）
## 課題2：被食者の資源制約
1. （Notebookに関数と計算結果を記載）
2. （Notebookに比較図を出力）
3. 毛皮数と比較するために必要な情報：
```

5. 最初のコードセルにライブラリと保存先の設定をまとめて入力し，実行せよ．

ライブラリを読み込み，図の保存先を準備する．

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
```

````

## 復習と観測データの確認

- **連立系**：状態をリストで与え，右辺も同じ順番で変化率を返す．
- **観測モデル**：状態変数から，データと比較する量への換算を考える．

毛皮を取引した商社ハドソン湾会社の記録から，カンジキウサギとカナダオオヤマネコの年ごとの毛皮数を見る．出典はデータを配布するRパッケージの[説明資料](https://tsibbledata.tidyverts.org/reference/pelt.html)で確認できる．授業用CSVは千枚へ換算してある．

CSVを読み込む．

<!-- cell:read -->
```python
pelts = pd.read_csv(DATA_DIR / "lynx_hare_pelts.csv")
```

先頭の行・期間・欠損値を確認する．

<!-- cell:inspect -->
```python
print(pelts.head())
print("期間:", pelts["year"].min(), "〜", pelts["year"].max())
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
期間: 1845 〜 1935
year                   0
hare_pelts_thousand    0
lynx_pelts_thousand    0
```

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

**繰り返す増減と，二種類の山の時刻のずれ**に注目する．毛皮取引数は，生息する個体数に加えて捕獲の努力量や取引条件にも左右される．以下の数値実験では仮想の個体数と係数を使い，観測された変動の特徴を考える．個体数を毛皮数と比較するには，捕獲・取引の過程を表す観測モデルが必要になる．

## 相互作用の仮定と方程式

- **被食者**：捕食者がいなければ，現在の個体数に比例して増える．
- **捕食者**：被食者がいなければ，現在の個体数に比例して減る．
- **接触**：生息範囲と接触条件を一定とし，二種が十分に混ざっていると仮定する．被食者と捕食者の接触の頻度を，両者の個体数の積に比例させる．

これらを組み合わせた**Lotka–Volterraモデル**は，次の連立微分方程式である．

$$
\frac{dx}{dt}=ax-bxy,\qquad
\frac{dy}{dt}=-cy+dxy.
$$

- $t$ ：経過時間（年）．
- $x(t),y(t)$ ：被食者と捕食者の個体数（千個体）．
- $a,c>0$ ：被食者の自然増加率と捕食者の自然減少率（1/年）．
- $b,d>0$ ：捕食による被食者の減少と，捕食者の増加を表す係数（1/千個体/年）．

| 項 | 個体数の変化との対応 |
| --- | --- |
| $ax$ | 被食者の自然増加 |
| $-bxy$ | 接触による被食者の減少 |
| $-cy$ | 捕食者の自然減少 |
| $dxy$ | 接触による捕食者の増加 |

減少する被食者数と増加する捕食者数は同じ量ではないため，係数 $b,d$ を分ける．モデルの数学的な背景は[大学の講義資料](https://jmahaffy.sdsu.edu/courses/f17/math636/beamer/lotvol.pdf)も参照できる．

### 右辺の実装

第8回の2タンクと同じように，二つの変化率を返す．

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

````

````{visible-answer} 演習1の解答例

増加項と減少項を，方程式と同じ符号で書く．

<!-- cell:rhs -->
```python
def lotka_volterra_rhs(t, state, a, b, c, d):
    x, y = state
    dxdt = a * x - b * x * y
    dydt = -c * y + d * x * y
    return [dxdt, dydt]
```

````

## 時系列と相平面

### 計算条件と数値解

係数と初期条件を固定し，30年間の個体数を計算する．

既習の`solve_ivp`で，右辺・初期値・係数を指定する．

<!-- cell:simulate -->
```python
a, b, c, d = 0.6, 0.02, 0.9, 0.02
state0 = [40.0, 9.0]
t_eval = np.linspace(0.0, 30.0, 601)
sol = solve_ivp(lotka_volterra_rhs, (0.0, 30.0), state0,
                t_eval=t_eval, args=(a, b, c, d), rtol=1e-8, atol=1e-9)
x, y = sol.y
print("計算の成否:", sol.success)
print("個体数の最小値:", round(x.min(), 2), round(y.min(), 2))
```

<!-- output:simulate -->
```text
計算の成否: True
個体数の最小値: 17.24 8.87
```

### 平衡点と相平面の定義

- **平衡点**：右辺のすべての変化率が0となる状態．その状態を初期値にすると，解は一定のままとなる．
- **相平面**：二つの状態変数を横軸・縦軸に取った平面．時刻ごとの組 $(x(t),y(t))$ を順につないだ曲線を**軌道**という．

平衡点は $x(a-by)=0$ と $y(-c+dx)=0$ を同時に満たすため，

$$
(x,y)=(0,0),\qquad (x_*,y_*)=(c/d,a/b)
$$

となる．添字 $*$ は平衡点の座標を表す．正の個体数では， $y<a/b$ で被食者が増え， $x>c/d$ で捕食者が増える．この二つの条件を，時系列と軌道の変化に対応させる．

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
axes[1].set_xlabel("被食者 x [千個体]")
axes[1].set_ylabel("捕食者 y [千個体]")
for ax in axes:
    ax.grid(True)
    ax.legend()
fig.suptitle("時系列と相平面")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "base.png", dpi=150)
plt.show()
```

- **コードの補足**：`axes[1].plot(x, y)`は，同じ時刻の被食者数と捕食者数を組にして順につなぐ．黒丸は開始点，×は正の平衡点である．

![二種の時系列と相平面](figs/10/base.png)

````{note} 演習2：平衡点からの出発

1. 本文の計算で，初期条件を正の平衡点に変更せよ．結果を`x_eq, y_eq`に保存し，本文の時系列と相平面へ追加した<span style="color:red">比較図を出力せよ</span>．
2. 平衡点から出発したときの<span style="color:red">個体数の変化を1文で説明せよ</span>．

````

````{visible-answer} 演習2の解答例

本文の初期条件だけを平衡点の式に置き換える．

<!-- cell:ex2_calc -->
```{code-block} python
:emphasize-lines: 1
:class: code-focus

state0_eq = [c / d, a / b]
sol_eq = solve_ivp(lotka_volterra_rhs, (0.0, 30.0), state0_eq,
                   t_eval=t_eval, args=(a, b, c, d), rtol=1e-8, atol=1e-9)
x_eq, y_eq = sol_eq.y
```

本文の図に平衡点からの解を重ねる．

<!-- cell:ex2_plot -->
```python
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(t_eval, x, color="tab:blue", label="被食者")
axes[0].plot(t_eval, y, color="tab:orange", label="捕食者")
axes[0].plot(t_eval, x_eq, color="tab:blue", linestyle="--", label="被食者・平衡点")
axes[0].plot(t_eval, y_eq, color="tab:orange", linestyle="--", label="捕食者・平衡点")
axes[0].set_xlabel("経過時間 [年]")
axes[0].set_ylabel("個体数 [千個体]")
axes[1].plot(x, y, color="tab:blue", label="基準条件")
axes[1].plot(x_eq, y_eq, color="gray", linestyle="--", label="平衡点")
axes[1].plot(x[0], y[0], marker="o", linestyle="none", color="black", label="開始点")
axes[1].plot(c / d, a / b, marker="x", linestyle="none", color="tab:orange", label="正の平衡点")
axes[1].set_xlabel("被食者 x [千個体]")
axes[1].set_ylabel("捕食者 y [千個体]")
for ax in axes:
    ax.grid(True)
    ax.legend()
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

1. 本文の初期条件`state0`を使い，捕食者の自然減少率を0.6（1/年）に変更せよ．結果を`x_changed,y_changed`へ保存し，本文と重ねた<span style="color:red">時系列と相平面の比較図を出力せよ</span>．相平面には変更後の平衡点も表示せよ．

````

````{visible-answer} 演習3の解答例

係数の組のうち，捕食者の自然減少率だけを変更する．

<!-- cell:ex3_calc -->
```{code-block} python
:emphasize-lines: 1
:class: code-focus

c_changed = 0.6
sol_changed = solve_ivp(lotka_volterra_rhs, (0.0, 30.0), state0,
                        t_eval=t_eval, args=(a, b, c_changed, d), rtol=1e-8, atol=1e-9)
x_changed, y_changed = sol_changed.y
```

本文の図へ変更後の解と平衡点を追加する．

<!-- cell:ex3_plot -->
```python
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
    ax.legend()
fig.suptitle("捕食者の自然減少率の変更")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise3.png", dpi=150)
plt.show()
```

![係数の変更による軌道の変化](figs/10/exercise3.png)

平衡点の被食者数は45から30千個体へ変わる．係数の変更は，平衡点に加えて増減の時間的な変化にも影響する．

````

## まとめ

- **相互作用**：二種の積に比例する項が，それぞれの増減を結び付ける．
- **平衡点**：変化率がともに0となる状態と，その周囲を変動する解を区別する．
- **相平面**：時系列で別々に見える二種の変化を，一つの軌道として表せる．

## 課題

````{warning} 課題1：初期個体数の変更

1. 本文の係数を使い，初期個体数を被食者20千個体・捕食者40千個体に変更せよ．計算結果を`x_initial,y_initial`に保存し，本文と重ねた<span style="color:red">時系列・相平面の比較図を出力せよ</span>．

````

````{visible-answer} 課題1の解答例

本文の計算で，初期値のリストを変更する．

<!-- cell:hw1_calc -->
```{code-block} python
:emphasize-lines: 1
:class: code-focus

state0_initial = [20.0, 40.0]
sol_initial = solve_ivp(lotka_volterra_rhs, (0.0, 30.0), state0_initial,
                        t_eval=t_eval, args=(a, b, c, d), rtol=1e-8, atol=1e-9)
x_initial, y_initial = sol_initial.y
```

演習2と同じ重ね描きで比較する．

<!-- cell:hw1_plot -->
```python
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
    ax.legend()
fig.suptitle("初期個体数の変更")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework1.png", dpi=150)
plt.show()
```

![初期個体数を変更した解](figs/10/homework1.png)

````

### 課題2の準備：資源制約の追加

第4回のLogistic項を被食者に追加すると，

$$
x'=ax(1-x/K)-bxy,\qquad y'=-cy+dxy
$$

となる． $K>0$ は被食者の環境収容力（千個体）である．ここでは $K=100$ を与え，他の条件を本文と同じにする．

````{warning} 課題2：被食者の資源制約

1. 本文の右辺をコピーし，関数名を`logistic_predator_rhs`，引数を`(t, state, a, b, c, d, K)`として，被食者の式を変更せよ．同じ初期値で数値計算し，<span style="color:red">関数と計算結果をNotebookに記載せよ</span>．結果は`x_limited,y_limited`とせよ．
2. 本文の描画を使い，<span style="color:red">基本モデルと資源制約を加えたモデルの比較図を出力せよ</span>．
3. このモデルを毛皮取引数と比較するために，<span style="color:red">個体数と毛皮数の関係について必要な情報を一つ述べよ</span>．

````

````{visible-answer} 課題2の解答例

被食者の自然増加項をLogistic型へ変更し，追加係数を渡す．

<!-- cell:hw2_calc -->
```{code-block} python
:emphasize-lines: 3,8
:class: code-focus

def logistic_predator_rhs(t, state, a, b, c, d, K):
    x, y = state
    dxdt = a * x * (1 - x / K) - b * x * y
    dydt = -c * y + d * x * y
    return [dxdt, dydt]


K = 100.0
sol_limited = solve_ivp(logistic_predator_rhs, (0.0, 30.0), state0,
                        t_eval=t_eval, args=(a, b, c, d, K), rtol=1e-8, atol=1e-9)
x_limited, y_limited = sol_limited.y
```

本文と同じ二つの表示で，軌道の変化を比較する．

<!-- cell:hw2_plot -->
```python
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
axes[1].set_xlabel("被食者 x [千個体]")
axes[1].set_ylabel("捕食者 y [千個体]")
for ax in axes:
    ax.grid(True)
    ax.legend()
fig.suptitle("被食者への資源制約の追加")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework2.png", dpi=150)
plt.show()
```

![資源制約を追加した場合](figs/10/homework2.png)

**3．必要な情報**：各年の捕獲努力量や捕獲率が必要である．同じ個体数でも捕獲の程度が変われば，取引される毛皮数は変わり得る．

````

### 提出先・期限

- 提出場所：WebClass「第10回課題」．
- 提出物：`README.md`とNotebookファイル`lotka_volterra.ipynb`．
- 提出期限：2026年12月12日(土)23:59．

## 自主学習用の発展課題

### 正の解に沿って一定となる量

基本モデルの正の解について，基準量 $x_{\mathrm{ref}}=y_{\mathrm{ref}}=1$ 千個体を置き，

$$
H(x,y)=dx-c\log(x/x_{\mathrm{ref}})+by-a\log(y/y_{\mathrm{ref}})
$$

を考える．対数は自然対数であり，その引数は無次元である．**保存量**は，解に沿って時間が進んでも値が変わらない量をいう．

````{note} 発展課題：保存量と数値計算

1. 連鎖律と基本モデルの方程式から，<span style="color:red">$dH(x(t),y(t))/dt=0$ を証明せよ</span>．
2. 本文の`x,y`から保存量を計算し，<span style="color:red">初期値との差の時系列を出力せよ</span>．

````

````{visible-answer} 発展課題の解答例

**1．主張**：正の解に沿って $H$ は一定である．

**証明・ステップ1：連鎖律**

$$
\frac{dH}{dt}=(d-c/x)x'+(b-a/y)y'.
$$

**証明・ステップ2：方程式の代入**

$$
\frac{dH}{dt}=(dx-c)(a-by)+(by-a)(-c+dx)=0.
$$

**初期条件の確認**：したがって $H(x(t),y(t))=H(x(0),y(0))$ となる．対数を使うため， $x,y>0$ の範囲で主張している．数値計算では近似誤差により小さな差が生じる．

基準量を与え，本文の解から保存量を計算する．

<!-- cell:advanced_calc -->
```python
x_ref, y_ref = 1.0, 1.0
H = d * x - c * np.log(x / x_ref) + b * y - a * np.log(y / y_ref)
H_error = H - H[0]
print(f"保存量の最大のずれ: {np.max(np.abs(H_error)):.2e} 1/年")
```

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
