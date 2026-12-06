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
- **第9回**：観測した変動を正弦・余弦関数で表して係数を推定し，周期関数を入力とする微分方程式の応答も計算した．
- **第10回**：被食者と捕食者の増減を結び付け，**二つの個体群の相互作用から周期的な変動が生じる仕組み**を調べる．

### 到達目標

今回は**周期関数への当てはめから，周期変動を生む仕組みのモデル化へ進む**．二つの個体群の相互作用を微分方程式で表し，その解に振動が現れる過程を相平面から読む．

- **立式**：増加・減少と接触による項から連立微分方程式を構成し，周期関数への当てはめとの違いを説明できる．
- **相平面の解析**：ベクトル場とヌルクラインから，状態が進む方向と増減の切替を説明できる．
- **平衡点と安定性**：平衡点を求め，近くにとどまることと，平衡点へ収束することを区別できる．
- **可視化**：時系列・軌道・保存量の等高線を対応させ，初期値や係数を変えた結果を比較できる．

<!--
105分の目安：準備・データの確認10分，仮定・立式と演習1に20分，力学系・ベクトル場・ヌルクラインと演習2に30分，軌道・安定性と演習3に20分，係数の比較と演習4に10分，まとめ・課題説明5分，操作・質問の予備10分．線形化の補足と発展課題は，時間が余った場合または自主学習で扱う．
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

## 演習2：ヌルクライン上の変化
1. （Notebookに二つの変化率を出力）
2. 平衡点かどうかとその根拠：

## 演習3：平衡点からの出発
1. （Notebookに比較図を出力）
2. 平衡点での変化：

## 演習4：捕食者の減少率の変更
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

**繰り返す増減と，二種類の山の時刻のずれ**に注目する．こうした変動は，第9回のように周期関数を当てはめて表すことも考えられる．今回は，**なぜ増減を繰り返すのか**を二種の相互作用から考える．

| 観点 | 第9回の周期関数による当てはめ | 第10回の相互作用モデル |
| --- | --- | --- |
| 式で表す関係 | 時刻と観測量の関係 | 現在の個体数と，二種それぞれの変化率の関係 |
| 周期の扱い | 年周期を設定し，正弦・余弦関数の係数を推定する | 増加・減少・接触の係数と初期個体数を与え，解に現れる山の間隔を調べる |
| 調べること | 観測した波形をどの程度再現できるか | どの相互作用で増減が切り替わり，振動が生じるか |

毛皮取引数には，生息する個体数に加えて，捕獲にかけた人手や時間，取引条件が影響する．以下では仮想の個体数と係数を与え，繰り返す増減と山の時刻のずれが生じる仕組みを数値実験で調べる．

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
\dfrac{dx}{dt}&=ax-bxy,\\
\dfrac{dy}{dt}&=-cy+dxy.
\end{aligned}
$$

- $t$ ：経過時間（年）．
- $x(t)$ ：被食者の個体数（千体）．
- $y(t)$ ：捕食者の個体数（千体）．
- $a>0$ ：被食者の自然増加率（1/年）．
- $c>0$ ：捕食者の自然減少率（1/年）．
- $b,d>0$ ：接触に伴う被食者の減少と捕食者の増加を，それぞれ決める係数（1／千体／年）．

| 項 | 個体数の変化との対応 |
| --- | --- |
| $ax$ | 第3回の指数成長と同じ，現在の被食者数に比例する増加 |
| $-bxy$ | 捕食者との接触による，被食者の減少 |
| $-cy$ | 第2回の指数減衰と同じ，現在の捕食者数に比例する減少 |
| $dxy$ | 餌を得ることによる，捕食者の増加 |

この式が直接定めるのは，現在の個体数に応じた変化率である．**周期を式に与えず，相互作用による増減を積み重ねて時系列を得る**．第9回の周期入力が時刻に応じて変化したのに対し，ここでは二種の個体数が互いの増減を変える．

**捕食による被食者の減少と，捕食者の繁殖による増加を別々の係数で表す**．そのため，接触の頻度に同じ積 $xy$ を使っても，係数 $b,d$ は分ける．背景は[サンディエゴ州立大学の講義資料](https://jmahaffy.sdsu.edu/courses/f17/math636/beamer/lotvol.pdf)も参照できる．

### 計算条件と右辺の実装

仮想の条件として，初期個体数を被食者40[千体]・捕食者9[千体]とし，30年間の変化を計算する．出力する時刻を0〜30年の601点に設定する．

係数・初期値・出力時刻を準備する．

<!-- cell:conditions -->
```python
a, b, c, d = 0.6, 0.02, 0.9, 0.02
state0 = [40.0, 9.0]  # 被食者・捕食者の初期個体数 [千体]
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

````{visible-answer} 演習1の解答例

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

## 力学系と相平面

### 計算結果の確認

計算の成否，解の配列の形，二種の個体数の最小値を確認する．

<!-- cell:simulate_report -->
```python
print("計算の成否:", sol.success)
print("解の配列の形:", sol.y.shape)
print(f"被食者の最小個体数: {x.min():.2f} [千体]")
print(f"捕食者の最小個体数: {y.min():.2f} [千体]")
```

<!-- output:simulate_report -->
```text
計算の成否: True
解の配列の形: (2, 601)
被食者の最小個体数: 17.24 [千体]
捕食者の最小個体数: 8.87 [千体]
```

二つの状態変数について，601時点の値が得られる．以下では，**同じ計算結果を時刻ごとの増減と二種の個体数の組の両方から読む**．

### 状態空間と自律系

- **力学系**：状態と，その時間発展を定める規則からなる数学的な系．今回は微分方程式によって時間発展を定める．
- **状態**：ある時刻の系を表す変数の組．今回は $(x(t),y(t))$ が，被食者と捕食者の個体数を表す．
- **状態空間**：状態が取り得る値の集合．個体数を扱うため，今回は $x\geq0,y\geq0$ の領域を考える．
- **相平面**：二つの状態変数を座標に取った平面．今回は横軸を被食者数 $x$ ，縦軸を捕食者数 $y$ とする．
- **軌道**：相平面上で，解が描く曲線．時刻ごとの状態 $(x(t),y(t))$ を順につないで得られる．

本文の右辺を $F_1(x,y)=ax-bxy$ ， $F_2(x,y)=-cy+dxy$ と書くと，

$$
\dfrac{dx}{dt}=F_1(x,y),\qquad \dfrac{dy}{dt}=F_2(x,y)
$$

となる．

- **自律系**：微分方程式の右辺の式に時刻 $t$ が直接現れず，状態だけで変化率が決まる系．今回のモデルでは，同じ $(x,y)$ なら，いつでも同じ変化率になる．
- **非自律系**：右辺の式に時刻 $t$ が直接現れる系．第9回の周期入力では，同じ状態の値でも，入力の周期のどの時刻にあるかで変化率が変わった．

**自律系では，相平面上の各点に進む方向を対応させられる**．一つの解の計算に加えて，その周囲の状態からどちらへ進むかも考える．

### ベクトル場と軌道の接線

各状態 $(x,y)$ に，二つの変化率を成分とするベクトル

$$
\boldsymbol{F}(x,y)=\bigl(F_1(x,y),F_2(x,y)\bigr)
$$

を対応させたものを**ベクトル場**という．成分の単位はともに千体/年である．

- **ベクトルの横成分**： $F_1(x,y)>0$ なら右， $F_1(x,y)<0$ なら左へ進む．
- **ベクトルの縦成分**： $F_2(x,y)>0$ なら上， $F_2(x,y)<0$ なら下へ進む．
- **軌道との関係**：解の速度ベクトルは $\boldsymbol{F}(x(t),y(t))$ なので，平衡点以外ではベクトル場の矢印が軌道の接線方向を示す．

第2回のEuler法と同じく，短い時間 $h>0$ に対する変化は

$$
\begin{aligned}
x(t+h)&\approx x(t)+h F_1(x(t),y(t)),\\
y(t+h)&\approx y(t)+h F_2(x(t),y(t))
\end{aligned}
$$

で近似できる． $h$ の単位は年である．**矢印はその点からの局所的な変化を表し，解は移動先のベクトル場に従って向きを変える**．

例えば状態 $(60,20)$ での二つの変化率を，演習1の右辺の関数で計算する．

<!-- cell:point_velocity -->
```python
state_check = [60.0, 20.0]
dx_check, dy_check = lotka_volterra_rhs(0.0, state_check, a, b, c, d)
print(f"被食者の変化率: {dx_check:.1f} [千体/年]")
print(f"捕食者の変化率: {dy_check:.1f} [千体/年]")
```

<!-- output:point_velocity -->
```text
被食者の変化率: 12.0 [千体/年]
捕食者の変化率: 6.0 [千体/年]
```

両成分が正なので，この点からは右上へ進む． $h=0.05$ 年なら，Euler法による次の状態は $(60.6,20.3)$ となる．

### 平衡点とヌルクライン

- **平衡点**：右辺のすべての変化率が0となる状態．その状態を初期値にすると，解は一定のままとなる．
- **ヌルクライン**（nullcline）：一つの状態変数の変化率が0となる点の集合．今回は $\dfrac{dx}{dt}=0$ のヌルクラインと $\dfrac{dy}{dt}=0$ のヌルクラインを考える．

方程式を因数分解すると，

$$
\dfrac{dx}{dt}=x(a-by),\qquad \dfrac{dy}{dt}=y(-c+dx)
$$

なので，ヌルクラインは次の直線になる．

| 変化率 | ヌルクライン | その上での運動 |
| --- | --- | --- |
| $\dfrac{dx}{dt}=0$ | $x=0$ または $y=a/b$ | 横方向の変化率が0 |
| $\dfrac{dy}{dt}=0$ | $y=0$ または $x=c/d$ | 縦方向の変化率が0 |

**二種類のヌルクラインの交点が平衡点になる**．両方の変化率を0と置くと，

$$
(x,y)=(0,0),\qquad (x_*,y_*)=\left(\frac{c}{d},\frac{a}{b}\right)
$$

を得る．添字 $*$ は正の平衡点の座標を表し，本文の係数では $(x_*,y_*)=(45,30)$ である．

正の個体数の領域では，二本の直線 $x=45$ と $y=30$ によって，進む方向が四つに分かれる．

| 領域 | 被食者の変化 $\dfrac{dx}{dt}$ | 捕食者の変化 $\dfrac{dy}{dt}$ | 進む方向 |
| --- | --- | --- | --- |
| $x>45,y<30$ | 正 | 正 | 右上 ↗ |
| $x>45,y>30$ | 負 | 正 | 左上 ↖ |
| $x<45,y>30$ | 負 | 負 | 左下 ↙ |
| $x<45,y<30$ | 正 | 負 | 右下 ↘ |

例えば $y=30$ 上では被食者の変化率が0になり， $x\ne45$ なら軌道は縦方向へ進む． $x=45$ 上では捕食者の変化率が0になり， $y\ne30$ なら軌道は横方向へ進む．**一方の変化率が0でも，もう一方が変化すれば状態は動く**．

### ベクトル場と軌道の重ね描き

複数の状態で右辺を計算し，矢印を相平面に並べる．矢印の変位は $h\boldsymbol{F}$ とし，すべての点で同じ $h=0.05$ 年を使う．長さにも，その点での変化の速さが反映される．

被食者数と捕食者数の格子を作り，各点で二つの変化率を求める．

<!-- cell:field_grid -->
```python
x_grid = np.linspace(0.0, 100.0, 11)
y_grid = np.linspace(0.0, 80.0, 9)
X_grid, Y_grid = np.meshgrid(x_grid, y_grid)
DX, DY = lotka_volterra_rhs(0.0, [X_grid, Y_grid], a, b, c, d)
h_arrow = 0.05
```

- **コードの補足**：`X_grid, Y_grid`は格子点の座標の配列である．右辺の関数に配列を渡すと，各格子点の変化率をまとめて計算できる．

矢印・ヌルクライン・本文の数値解を一つの図に重ねる．

`ax.quiver`は，指定した各点からベクトルを矢印として描く．ここでは，各点の変化率に短い時間`h_arrow`を掛け，横・縦方向の変位を矢印で示す．

<!-- cell:field_plot -->
```python
fig, ax = plt.subplots(figsize=(8, 6))
ax.quiver(X_grid, Y_grid, h_arrow * DX, h_arrow * DY,
          angles="xy", scale_units="xy", scale=1, color="gray", width=0.003)
ax.axhline(a / b, color="tab:orange", linestyle="--", label="被食者のヌルクライン y=a/b")
ax.axvline(c / d, color="tab:orange", linestyle=":", label="捕食者のヌルクライン x=c/d")
ax.plot(x, y, color="tab:blue", label="本文の軌道")
ax.plot(x[0], y[0], marker="o", linestyle="none", color="black", label="開始点")
ax.plot(c / d, a / b, marker="x", linestyle="none", color="tab:orange", markersize=9, label="正の平衡点")
ax.set_xlim(0, 100)
ax.set_ylim(0, 80)
ax.set_aspect("equal", adjustable="box")
ax.set_xlabel("被食者 x [千体]")
ax.set_ylabel("捕食者 y [千体]")
ax.set_title("ベクトル場・ヌルクラインと解の軌道")
ax.grid(True, alpha=0.3)
ax.legend(loc="upper right", fontsize=8)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "vector_field.png", dpi=150)
plt.show()
```

````{dropdown} コードの補足：ベクトル場の描画

- `quiver(X_grid, Y_grid, U, V)`：各格子点から，横方向の成分`U`と縦方向の成分`V`を持つ矢印を描く．ここでは`U=h_arrow * DX`，`V=h_arrow * DY`である．
- `angles="xy"`：矢印の方向を，横軸と縦軸の座標に従って描く．
- `scale_units="xy", scale=1`：渡した変位の成分を，座標軸と同じ単位で表す．仕様は[Matplotlibの公式資料](https://matplotlib.org/stable/api/_as_gen/matplotlib.axes.Axes.quiver.html)も参照できる．
- `set_aspect("equal")`：両軸の1[千体]を，同じ表示上の長さにする．`adjustable="box"`で，表示範囲を保ちながら描画領域の縦横比を調整する．
````

![ベクトル場とヌルクライン](figs/10/vector_field.png)

軌道は各点の矢印に接する向きへ進み，正の平衡点の周囲を反時計回りに回る．ヌルクラインを横切るたびに，一方の個体群が増加から減少へ，または減少から増加へ切り替わる．

````{note} 演習2：ヌルクライン上の変化

1. 本文の一点での変化率を求めるコードをコピーし，状態を $(45,50)$ に変更せよ．変数名は`state_check`，`dx_check, dy_check`を使い，<span style="color:red">二つの変化率をNotebookに出力せよ</span>．
2. 設問1の点が平衡点かどうかを，変化率と進む方向に基づいて<span style="color:red">1文で説明せよ</span>．
````

````{visible-answer} 演習2の解答例

**1．変化率の計算**

本文の状態だけを変更して，同じ右辺の関数を呼び出す．

<!-- cell:ex2_velocity -->
```{code-block} python
:linenos:
:emphasize-lines: 1
:class: code-focus

state_check = [45.0, 50.0]
dx_check, dy_check = lotka_volterra_rhs(0.0, state_check, a, b, c, d)
print(f"被食者の変化率: {dx_check:.1f} [千体/年]")
print(f"捕食者の変化率: {dy_check:.1f} [千体/年]")
```

<!-- output:ex2_velocity -->
```text
被食者の変化率: -18.0 [千体/年]
捕食者の変化率: 0.0 [千体/年]
```

**2．平衡点かどうか**：捕食者数の変化率は0だが，被食者数が減少して左へ進むため，この点は平衡点ではない．
````

### 時系列と軌道の対応

| 表示 | 図の一点が表すもの | 読み取る内容 |
| --- | --- | --- |
| 被食者の時系列 | $(t,x(t))$ | 被食者の増減と山の時刻 |
| 捕食者の時系列 | $(t,y(t))$ | 捕食者の増減と山の時刻 |
| 相平面の軌道 | $(x(t),y(t))$ | 同じ時刻の二種の組と，状態の変化する順序 |

時系列の二曲線が交わる時刻では $x(t)=y(t)$ である．平衡点は $\dfrac{dx}{dt}=\dfrac{dy}{dt}=0$ で定まるため，二種の個体数が等しくなることとは区別する．

左に二種の時系列，右に同じ解の相平面を描く．

<!-- cell:base_plot -->
```python
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(t_eval, x, color="tab:blue", label="被食者")
axes[0].plot(t_eval, y, color="tab:orange", label="捕食者")
axes[0].set_xlabel("経過時間 [年]")
axes[0].set_ylabel("個体数 [千体]")
axes[1].plot(x, y, color="tab:blue", label="基準条件")
axes[1].plot(x[0], y[0], marker="o", linestyle="none", color="black", label="開始点")
axes[1].plot(c / d, a / b, marker="x", linestyle="none", color="tab:orange", label="正の平衡点")
axes[1].axvline(c / d, color="gray", linestyle=":", linewidth=0.8)
axes[1].axhline(a / b, color="gray", linestyle=":", linewidth=0.8)
axes[1].annotate("", xy=(x[20], y[20]), xytext=(x[10], y[10]),
                 arrowprops={"arrowstyle": "->", "color": "tab:blue", "mutation_scale": 14})
axes[1].set_xlabel("被食者 x [千体]")
axes[1].set_ylabel("捕食者 y [千体]")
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
- **捕食者の増加への切替**：被食者が45[千体]を超えると，餌を得ることによる増加が自然減少を上回り，捕食者も増加する．
- **被食者の減少への切替**：捕食者が30[千体]を超えると，捕食による減少が自然増加を上回り，被食者が減少する．
- **次の増加への移行**：被食者が45[千体]を下回ると捕食者が減少し，その後に捕食者が30[千体]を下回ると，被食者が再び増加する．

この増減の切替が繰り返されることで，時系列には振動が，相平面には周回する軌道が現れる．**周期や二種の山の時刻のずれは，相互作用の係数と初期個体数から得られた計算結果である**．

### 解の一意性と軌道の性質

第2回の解の一意性は，連立系にも拡張できる．この性質を相平面の図に対応させる．今回の右辺は多項式なので局所Lipschitz連続であり，各初期状態からの解は，存在する区間で一意に定まる．

- **異なる軌道の交差**：同じ自律系で解が一意なら，異なる軌道が交差したり，一点から枝分かれしたりすることはない．同じ状態に達した解は，時刻の原点を合わせれば同じ解になる．
- **同じ軌道の再訪**：ある時間後に同じ状態へ戻ると，その後も同じ運動を繰り返す．ある $T>0$ について $(x(t+T),y(t+T))=(x(t),y(t))$ となる定数でない解を**周期解**，その軌道を**周期軌道**または**閉軌道**という．最小の正の $T$ を周期という．
- **座標軸上の運動**： $x=0$ なら $\dfrac{dx}{dt}=0$ であり，被食者数は0のままになる． $y=0$ なら捕食者数が0のままになる．このように，その集合から出発した解が，解の定義されるすべての時刻で同じ集合にとどまるとき，その集合を**不変集合**という．

初期値が正の解は，存在する有限の時刻では正のままになる．例えば被食者については， $y(t)$ を一つの解の成分として固定すると，

$$
x(t)=x(0)\exp\left(\int_0^t(a-by(s))\,ds\right)>0
$$

となる． $s$ は積分の変数である．捕食者についても同様に，

$$
y(t)=y(0)\exp\left(\int_0^t(-c+dx(s))\,ds\right)>0.
$$

**正の初期値からの軌道は，個体数が正の領域内で動く**．数値解でも，この性質が保たれているかを確認する．

````{note} 演習3：平衡点からの出発

1. 本文の`solve_ivp`による計算を使い，初期条件を正の平衡点に変更せよ．結果を`x_eq, y_eq`に保存し，本文の描画に重ねた<span style="color:red">時系列と相平面の比較図をNotebookに出力せよ</span>．相平面では，平衡点からの解を点で表示せよ．
2. 二つの変化率に基づき，平衡点から出発したときの<span style="color:red">個体数の変化を1文で説明せよ</span>．

````

````{visible-answer} 演習3の解答例

本文の初期条件だけを平衡点の式に置き換える．

<!-- cell:ex3_calc -->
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

<!-- cell:ex3_plot -->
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
axes[0].set_ylabel("個体数 [千体]")
axes[1].plot(x, y, color="tab:blue", label="基準条件")
axes[1].plot(x_eq[0], y_eq[0], marker="o", linestyle="none", color="gray", label="平衡点からの解")
axes[1].plot(x[0], y[0], marker="o", linestyle="none", color="black", label="開始点")
axes[1].plot(c / d, a / b, marker="x", linestyle="none", color="tab:orange", label="正の平衡点")
axes[1].set_xlabel("被食者 x [千体]")
axes[1].set_ylabel("捕食者 y [千体]")
for ax in axes:
    ax.grid(True)
    ax.legend(loc="upper right")
fig.suptitle("初期条件による解の違い")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise3.png", dpi=150)
plt.show()
```

![平衡点と変動する解の比較](figs/10/exercise3.png)

**2．変化**：両方の変化率が0なので，被食者45[千体]，捕食者30[千体]のまま一定となる．

````

(lv-stability)=
### 平衡点の安定性

**平衡点から出発すれば動かないこと**と，**平衡点の近くから出発した解の振る舞い**を区別する．後者を調べるのが安定性の解析である．

正の平衡点からの距離を

$$
\rho(t)=\sqrt{(x(t)-x_*)^2+(y(t)-y_*)^2}
$$

とする． $\rho$ の単位は千体である．距離がある正の値 $\varepsilon$ より小さい領域 $\rho<\varepsilon$ を，平衡点の**近傍**として使う．状態空間内の初期状態について，次のように定義する．

- **安定**：任意の距離 $\varepsilon>0$ に対して，ある $\delta>0$ が存在し，初期状態が $\rho(0)<\delta$ を満たせば，以後のすべての時刻 $t\geq0$ で $\rho(t)<\varepsilon$ となること．初期状態を十分近くに取ることで，解を指定した近さにとどめられる．
- **漸近安定**：安定であり，さらに，ある $\delta_0>0$ に対して $\rho(0)<\delta_0$ から出発したすべての解が $\rho(t)\to0$ （ $t\to\infty$ ）を満たすこと．近くにとどまり，時間とともに平衡点へ収束する．
- **不安定**：安定の条件を満たさないこと．初期状態をどれだけ近くに制限しても，ある一定の近傍の外へ出る解がある．

第4回のLogisticモデルでは， $r,K>0$ のとき，正の初期値からの解は平衡点 $K$ へ収束した．今回の二変数のモデルでも，まず平衡点の近くからの解を計算してみる．

正の平衡点から，被食者だけを3[千体]増やした初期状態を準備する．

<!-- cell:near_conditions -->
```python
x_star, y_star = c / d, a / b
state0_near = [x_star + 3.0, y_star]
```

本文と同じ右辺・係数・計算区間で，平衡点近傍の数値解を求める．

<!-- cell:near_calc -->
```python
sol_near = solve_ivp(
    lotka_volterra_rhs, (0.0, 30.0), state0_near,
    t_eval=t_eval, args=(a, b, c, d), rtol=1e-8, atol=1e-9,
)
x_near, y_near = sol_near.y
```

平衡点からの**偏差**を，平衡点の値を引いた差として求める．

<!-- cell:near_deviation -->
```python
delta_x = x_near - x_star
delta_y = y_near - y_star
```

偏差の時系列を左，相平面上の軌道を右に描く．右の図では原点が正の平衡点に対応する．

<!-- cell:near_plot -->
```python
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(t_eval, delta_x, color="tab:blue", label="被食者の偏差")
axes[0].plot(t_eval, delta_y, color="tab:orange", label="捕食者の偏差")
axes[0].axhline(0, color="gray", linewidth=0.8)
axes[0].set_xlabel("経過時間 [年]")
axes[0].set_ylabel("平衡点からの偏差 [千体]")
axes[1].plot(delta_x, delta_y, color="tab:blue", label="平衡点近傍の軌道")
axes[1].plot(delta_x[0], delta_y[0], marker="o", linestyle="none", color="black", label="開始点")
axes[1].plot(0, 0, marker="x", linestyle="none", color="tab:orange", label="正の平衡点")
axes[1].set_xlabel("被食者の偏差 [千体]")
axes[1].set_ylabel("捕食者の偏差 [千体]")
for ax in axes:
    ax.grid(True)
    ax.legend(loc="upper right", fontsize=8)
fig.suptitle("平衡点の近くから出発した解")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "near_equilibrium.png", dpi=150)
plt.show()
```

![平衡点近傍の時系列と軌道](figs/10/near_equilibrium.png)

この30年間では，偏差が振動し，ほぼ同じ曲線を周回する様子を確認できる．安定性の定義はすべての未来の時刻を対象にするため，その数学的な判断には方程式の性質も使う．

今回の正の平衡点は，十分近くの平衡点以外の軌道が閉軌道になる**中心**である．近くの解は平衡点の周囲を回り続けるので，この平衡点は**安定だが漸近安定ではない**．[発展課題1](#lv-first-integral)では保存量を使い，閉軌道と安定性の根拠を調べる．

一方，原点 $(0,0)$ は不安定である．捕食者が0なら，被食者は $x(t)=x(0)e^{at}$ と増えるため，初期個体数をどれだけ小さくしても，やがて原点の一定の近傍の外へ出る．

### 係数と平衡点の関係

捕食者の自然減少率 $c$ を変えると，被食者の平衡点 $x_*=c/d$ が変わる．それに伴う軌道全体の変化を数値計算で確認する．

````{note} 演習4：捕食者の減少率の変更

1. 初期条件`state0`と係数 $a,b,d$ を固定し，被食者が30[千体]を超えると捕食者が増加するように，自然減少率を設定せよ．変更後の係数を`c_changed`とし，本文の`solve_ivp`で計算した結果を`x_changed, y_changed`へ保存せよ．本文の描画に変更後の解と平衡点を追加した<span style="color:red">時系列と相平面の比較図をNotebookに出力せよ</span>．

````

````{visible-answer} 演習4の解答例

捕食者の増加条件は $x>c/d$ なので， $c_{\mathrm{changed}}/d=30$ となる係数を求める． $c_{\mathrm{changed}}$ は変更後の自然減少率であり，コードでは`c_changed`に対応する．

<!-- cell:ex4_calc -->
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

<!-- cell:ex4_plot -->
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
axes[0].set_ylabel("個体数 [千体]")
axes[1].plot(x, y, color="tab:blue", label="基準条件")
axes[1].plot(x_changed, y_changed, color="gray", linestyle="--", label="変更後")
axes[1].plot(x[0], y[0], marker="o", linestyle="none", color="black", label="開始点")
axes[1].plot(c / d, a / b, marker="x", linestyle="none", color="tab:orange", label="正の平衡点")
axes[1].set_xlabel("被食者 x [千体]")
axes[1].set_ylabel("捕食者 y [千体]")
axes[1].plot(c_changed / d, a / b, marker="s", linestyle="none", color="tab:orange", label="変更後の平衡点")
for ax in axes:
    ax.grid(True)
    ax.legend(loc="upper right")
fig.suptitle("捕食者の自然減少率の変更")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise4.png", dpi=150)
plt.show()
```

![係数の変更による軌道の変化](figs/10/exercise4.png)

被食者の平衡点 $x_*=c/d$ は45[千体]から30[千体]へ変わり，捕食者の平衡点 $y_*=a/b=30$ は共通である．捕食者の自然減少率が下がるため，捕食者が増加に転じるのに必要な被食者数も小さくなる．

````

## まとめ

- **周期変動の仕組み**：二種の相互作用と増減の切替から周期変動を説明する．周期や波形は，相互作用の係数と初期個体数から定まる解の性質として調べる．
- **相平面による説明**：ベクトル場とヌルクラインから増減の切替を読み，閉軌道の周回と時系列の繰り返しを対応させる．
- **安定性**：近くにとどまる安定性と，平衡点へ収束する漸近安定性を区別する．基本モデルの正の平衡点は中心であり，周囲の解は閉軌道を回り続ける．

## 課題

````{warning} 課題1：初期個体数の変更

1. 本文の係数と計算期間を固定し，初期個体数を被食者20[千体]・捕食者40[千体]に変更せよ．初期値を`state0_initial`，計算結果を`x_initial, y_initial`に保存し，本文の描画に変更後の解を追加した<span style="color:red">時系列と相平面の比較図をNotebookに出力せよ</span>．

````

````{visible-answer} 課題1の解答例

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
axes[0].set_ylabel("個体数 [千体]")
axes[1].plot(x, y, color="tab:blue", label="基準条件")
axes[1].plot(x_initial, y_initial, color="gray", linestyle="--", label="変更後")
axes[1].plot(x[0], y[0], marker="o", linestyle="none", color="black", label="開始点")
axes[1].plot(c / d, a / b, marker="x", linestyle="none", color="tab:orange", label="正の平衡点")
axes[1].set_xlabel("被食者 x [千体]")
axes[1].set_ylabel("捕食者 y [千体]")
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
\dfrac{dx}{dt}&=ax\left(1-\frac{x}{K}\right)-bxy,\\
\dfrac{dy}{dt}&=-cy+dxy
\end{aligned}
$$

となる． $K>0$ は被食者の環境収容力（千体）であり，他の記号は本文と同じ量を表す．ここでは $K=100$ を与え，初期条件と他の係数を本文と同じにする．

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

````{visible-answer} 課題2の解答例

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

環境収容力を100[千体]に設定する．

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
axes[0].set_ylabel("個体数 [千体]")
axes[1].plot(x, y, color="tab:blue", label="基準条件")
axes[1].plot(x_limited, y_limited, color="gray", linestyle="--", label="変更後")
axes[1].plot(x[0], y[0], marker="o", linestyle="none", color="black", label="開始点")
axes[1].plot(c / d, a / b, marker="x", linestyle="none", color="tab:orange", label="基本モデルの平衡点")
axes[1].plot(c / d, (a / b) * (1 - c / (d * K)), marker="s", linestyle="none", color="tab:orange", label="資源制約ありの平衡点")
axes[1].set_xlabel("被食者 x [千体]")
axes[1].set_ylabel("捕食者 y [千体]")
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

## 補足：平衡点近傍の線形化

### 偏差による方程式の表現

**線形化**は，平衡点の近くで，微分方程式を偏差の一次の項によって近似することである．正の平衡点からの偏差を

$$
\xi=x-x_*,\qquad \eta=y-y_*
$$

と置く． $\xi,\eta$ の単位は千体であり，本文の`delta_x, delta_y`に対応する．

$x=x_*+\xi$ ， $y=y_*+\eta$ を元の方程式へ代入し， $a-by_*=0$ ， $-c+dx_*=0$ を使うと，

$$
\begin{aligned}
\dfrac{d\xi}{dt}&=-b x_*\eta-b\xi\eta,\\
\dfrac{d\eta}{dt}&=d y_*\xi+d\xi\eta.
\end{aligned}
$$

例えば $\xi,\eta$ を両方とも半分にすると，一次の項は半分になり，積 $\xi\eta$ は4分の1になる．**偏差が小さいときは，積の項が一次の項より速く小さくなる**ことを使う．

### 線形近似と振動周期

偏差の積を含む項を省いた近似式は，

$$
\dfrac{d\xi}{dt}\approx-\frac{bc}{d}\eta,\qquad
\dfrac{d\eta}{dt}\approx\frac{ad}{b}\xi
$$

となる．線形近似の解を $u(t),v(t)$ （千体）と書くと，それらは次の連立方程式を満たす．

$$
\dfrac{du}{dt}=-\frac{bc}{d}v,\qquad \dfrac{dv}{dt}=\frac{ad}{b}u.
$$

**単振動**は，一定の角周波数で正弦・余弦の形に変化する運動である． $\omega>0$ を角周波数（ラジアン/年）とすると，

$$
\dfrac{d^2u}{dt^2}+\omega^2u=0
$$

の一般解は $u(t)=A_0\cos(\omega t)+B_0\sin(\omega t)$ であり，周期は $2\pi/\omega$ となる． $A_0,B_0$ は初期条件で定まる定数で，単位は千体である．

ここで現れる正弦・余弦関数は，相互作用を表す微分方程式を線形化して得られる解の形である．

今回の線形近似では $\omega=\sqrt{ac}$ となるため，平衡点近傍の周期を

$$
T_0=\frac{2\pi}{\sqrt{ac}}
$$

と見積もれる． $T_0$ の単位は年である．導出は[発展課題2](#lv-linear-period)で扱う．

本文の係数から周期の近似値を求める．

<!-- cell:linear_period -->
```python
period_linear = 2 * np.pi / np.sqrt(a * c)
print(f"平衡点近傍の周期の近似値: {period_linear:.2f} 年")
```

<!-- output:linear_period -->
```text
平衡点近傍の周期の近似値: 8.55 年
```

[平衡点近傍の時系列](#lv-stability)では，山と次の山の間隔をこの値と比較できる．**線形化は平衡点の近くの振動を見積もる方法**であり，大きく離れた初期値では非線形項も効くため，周期は初期条件にも依存する．閉軌道が続く性質は，次の保存量から調べる．

## 自主学習用の発展課題

(lv-first-integral)=
### 基本モデルの保存量

**保存量**は，解に沿って時間が進んでも値が変わらない量をいう．基本モデルの正の解について，基準量 $x_{\mathrm{ref}}=y_{\mathrm{ref}}=1$ [千体]を置き，次の関数を考える．

$$
H(x,y)=dx-c\log(x/x_{\mathrm{ref}})+by-a\log(y/y_{\mathrm{ref}})
$$

対数は自然対数であり，個体数を同じ単位の基準量で割ることで，その引数を無次元にしている． $H$ の単位は1/年である．

- **等高線**：関数が同じ値を取る点を結んだ曲線．ここでは，定数 $C$ に対して $H(x,y)=C$ を満たす点の集合である．保存量が一定なら，解の軌道は一つの等高線上にとどまる．
- **偏微分**：他の変数を固定して一つの変数について微分すること．例えば $\partial H/\partial x$ は $y$ を固定した微分を表す．

等高線は`ax.contour(X_H, Y_H, H_grid, levels=[H[0]])`で描ける．`X_H, Y_H`は格子点の座標，`H_grid`は各格子点の保存量であり，`levels`には描く等高線の値をリストで渡す．対数の引数を正にするため，格子の開始値は1[千体]とする．

````{note} 発展課題1：保存量と数値計算

1. 連鎖律と基本モデルの方程式から， $\color{red}\dfrac{d}{dt}H(x(t),y(t))=0$ <span style="color:red">を証明せよ</span>．
2. 本文の`x, y`から保存量を計算せよ．左に初期値との差，右に保存量の等高線と本文の軌道を描いた<span style="color:red">比較図をNotebookに出力せよ</span>．
3. 他方の変数を固定して $H$ を微分し，<span style="color:red">正の領域での最小点が</span> $\color{red}\left(\dfrac{c}{d},\dfrac{a}{b}\right)$ <span style="color:red">であることを示せ</span>．

````

````{visible-answer} 発展課題1の解答例

**1．主張**

定数 $a,b,c,d>0$ の基本モデルの正の解 $(x(t),y(t))$ に対して， $H(x(t),y(t))$ は解の定義される区間で一定である．

**証明・ステップ1：連鎖律**

基準量は定数なので， $\log(x/x_{\mathrm{ref}})$ の時間微分は $\dfrac{1}{x}\dfrac{dx}{dt}$ ， $\log(y/y_{\mathrm{ref}})$ の時間微分は $\dfrac{1}{y}\dfrac{dy}{dt}$ となる．各項を微分すると，

$$
\frac{dH}{dt}=(d-c/x)\dfrac{dx}{dt}+(b-a/y)\dfrac{dy}{dt}.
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

保存量の格子を作る．本文の軌道を通る値`H[0]`と，平衡点に近い二つの値の等高線を選ぶ．

<!-- cell:advanced_grid -->
```python
x_H = np.linspace(1.0, 105.0, 201)
y_H = np.linspace(1.0, 85.0, 181)
X_H, Y_H = np.meshgrid(x_H, y_H)
H_grid = d * X_H - c * np.log(X_H / x_ref) + b * Y_H - a * np.log(Y_H / y_ref)
H_star = d * x_star - c * np.log(x_star / x_ref) + b * y_star - a * np.log(y_star / y_ref)
H_levels = [H_star + 0.04, H_star + 0.15, H[0]]
```

左に保存量のずれ，右に等高線と数値解の軌道を描く．

<!-- cell:advanced_plot -->
```python
fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(t_eval, H_error, color="tab:blue")
axes[0].set_xlabel("経過時間 [年]")
axes[0].set_ylabel("Hの初期値からの差 [1/年]")
axes[0].set_title("保存量の数値誤差")
axes[1].contour(X_H, Y_H, H_grid, levels=H_levels, colors="gray", linestyles="--")
axes[1].plot(x, y, color="tab:blue", label="本文の軌道")
axes[1].plot(x_star, y_star, marker="x", linestyle="none", color="tab:orange", label="Hの最小点")
axes[1].set_xlabel("被食者 x [千体]")
axes[1].set_ylabel("捕食者 y [千体]")
axes[1].set_title("保存量の等高線と軌道")
axes[1].legend(loc="upper right")
for ax in axes:
    ax.grid(True)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "advanced.png", dpi=150)
plt.show()
```

- **コードの補足**：`contour`は，格子上の値が`levels`で指定した値になる線を描く．外側の等高線は`H[0]`に対応し，青い軌道と重なる．

![保存量の数値誤差と等高線](figs/10/advanced.png)

**3．最小点と閉軌道**

**主張**

正の領域 $x,y>0$ で， $H$ は $(c/d,a/b)$ を唯一の最小点として持つ．

**証明・ステップ1：一階の偏微分**

他方の変数を固定して微分すると，

$$
\frac{\partial H}{\partial x}=d-\frac{c}{x},\qquad
\frac{\partial H}{\partial y}=b-\frac{a}{y}.
$$

両方が0になる点は $x=c/d,y=a/b$ である．

**証明・ステップ2：最小点の確認**

二階の偏微分は

$$
\frac{\partial^2H}{\partial x^2}=\frac{c}{x^2}>0,\qquad
\frac{\partial^2H}{\partial y^2}=\frac{a}{y^2}>0
$$

となる． $H$ は $x$ だけの関数と $y$ だけの関数の和であり，各関数がそれぞれ $c/d$ と $a/b$ で唯一の最小値を取る．したがって，その和の唯一の最小点は $(c/d,a/b)$ となる．

**定義域と等高線の確認**

$x$ または $y$ が0に近づくと対数の項により $H\to\infty$ となり，どちらかが無限に大きくなると一次の項により $H\to\infty$ となる．各変数の関数は二階微分が正なので，最小値より大きい値の等高線は最小点の周囲の閉曲線になる．最小値の等高線は最小点そのものである．

**閉軌道と安定性への接続**

- **閉軌道**：最小値より大きい値の等高線ではベクトル場が0にならず，保存量が一定となる接線方向に進む．閉曲線を一周して同じ状態へ戻るので，周期軌道になる．
- **安定**：最小値に十分近い値の等高線は，平衡点の小さい近傍に収まる．そこから出発した解は同じ等高線上にとどまるため，平衡点から大きく離れない．
- **収束との区別**：平衡点以外から出発すると $H(x(0),y(0))>H(x_*,y_*)$ であり，その値が保存される．平衡点へ収束すれば連続性から $H$ も最小値へ近づくはずなので，保存される値と両立しない．このため，正の平衡点は漸近安定ではない．

````

(lv-linear-period)=
### 線形化と振動周期

````{note} 発展課題2：線形近似による周期の説明

1. 補足の線形近似の連立方程式から， $\color{red}\dfrac{d^2u}{dt^2}+ac\,u=0$ <span style="color:red">と周期</span> $\color{red}T_0=\dfrac{2\pi}{\sqrt{ac}}$ <span style="color:red">を導け</span>．
2. 本文の平衡点近傍の計算を使い，被食者の自然増加率を半分にせよ．変更後の係数を`a_slow`とし，他の係数は固定せよ．初期値は変更後の正の平衡点から被食者だけを3[千体]増やした状態とせよ．各条件の平衡点からの偏差を使い，線形近似の周期も凡例に表示した<span style="color:red">被食者の偏差の時系列と相平面の比較図をNotebookに出力せよ</span>．
````

````{visible-answer} 発展課題2の解答例

**1．線形近似の周期**

**主張**

正の係数 $a,b,c,d$ に対する線形系 $\dfrac{du}{dt}=-(bc/d)v$ ， $\dfrac{dv}{dt}=(ad/b)u$ の定数でない解は，周期 $2\pi/\sqrt{ac}$ を持つ．

**証明・ステップ1：二階微分方程式**

第1式を時間で微分し，第2式を代入すると，

$$
\dfrac{d^2u}{dt^2}=-\frac{bc}{d}\dfrac{dv}{dt}
=-\frac{bc}{d}\frac{ad}{b}u=-ac\,u.
$$

**証明・ステップ2：単振動との対応**

角周波数は $\omega=\sqrt{ac}$ なので，一般解は

$$
u(t)=A_0\cos(\sqrt{ac}\,t)+B_0\sin(\sqrt{ac}\,t)
$$

となり，周期は $2\pi/\sqrt{ac}$ である． $v=-(d/(bc))\dfrac{du}{dt}$ も同じ周期を持つ．

**初期条件の確認**

本文と同じ偏差 $u(0)=3,v(0)=0$ の場合， $\left.\dfrac{du}{dt}\right|_{t=0}=0$ なので $A_0=3,B_0=0$ となる．平衡点の近くの偏差の周期を見積もる式である．

**2．増加率を変更した場合**

本文の初期条件の準備で，自然増加率を半分にし，新しい平衡点を計算する．

<!-- cell:advanced2_conditions -->
```{code-block} python
:linenos:
:emphasize-lines: 1
:class: code-focus

a_slow = a / 2
x_star_slow, y_star_slow = c / d, a_slow / b
state0_slow = [x_star_slow + 3.0, y_star_slow]
```

本文と同じ計算で，変更後の係数を渡す．

<!-- cell:advanced2_calc -->
```python
sol_slow = solve_ivp(
    lotka_volterra_rhs, (0.0, 30.0), state0_slow,
    t_eval=t_eval, args=(a_slow, b, c, d), rtol=1e-8, atol=1e-9,
)
x_slow, y_slow = sol_slow.y
```

変更後の平衡点からの偏差と，線形近似による周期を計算する．

<!-- cell:advanced2_report -->
```python
delta_x_slow = x_slow - x_star_slow
delta_y_slow = y_slow - y_star_slow
period_slow = 2 * np.pi / np.sqrt(a_slow * c)
print(f"基準条件の周期の近似値: {period_linear:.2f} 年")
print(f"変更後の周期の近似値: {period_slow:.2f} 年")
```

<!-- output:advanced2_report -->
```text
基準条件の周期の近似値: 8.55 年
変更後の周期の近似値: 12.09 年
```

本文の偏差の図に変更後の解を重ね，時系列の凡例へ周期の近似値を表示する．

<!-- cell:advanced2_plot -->
```{code-block} python
:linenos:
:emphasize-lines: 3,7
:class: code-focus

fig, axes = plt.subplots(1, 2, figsize=(11, 4))
axes[0].plot(t_eval, delta_x, color="tab:blue", label=f"基準：近似周期{period_linear:.2f}年")
axes[0].plot(t_eval, delta_x_slow, color="tab:orange", linestyle="--", label=f"増加率を半分：近似周期{period_slow:.2f}年")
axes[0].set_xlabel("経過時間 [年]")
axes[0].set_ylabel("被食者の平衡点からの偏差 [千体]")
axes[1].plot(delta_x, delta_y, color="tab:blue", label="基準条件")
axes[1].plot(delta_x_slow, delta_y_slow, color="tab:orange", linestyle="--", label="増加率を半分")
axes[1].plot(0, 0, marker="x", linestyle="none", color="black", label="各条件の正の平衡点")
axes[1].set_xlabel("被食者の平衡点からの偏差 [千体]")
axes[1].set_ylabel("捕食者の平衡点からの偏差 [千体]")
for ax in axes:
    ax.grid(True)
    ax.legend(loc="upper right", fontsize=8)
fig.suptitle("自然増加率と平衡点近傍の周期")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "advanced_period.png", dpi=150)
plt.show()
```

![自然増加率と平衡点近傍の周期](figs/10/advanced_period.png)

自然増加率を半分にすると，周期の近似値は $\sqrt{2}$ 倍になる．図でも山の間隔が広がっている．相平面は，各条件の平衡点を原点にそろえ，係数の異なる二つの系の軌道を比較している．
````
