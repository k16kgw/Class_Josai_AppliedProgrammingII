---
downloads:
  - file: ../data/coffee_cooling.csv
    filename: coffee_cooling.csv
    title: 冷却実験の温度データ（CSV）
---

# 補助教材C　自分で取得したデータによるレポートの作成手順

**自分で選んだ現象について，データから微分方程式モデルを構築し，推定・検証の結果をレポートにまとめる**．[第13回の最終レポートの案内](13_project.md)と併せて使う．

- **題材の選択**：[補助教材B](B_related_models.md)から，関心のある現象と取得できるデータを探す．
- **取得と前処理**：[補助教材A](A_data_preprocessing.md)を参照し，出典と加工の手順を残す．
- **分析と執筆**：本教材のコードを上から順に実行し，各段階を自分のデータ・仮定・単位に合わせて変更する．

以下では**コーヒーの冷却実験**を基本モデルの推定・検証の通し例にする．自分の題材では，列名に加えて，微分方程式・初期条件・観測量との対応も変更する．計画書は作業用として作成・保管する．提出物の条件は第13回の案内に従う．

**最終レポートでは，追加の実測データを取得してモデルを改良し，改良前後のRMSEまで比較する**．本教材の冷却実験のCSVは，基本モデルの手順を練習するために使う．題材を選ぶ際は，改良に必要な追加データも入手できるか確認する．

## 手順の全体像

| 段階 | 作業 | Notebookやレポートに残るもの |
| --- | --- | --- |
| 1 | 問いと必要なデータの決定 | 研究質問，データの出典 |
| 2 | データの確認と前処理 | 元データ，加工コード，分析用CSV |
| 3 | 仮定と方程式の対応付け | モデル式，変数・単位の一覧 |
| 4 | 推定前の計算 | 仮に選んだパラメタでの比較図 |
| 5 | 訓練期間のデータによる推定 | 目的関数，探索範囲，推定値 |
| 6 | 未使用の時点での検証 | 比較図，残差，期間別のRMSE |
| 7 | 追加データの取得，モデルの改良と再推定 | 改良した式，追加データ，改良前後のRMSEの比較 |
| 8 | レポートの構成と再実行 | 第13回の13項目に対応する本文とコード |

## 研究質問とデータの取得

### 通し例の研究質問

**周囲との温度差に比例して冷えるモデルは，実験の前半から推定した係数で後半の温度を再現できるか**を調べる．

[マニトバ大学の教員が公開する実験教材](https://server.math.umanitoba.ca/~coopers5/pastcourses_unl_materials/project1_coffee_data.pdf)の数表を使う．原資料には計測開始から0〜48分の13時点のコーヒーの温度と，室温71°Fが記載されている．時刻の間隔は一定ではない．

- **元の観測量**：時刻（分）とコーヒーの温度（°F）．
- **分析に使う観測量**：温度を摂氏（℃）に換算したもの．
- **固定する値**：原資料の室温．
- **推定する値**：冷却の速さを表す係数．

本教材のCSVは原資料の数表を転記したものである．タイトル右上のダウンロードボタンから`coffee_cooling.csv`として保存する．自分で取得したCSVを使うときも，元のファイルを保存したうえで，必要な列を抽出する．

### 自分の題材での対応付け

取得するデータと，方程式の中の量との対応を先に整理する．

| 確認事項 | 冷却実験の例 | 自分の題材で決める内容 |
| --- | --- | --- |
| 調べる問い | 前半から後半の温度を再現できるか | どの期間の何を説明・予測するか |
| 状態変数 | コーヒーの温度 | 微分方程式で時間変化を計算する量 |
| 比較する観測量 | コーヒーの温度 | 状態変数と直接比較できるか，換算が必要か |
| 条件・入力 | 一定の室温 | 固定する条件，時間で変わる入力 |
| 初期条件 | 初時点の温度 | 計算開始時の状態を何から設定するか |
| 期間と頻度 | 0〜48分，不等間隔 | 変化の速さに対して観測が十分にあるか |
| 改良に使う追加データ | 実験中の室温の時系列など | 同じ対象・期間について取得し，モデルの計算に使えるか |

例えば，第7回のダムでは貯水量を計算して水位に換算し，第8回では貯留量を計算して流出量に換算した．**観測量が何かを決めてから，モデルの出力との対応を定める**．

## 作業フォルダと実行環境の準備

### フォルダとNotebook

第13回のフォルダを使い，`13/notebooks/report.ipynb`を作成する．元データと分析用データは，共通の`data`フォルダの中で区別する．ターミナルで次を実行する．

```bash
mkdir -p ~/applied_programming_ii/13/notebooks
mkdir -p ~/applied_programming_ii/13/reports/figures
mkdir -p ~/applied_programming_ii/data/raw
mkdir -p ~/applied_programming_ii/data/processed
```

ダウンロードしたCSVを`data/raw/`へ保存する．原資料のPDFなども同じ場所に残すと，数値を照合できる．作成する構成は次のとおりである．

```text
applied_programming_ii/
├── data/
│   ├── raw/
│   │   └── coffee_cooling.csv
│   └── processed/
│       └── coffee_cooling_processed.csv
└── 13/
    ├── plan.md
    ├── data_sources.md
    ├── notebooks/
    │   └── report.ipynb
    └── reports/
        └── figures/
```

### ライブラリと保存先

Notebookの最初のコードセルで，ライブラリと保存先を設定する．

% cell:setup
```python
from pathlib import Path
import sys

import numpy as np
import pandas as pd
import matplotlib
import matplotlib.pyplot as plt
import scipy
from scipy.integrate import solve_ivp
from scipy.optimize import least_squares

plt.rcParams["font.family"] = "Hiragino Sans"

PROJECT_DIR = Path.home() / "applied_programming_ii" / "13"
DATA_DIR = Path.home() / "applied_programming_ii" / "data"
RAW_DIR = DATA_DIR / "raw"
PROCESSED_DIR = DATA_DIR / "processed"
FIGURE_DIR = PROJECT_DIR / "reports" / "figures"
PROCESSED_DIR.mkdir(parents=True, exist_ok=True)
FIGURE_DIR.mkdir(parents=True, exist_ok=True)

print("Python:", sys.version.split()[0])
print("NumPy:", np.__version__, "pandas:", pd.__version__)
print("Matplotlib:", matplotlib.__version__, "SciPy:", scipy.__version__)
print("元データのフォルダ:", RAW_DIR)
```

- **コードの補足**：`Path.home()`は実行している環境のホームフォルダを表す．`Hiragino Sans`はmacOSの日本語フォントである．別のOSでは，インストール済みの日本語フォント名に変更する．

CSVの保存先と読み込み先が一致しているかを確認する．自分のデータではファイル名を変更する．

% cell:path
```python
file_path = RAW_DIR / "coffee_cooling.csv"
print("読み込むファイル:", file_path)
print("ファイルが存在するか:", file_path.exists())
```

`False`の場合は，表示されたフォルダとファイル名を確認してから次へ進む．Notebookを保存した場所と，`RAW_DIR`で指定した場所は別に設定されている．

### 出典の記録

`13/data_sources.md`に，取得時点の情報を記す．次の雛形の取得日と利用条件は，実際に確認した内容で埋める．自分のデータでは提供者・URL・列の意味も置き換える．

```markdown
# 使用したデータ

- 提供者：マニトバ大学の教員が公開する実験教材
- 資料名：Project 1: Measuring Temperature & Newton's Law of Cooling
- URL：https://server.math.umanitoba.ca/~coopers5/pastcourses_unl_materials/project1_coffee_data.pdf
- 取得日：実際に取得した年月日
- 利用条件：提供ページで確認した内容
- 取得方法：原資料の数表をCSVへ転記
- 元データ：data/raw/coffee_cooling.csv
- 列と単位：time_minは経過時間（分），temperature_fは温度（°F）
- 固定条件：原資料に記載された室温71°F
- 加工：華氏から摂氏への変換．行の削除や補間は行わない
- 分析用データ：data/processed/coffee_cooling_processed.csv
```

## データの確認と前処理

### 列・欠損値・単位の確認

元データを`raw`へ読み込む．Excelや別の文字コードのCSVを取得した場合の読み込み方は，[補助教材A](A_data_preprocessing.md)を参照する．

% cell:read
```python
raw = pd.read_csv(file_path)
```

先頭の行，列の型，欠損値の数を確認する．

% cell:inspect
```python
print(raw.head())
print("行数・列数:", raw.shape)
print("列の型:")
print(raw.dtypes)
print("欠損値の数:")
print(raw.isna().sum())
```

% output:inspect
```text
   time_min  temperature_f
0         0            186
1         1            179
2         2            175
3         3            171
4         8            156
行数・列数: (13, 2)
列の型:
time_min         int64
temperature_f    int64
dtype: object
欠損値の数:
time_min         0
temperature_f    0
dtype: int64
```

分析する2列をコピーし，時刻を`time`，観測量を`value`という列名にそろえる．自分のCSVでは，最初の行の列名を取得したデータの列名に変更する．

% cell:select
```python
data = raw[["time_min", "temperature_f"]].copy()
data.columns = ["time", "value"]
data["time"] = pd.to_numeric(data["time"], errors="coerce")
data["value"] = pd.to_numeric(data["value"], errors="coerce")
print("数値として読み取れなかった値を含む欠損値の数:")
print(data.isna().sum())
```

- **コードの補足**：`errors="coerce"`は数値に変換できない値を欠損値にする指定である．記号や注記を含むセルは原資料と照合し，扱いを決める．

この例では欠損値は各列0件である．華氏を摂氏に換算し，時刻の順に並べる．最初の時刻を0にそろえる．

% cell:prepare
```python
if data.isna().any().any():
    raise ValueError("欠損値の行と原資料を確認し，扱いを決めてください")

data["value"] = (data["value"] - 32.0) * 5.0 / 9.0
data = data.sort_values("time").reset_index(drop=True)
if data["time"].duplicated().any():
    raise ValueError("同じ時刻の行を確認してください")

time_origin = data["time"].iloc[0]
data["time"] = data["time"] - time_origin
data.to_csv(PROCESSED_DIR / "coffee_cooling_processed.csv", index=False)
print(data.head().round(2))
```

````{dropdown} コードの補足：変換と確認
- `raise ValueError(...)`：確認が必要な場合に，理由を表示して処理を止める．
- `duplicated()`：同じ時刻の重複を調べる．別の地点や個体が混在する場合は，分析対象を選んでから時系列を作る．
- `time_origin`：元データの計測開始時刻．差を取ることで，計算の開始時刻を0にそろえる．
- `index=False`：DataFrameの行番号をCSVの列として保存しない．
````

% output:prepare
```text
   time  value
0     0  85.56
1     1  81.67
2     2  79.44
3     3  77.22
4     8  68.89
```

**自分のデータでは，単位換算の式をデータの定義に合わせる**．既に摂氏の温度なら，華氏からの換算は不要である．欠損値や重複がある場合は，その原因と処理の理由をレポートの前処理の節に記す．

````{dropdown} 日付の列を経過日数に変換する場合
日別の人口・濃度などでは，日付を経過日数に変換してから，後続の`data`を作れる．以下は，日付列が`date`，比較する量の列が`measurement`の場合の置き換え例である．冷却実験の通し例では，上の数値時刻のコードを使う．

日付を変換し，初日からの差を日数として取り出す．

```python
data = raw[["date", "measurement"]].copy()
data["date"] = pd.to_datetime(data["date"], errors="coerce")
data["measurement"] = pd.to_numeric(data["measurement"], errors="coerce")
if data.isna().any().any():
    raise ValueError("日付または観測値を確認してください")
data = data.sort_values("date").reset_index(drop=True)
if data["date"].duplicated().any():
    raise ValueError("同じ日付の行を確認してください")
start_date = data["date"].iloc[0]
data["time"] = (data["date"] - start_date).dt.total_seconds() / (24 * 60 * 60)
data["value"] = data["measurement"]
data = data[["time", "value"]]
```

**コードの補足**：`.dt.total_seconds()`は日時の差を秒数で取り出す．1日の秒数で割ると，時刻を含むデータも経過日数で表せる．この場合，微分方程式の係数も「1日あたり」の単位にそろえる．
````

### 配列と観測データの図

時刻と観測量をNumPyの配列にし，周囲の温度も摂氏にそろえる．

% cell:arrays
```python
t_obs = data["time"].to_numpy(dtype=float)
y_obs = data["value"].to_numpy(dtype=float)
T_ambient = (71.0 - 32.0) * 5.0 / 9.0
y0 = [y_obs[0]]

print("時刻:", t_obs)
print(f"初期温度: {y0[0]:.2f} ℃，室温: {T_ambient:.2f} ℃")
```

- **コードの補足**：`obs`はobserved（観測された）の略である．`y0`は`solve_ivp`に渡す初期状態のリストで，この例では温度1個を入れる．

% output:arrays
```text
時刻: [ 0.  1.  2.  3.  8. 13. 18. 23. 28. 33. 38. 43. 48.]
初期温度: 85.56 ℃，室温: 21.67 ℃
```

観測した温度を点で示し，室温との位置関係を確認する．

% cell:observed
```python
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.scatter(t_obs, y_obs, color="tab:blue", label="観測した温度")
ax.axhline(T_ambient, color="gray", linestyle="--", label="室温")
ax.set_title("コーヒーの温度の時間変化")
ax.set_xlabel("経過時間 [分]")
ax.set_ylabel("温度 [℃]")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "observed.png", dpi=150)
plt.show()
```

![観測した温度と室温](figs/C/observed.png)

**初めに速く冷え，後半ほど変化が緩やかになる**．この傾向を，周囲との温度差によって説明するモデルを考える．

## 仮定・微分方程式・観測量の対応

### 仮定とモデル式

- **温度の一様性**：コーヒー全体を一つの温度で代表する．
- **一定の周囲温度**：実験中の室温を原資料の値に固定する．
- **冷却の速さ**：単位時間あたりの温度変化を，周囲との温度差に比例させる．比例係数は実験中一定とする．

これらの仮定から，[補助教材Bのニュートンの冷却モデル](B_related_models.md#related-cooling)を使う．

$$
\frac{dT}{dt}=-a\bigl(T-T_{\mathrm{a}}\bigr),\qquad T(0)=T_0.
$$

- $t$ ：計測開始からの経過時間（分）．
- $T(t)$ ：コーヒーの温度（℃）．状態変数である．
- $T_{\mathrm{a}}$ ：一定の室温（℃）．`T_ambient`として固定する．
- $T_0$ ：初期温度（℃）．最初の観測値を使う．
- $a>0$ ：推定する冷却係数（1/分）．

$T>T_{\mathrm{a}}$ のとき右辺は負となり，温度が下がる．温度差が小さくなるほど，温度の下がる速さも小さくなる．右辺の単位は $(1/\mathrm{min})\times{}^\circ\mathrm{C}={}^\circ\mathrm{C}/\mathrm{min}$ となり，左辺とそろう．

**観測量との対応**は，計算した温度をそのまま温度データと比較することである． $t_i$ を $i$ 番目の観測時刻， $y_i$ をその時刻の観測温度として，残差を次のように定める．

$$
e_i(a)=T(t_i;a)-y_i.
$$

`y0`は実験開始時の状態である．後で指定する`theta_initial`は，パラメタを探索するときの出発点であり，役割が異なる．

### 微分方程式の右辺と数値解

右辺の関数を定義する．`theta`は推定するパラメタの配列で，この例では冷却係数1個を入れる．

% cell:rhs
```python
def cooling_rhs(t, state, theta):
    a = theta[0]
    T = state[0]
    return [-a * (T - T_ambient)]
```

与えられた時刻の温度を`solve_ivp`で計算する関数を定義する．計算を開始する時刻は，前処理でそろえた0とする．

% cell:predict
```python
def predict(theta, t_eval, y0):
    sol = solve_ivp(
        cooling_rhs,
        (0.0, t_eval[-1]),
        y0,
        t_eval=t_eval,
        args=(theta,),
        rtol=1e-7,
        atol=1e-9,
    )
    if not sol.success:
        raise ValueError(sol.message)
    return sol.y[0]
```

````{dropdown} コードの補足：数値解と観測量
- `args=(theta,)`：微分方程式の右辺に，パラメタ配列を追加の引数として渡す．
- `t_eval`：数値解を取り出す時刻．不等間隔の観測時刻もそのまま渡せる．内部での計算刻みは`solve_ivp`が選ぶ．
- `rtol`と`atol`：数値計算の相対・絶対許容誤差．観測データへの当てはまりを指定する値とは役割が異なる．
- `sol.y[0]`：一つ目の状態変数である温度の配列．ダムの水位やタンクの流出量では，状態変数から観測量へ換算した配列を返す．
````

**自分の題材で主に変更するのは`cooling_rhs`の式と，`predict`が返す観測量である**．連立系を使う場合は，状態変数の順序を`y0`，右辺のリスト，観測量への換算でそろえる．

## 訓練期間の設定と推定前の確認

### 訓練期間と検証期間

ここでは最初の0〜23分を訓練期間，23分より後を検証期間とする．**係数の推定には訓練期間だけを使い，検証期間は決めた係数による再現性の確認に使う**．

二つの期間を指定し，観測数を確認する．

% cell:split
```python
train_end = 23.0
mask_train = t_obs <= train_end
mask_valid = t_obs > train_end
t_train = t_obs[mask_train]
y_train = y_obs[mask_train]

print("訓練期間の観測数:", mask_train.sum())
print("検証期間の観測数:", mask_valid.sum())
if mask_train.sum() < 2 or mask_valid.sum() == 0:
    raise ValueError("訓練期間と検証期間の両方に観測が入るように期間を確認してください")
```

% output:split
```text
訓練期間の観測数: 8
検証期間の観測数: 5
```

期間の境界は，分析する目的と，両方の期間で評価できる観測数を考えて定める．検証結果を見てモデルや探索範囲を何度も選び直した場合は，その期間もモデル選択に使ったことになる．その手順を記し，別の期間・別の実験による確認を追加する．

### 仮の係数による計算

まず $a=0.02$ として温度を計算する．自分のデータでは，係数の単位と典型的な変化の速さから出発値を選ぶ．

% cell:trial
```python
theta_trial = [0.02]
t_curve = np.linspace(0.0, t_obs[-1], 241)
y_trial = predict(theta_trial, t_curve, y0)
```

観測した温度と計算した温度を重ねる．背景の灰色の領域が検証期間である．

% cell:trial_plot
```python
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.scatter(t_obs, y_obs, color="tab:blue", label="観測した温度")
ax.plot(t_curve, y_trial, color="tab:orange", label="仮の係数 a = 0.02")
ax.axvspan(train_end, t_obs[-1], color="gray", alpha=0.12, label="検証期間")
ax.set_title("推定前のモデルと観測データの比較")
ax.set_xlabel("経過時間 [分]")
ax.set_ylabel("温度 [℃]")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "trial.png", dpi=150)
plt.show()
```

- **コードの補足**：`axvspan`は二つの時刻に挟まれた領域を塗る．`alpha`は色の不透明度である．

![仮の係数による温度の計算](figs/C/trial.png)

この係数では計算した温度が観測した温度より高い．冷却係数を大きくしたときに温度が速く下がることを，方程式と図の両方から確認できる．

## 目的関数とパラメタ推定

### 残差と目的関数

$n$ を訓練期間の観測数， $I_{\mathrm{train}}$ を訓練期間に含まれる観測点の添字の集合とする．訓練期間の残差の2乗平均を目的関数とし，これを小さくする係数を探す．

$$
J(a)=\frac{1}{n}\sum_{i\in I_{\mathrm{train}}}e_i(a)^2.
$$

この例では，各時点の温度の誤差を同じ重みで評価する．観測間隔が不等でも，この指標は各観測点についての平均として定義される．

訓練期間の残差だけを返す関数を定義する．

% cell:residuals
```python
def residuals(theta, t_train, y_train, y0):
    y_model = predict(theta, t_train, y0)
    return y_model - y_train
```

### 格子探索

冷却係数を0.001〜0.1の101点で変え，訓練期間のMSEを求める．探索範囲は，冷却の時定数 $1/a$ が10〜1000分となる範囲に対応する．

% cell:grid
```python
a_grid = np.linspace(0.001, 0.1, 101)
J_grid = []
for a in a_grid:
    error = residuals([a], t_train, y_train, y0)
    J_grid.append(np.mean(error ** 2))

J_grid = np.array(J_grid)
best_index = np.argmin(J_grid)
a_grid_best = a_grid[best_index]
print(f"格子探索の係数: {a_grid_best:.5f} 1/分")
print(f"訓練期間のMSE: {J_grid[best_index]:.4f} ℃²")
```

% output:grid
```text
格子探索の係数: 0.03367 1/分
訓練期間のMSE: 2.2485 ℃²
```

探索した範囲と最小値の位置を図にする．

% cell:grid_plot
```python
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(a_grid, J_grid, color="tab:blue")
ax.scatter(a_grid_best, J_grid[best_index], color="tab:orange", label="格子上の最小値")
ax.set_title("冷却係数と訓練期間のMSE")
ax.set_xlabel("冷却係数 a [1/分]")
ax.set_ylabel("MSE [℃²]")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "grid.png", dpi=150)
plt.show()
```

![冷却係数の格子探索](figs/C/grid.png)

最小値が探索範囲の内側にあることを確認する．端で最小となる場合は，係数の意味と範囲を見直し，訓練期間のデータで探索し直す．

### 数値最適化

`least_squares`に，残差関数・探索の初期値・残差関数へ渡すデータ・係数の上下限を指定する．戻り値の`x`が推定したパラメタの配列である．残差の2乗和を最小化するため，観測数が固定されているこの場合はMSEと同じ最小点を探す．

格子探索の結果から出発し，係数を連続的に調整する．

% cell:estimate
```python
theta_initial = [a_grid_best]
result = least_squares(
    residuals,
    theta_initial,
    args=(t_train, y_train, y0),
    bounds=([0.001], [0.1]),
)
theta_hat = result.x
error_train = residuals(theta_hat, t_train, y_train, y0)

print("停止条件を満たしたか:", result.success)
print(f"推定した冷却係数: {theta_hat[0]:.5f} 1/分")
print(f"訓練期間のMSE: {np.mean(error_train ** 2):.4f} ℃²")
print(f"温度差が初めの1/eになるまでの時間: {1.0 / theta_hat[0]:.1f} 分")
```

- **コードの補足**：`bounds`はパラメタの下限と上限をそれぞれリストで与える．`result.success`は数値最適化の停止条件を満たしたかを示す．モデルの妥当性は，次の比較と残差で評価する．

% output:estimate
```text
停止条件を満たしたか: True
推定した冷却係数: 0.03378 1/分
訓練期間のMSE: 2.2466 ℃²
温度差が初めの1/eになるまでの時間: 29.6 分
```

冷却の係数は，原資料の室温と初期温度を固定した条件で推定されている．時定数 $1/a$ は，温度差が初めの $1/e$ 倍になるまでに要する時間である．

## 検証期間での比較と残差の評価

### 観測した温度と計算した温度

推定した係数を固定し，計測開始時の初期温度から最後まで計算する．検証期間の温度を新たな初期条件として使わず，訓練期間から続く変化を評価する．

% cell:fitted
```python
y_fit = predict(theta_hat, t_obs, y0)
y_curve = predict(theta_hat, t_curve, y0)
error_all = y_fit - y_obs
```

訓練期間と検証期間の観測を区別して，モデルの曲線と重ねる．

% cell:fit_plot
```python
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.scatter(t_obs[mask_train], y_obs[mask_train], color="tab:blue", label="訓練期間の観測")
ax.scatter(t_obs[mask_valid], y_obs[mask_valid], color="tab:orange", label="検証期間の観測")
ax.plot(t_curve, y_curve, color="black", label="推定したモデル")
ax.axhline(T_ambient, color="gray", linestyle="--", label="室温")
ax.axvline(train_end, color="gray", linestyle=":")
ax.set_title("前半から推定したモデルによる後半の温度の計算")
ax.set_xlabel("経過時間 [分]")
ax.set_ylabel("温度 [℃]")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "fit.png", dpi=150)
plt.show()
```

![訓練期間と検証期間の温度の比較](figs/C/fit.png)

### 期間別のRMSE

各期間の残差の2乗平均の平方根を計算する．RMSEの単位は，観測した温度と同じ℃になる．

% cell:scores
```python
rmse_train = np.sqrt(np.mean(error_all[mask_train] ** 2))
rmse_valid = np.sqrt(np.mean(error_all[mask_valid] ** 2))
scores = pd.DataFrame({
    "期間": ["訓練期間", "検証期間"],
    "観測数": [mask_train.sum(), mask_valid.sum()],
    "RMSE [℃]": [rmse_train, rmse_valid],
})
print(scores.round(3).to_string(index=False))
```

- **コードの補足**：`to_string(index=False)`は行番号を付けずに表を文字列として出力する．Notebookでは`display(scores.round(3))`でも表を表示できる．

% output:scores
```text
  期間  観測数  RMSE [℃]
訓練期間    8     1.499
検証期間    5     4.487
```

### 残差の時間変化

残差の符号と時間的な偏りを図にする．残差が正なら計算した温度が観測した温度より高く，負なら低い．

% cell:residual_plot
```python
fig, ax = plt.subplots(figsize=(8, 4.5))
ax.plot(t_obs, error_all, color="gray", linewidth=1)
ax.scatter(t_obs[mask_train], error_all[mask_train], color="tab:blue", label="訓練期間")
ax.scatter(t_obs[mask_valid], error_all[mask_valid], color="tab:orange", label="検証期間")
ax.axhline(0.0, color="black", linestyle="--")
ax.axvline(train_end, color="gray", linestyle=":")
ax.set_title("温度の残差の時間変化")
ax.set_xlabel("経過時間 [分]")
ax.set_ylabel("計算した温度 − 観測した温度 [℃]")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "residual.png", dpi=150)
plt.show()
```

![温度の残差](figs/C/residual.png)

% interpretation:results
- **訓練期間**：RMSEは約1.50℃である．初めの数分では残差が正で，計算した温度の方が高い．
- **検証期間**：RMSEは約4.49℃で，残差はすべて負になる．前半で推定した一定の係数では，後半の温度を低く計算している．
- **研究質問への回答**：この条件では，前半への当てはまりに比べ，後半の再現には大きなずれが残る．同じ係数を後半にも適用する仮定を見直す手掛かりになる．

自分のデータでも，**RMSEと残差の図を併せて，どの時点でどちら向きに外れるかを説明する**．RMSEの大小は，対象の変動幅や必要とする精度と照らし合わせる．

## 追加データによるモデルの改良と比較

### 結果と仮定の照合

訓練期間の残差や現象についての知識から，どの仮定を変更するかを考え，それを検証する追加データを探す．

| 確認する結果 | 見直す仮定の候補 | 追加して確かめるデータ |
| --- | --- | --- |
| 後半に残差が同じ符号へ偏る | 室温が一定，冷却係数が一定という仮定 | 室温の時系列，空調・風の条件 |
| 初めの数点で外れが大きい | 温度が内部で一様，初期温度が正確という仮定 | 複数の位置の温度，計測開始時刻と温度計の記録 |
| 条件を変えた実験で係数が変わる | 一つの係数を異なる実験にも適用できるという仮定 | 容器，液量，ふたの有無を記した実験データ |

この表は原因の候補を整理したものである．**どの原因が妥当かは，追加したデータと変更後のモデルで確かめる**．

### 外部入力を使う改良の例

室温を時系列として測定できれば，一定値の代わりに入力 $T_{\mathrm{a}}(t)$ を与えられる．モデルは次のようになる．

$$
\frac{dT}{dt}=-a\bigl(T-T_{\mathrm{a}}(t)\bigr).
$$

ここで $T_{\mathrm{a}}(t)$ は時刻 $t$ の周囲の温度（℃）である．第6回の流量と同様に，測定値を線形補間して右辺で参照できる．

- **期待される改善**：室温の変化に伴う冷却速度の変化を表せる．
- **必要な追加作業**：室温とコーヒーの温度の時刻をそろえ，補間する範囲と単位を確認する．
- **予測時の条件**：計測済みの室温を与えた再現計算と，将来の室温を仮定した予測では，利用できる入力が異なる．どの条件で評価したかを記す．

この原資料で分かる室温は一定値の71°Fである．この改良を実施するには，同じ実験の室温の時系列を別途取得するか，室温と飲み物の温度を同時に測定した別の実験を選ぶ必要がある．別の実験を選んだ場合は，基本モデルもそのデータで推定し直す．

### 追加データ取得後の比較手順

自分の題材では，次の順に改良を実施する．

1. **追加データの取得**：基本モデルで省いた要因について，実測データを取得する．出典・取得日・単位・期間を記録し，基本モデルの観測量と時刻を対応付ける．
2. **モデルへの組み込み**：追加データを，微分方程式の入力，固定条件，観測量への換算などに使う．何を変更したかを式とコードで示す．
3. **訓練期間での再推定**：改良後の残差関数を作り，訓練期間の観測値だけを`least_squares`に渡す．
4. **同じ条件での評価**：改良前後を同じ観測量・単位・評価時点で計算する．追加データのある共通期間へ変更した場合は，基本モデルも同じ分割で推定し直す．
5. **RMSEの比較**：本教材のRMSEの計算を改良後にも適用する．両モデルの訓練期間・検証期間のRMSEを表にし，検証期間のRMSEについて基本モデルの値から改良モデルの値を引いた差を示す．

**RMSEが小さくならなかった場合も，実施した改良と比較結果を報告する**．検証結果を見てモデルや探索条件を選び直した場合は，選択に使っていない別の期間で最終比較を行う．詳細は[第13回の分析条件](13_project.md#report-analysis-conditions)を参照する．

## 自分のデータへの変更箇所

同じ処理の順序を保ち，次の箇所を題材に合わせて変更する．

| コードの箇所 | 変更する内容 | 確認すること |
| --- | --- | --- |
| `file_path`と`pd.read_csv` | ファイル名，読み込み形式 | 表示された場所にファイルがあるか |
| `raw[[...]]`と単位換算 | 時刻・観測量の列，対象の抽出，換算式 | 原資料の定義と分析対象が対応するか |
| `t_obs`と`y_obs` | 経過時間と比較する観測量 | 時刻が昇順で重複がなく，配列の長さが等しいか |
| `T_ambient`などの固定条件 | 測定した条件，入力の時系列 | 観測量・入力・固定値が区別されているか |
| `y0` | 計算開始時の状態 | すべての状態変数に初期値があるか |
| `cooling_rhs` | 現象を表す微分方程式 | 各項の意味・符号・単位が説明できるか |
| `predict`の戻り値 | 状態変数から比較する量への換算 | `y_obs`と意味・単位・時刻が一致するか |
| `train_end` | 訓練期間と検証期間の境界 | 両期間に評価できる観測があるか |
| `a_grid`，`theta_initial`，`bounds` | パラメタの候補，探索の初期値，上下限 | パラメタの個数と単位がモデルに合うか |
| 図と表 | タイトル，単位，凡例，保存名 | 自分の現象として読めるか |

パラメタが複数ある場合は，第5回の2パラメタ探索や第7回の`least_squares`を再利用する．時間で変わる入力や連立系は，第6・8・9回の右辺と観測量への換算を参考にする．

## レポート本文への整理

### 第13回の13項目との対応

分析の作業順序と，本文で説明する順序を対応付ける．Notebookを本文にする場合は，コードセルの間にMarkdownセルを置き，次の13項目をこの順に節として配置する．

| レポートの節 | この例で書く内容 |
| --- | --- |
| 1．現象と研究質問 | 前半から推定した冷却モデルで，後半の温度を再現できるか |
| 2．使用したデータと出典 | 基本モデルのデータと追加データのURL，提供者，取得日，利用条件，観測量の定義 |
| 3．データの前処理 | 単位換算，時刻の整列，欠損・重複の確認，追加データとの時刻の対応付け |
| 4．モデル化の仮定 | 一様な温度，一定の室温，一定の冷却係数 |
| 5．状態変数・パラメタ・初期条件・外部入力 | $T$ ， $a$ ， $T_0$ ， $T_{\mathrm{a}}$ の意味・単位，固定と推定の区別 |
| 6．数理モデルと各項の意味 | 温度差に比例する冷却の式と，各仮定との対応 |
| 7．数値シミュレーションの方法 | `solve_ivp`，計算区間0〜48分，`rtol`と`atol` |
| 8．パラメタサーチまたはパラメタ推定 | 訓練期間，MSE，係数の範囲，格子探索と数値最適化 |
| 9．観測データとモデルの比較 | 観測した温度と計算した温度の比較図 |
| 10．残差または誤差による評価 | 期間別のRMSE，残差の符号・大きさ・時間的な偏り |
| 11．モデルの限界 | 観測数が少ないこと，室温や内部の温度分布を測定していないこと |
| 12．追加データを用いたモデルの改良と定量比較 | 実際に取得した追加データ，変更した式と再推定した値，改良前後のRMSEと検証期間のRMSEの差，効果と限界 |
| 13．再現可能なPythonコード | 上から順に実行できるコードと実行環境 |

例えば第10項では，期間別のRMSEと残差が偏る時期を根拠にする．第12項では，追加データを使って実施した改良と定量比較を示し，残る原因の候補と区別する．

### 再実行と提出物

Notebookのカーネルを再起動し，すべてのセルを上から順に実行する．途中のセルを飛ばしても変数が残っている状態は，再起動により解消される．

- **実行結果**：本文に掲載した図と数値が再生成されることを確認する．
- **出典と加工**：元データから分析用CSVを作る手順をコードに含め，`data_sources.md`から対応するファイルをたどれるようにする．
- **ファイル構成**：提出先の環境で変更するパスを明記し，再配布が認められているデータを同梱する．
- **提出条件**：[第13回の案内](13_project.md)に従い，本文・再現用コード・入手手順をまとめる．参考文献と，生成AIを使った場合の利用記録も確認する．

## まとめ

- **データとモデルの対応**：時刻・単位・状態変数・観測量をそろえてから，計算とデータを比較する．
- **推定と検証**：訓練期間だけで係数を決め，固定した係数を未使用の時点へ適用する．
- **改良の検証**：追加データをモデルへ組み込み，訓練期間で再推定したうえで，同じ条件で改良前後のRMSEを比較する．
