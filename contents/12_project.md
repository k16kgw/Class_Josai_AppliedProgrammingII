---
downloads:
  - file: ../data/population_japan.csv
    filename: population_japan.csv
    title: population_japan.csv
---

# 第12回　データ分析の総括と最終レポートの進め方

### 今回の位置付け

第1〜11回の分析を，現象の理解からモデルの改善までの一連の手順として整理する．その手順を自分の題材へ適用し，最終レポートに必要なデータ・計算・図表を準備する．

- **分析の振り返り**：人口，ダム，タンク，感染症の例で，何を入力し，何を計算し，何と比較したかを確認する．
- **レポートへの接続**：基本モデルの推定・検証に加え，追加データによる改良と定量比較までを見通す．

### 到達目標

- **分析手順**：研究質問・データ・仮定・モデル・推定・検証の対応を説明できる．
- **コードの再利用**：既習のコードから，自分の題材で変更する箇所を選べる．
- **改良と報告**：追加データをモデルに組み込む方法と，改良前後を比較する条件を具体化できる．

% 105分の目安：分析の全体像15分，人口の通し例25分，演習1に15分，追加データと演習2に20分，題材選択・執筆・課題説明20分，まとめ・質問10分．

## 準備

````{note} 演習0：作業フォルダとNotebookの準備

1. 第12回のフォルダを作成せよ．

```bash
mkdir -p ~/applied_programming_ii/12/notebooks
mkdir -p ~/applied_programming_ii/12/reports/figures
cd ~/applied_programming_ii/12
```

作成するファイルは次のとおりである．データは共通の`data`フォルダに保存する．

```text
applied_programming_ii/
├── data/
│   └── population_japan.csv
└── 12/
    ├── README.md
    ├── notebooks/
    │   └── validation.ipynb
    └── reports/figures/
```

2. ページタイトル右上のダウンロードボタンからCSVを取得し，共通の`data`フォルダに保存せよ．
3. `notebooks`フォルダにPythonのNotebookを新規作成し，`validation.ipynb`として保存せよ．以下のコードはこのNotebookで実行せよ．
4. `12`フォルダに`README.md`を作成し，次の解答欄を記入せよ．

```markdown
# 応用プログラミングII 第12回

- 氏名：
- 学籍番号：

## 演習1：推定期間の変更

1. （Notebookに比較表を出力）
2. （Notebookに比較図を出力）

## 演習2：追加データを使う改良案

1. 改良した式と追加データの使い方：

## 課題：自分の題材のデータ確認

1. （Notebookに時系列図を出力）
2. データの出典・観測量・単位・対象・期間：
   訓練期間と検証期間の候補：
   追加データの入手先とモデルへの使い方：
```

5. 最初のコードセルにライブラリと保存先の設定をまとめて入力し，実行せよ．

ライブラリを読み込み，図の保存先を準備する．

% cell:setup
```python
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.optimize import least_squares

plt.rcParams["font.family"] = "Hiragino Sans"
PROJECT_DIR = Path.home() / "applied_programming_ii" / "12"
DATA_DIR = Path.home() / "applied_programming_ii" / "data"
FIGURE_DIR = PROJECT_DIR / "reports" / "figures"
FIGURE_DIR.mkdir(parents=True, exist_ok=True)
```

````

## これまでのデータ分析の全体像

**何を調べたいかを定め，その問いに対応する量をモデルとデータの両方でそろえる**．

| 段階 | 行うこと | 残すもの | 復習する回 |
| --- | --- | --- | --- |
| 現象と問い | 対象・期間・説明したい変化を決める | 具体的な研究質問 | [第1回](1_modeling.md) |
| データの確認 | 列，単位，欠損，観測時刻，集計方法を確認する | 出典と前処理の記録，時系列図 | [補助教材A](A_data_preprocessing.md) |
| 仮定と立式 | 増加・減少・移動を変化率として表す | 微分方程式，各項の意味 | [第4回](4_logistic.md)・[第6回](6_reservoir_balance.md) |
| 計算 | 初期条件を与え，観測時刻で解を求める | 計算方法と推定前の図 | [第2回](2_ode_simulation.md) |
| 推定 | 訓練期間の残差を小さくする係数を求める | 目的関数，探索条件，推定値 | [第5回](5_parameter_sweep.md)・[第7回](7_parameter_estimation.md) |
| 検証 | 係数を固定して未使用期間の観測量を計算する | 期間別のRMSE，残差の図 | [第7回](7_parameter_estimation.md) |
| 改良と再評価 | 省いた要因を追加データで表し，同じ条件で比較する | 改良した式とデータ，改良前後の指標 | [第8回](8_tank_model.md)・[第9回](9_periodic_forcing.md) |

### 題材ごとの状態変数・入力・観測量

**微分方程式で計算する状態と，データとして観測される量を対応付ける**．

| 題材 | 状態変数 | 固定条件・入力 | データと比較する量 |
| --- | --- | --- | --- |
| 第3〜5・7回の人口 | 人口 | 初期人口 | 計算した人口 |
| 第6・7回のダム | 貯水量 | 観測した流入量・放流量，初期水位 | 換算した水位 |
| 第8回のタンク | 流域内の貯留量 | 降水量，初期の観測流量 | 計算した流出量とダムへの観測流入量 |
| 第9回の周期応答 | 応答する量 | 周期的な目標値，初期状態 | 計算した応答 |
| 第10回の生態系 | 被食者と捕食者の個体数 | 初期個体数 | 課題では毛皮取引数へ直接対応させた量 |
| 第11回の感染症 | 各区画の人数 | 総人数，初期人数 | 日別新規感染者数を検査・報告の過程で新規陽性者数へ対応付ける |

第8回のタンクの貯留量と，第6・7回のダムの貯水量は，貯まる場所が異なる状態変数である．第11回でも，感染性を持つ人数と日別の新規感染者数は役割が異なった．**自分のCSVの列を，式のどの量に対応させるかを先に決める**．

## 通し例：人口データの推定と検証

**1920〜1990年の人口から推定したモデルは，1991〜2020年の人口をどの程度再現するか**を調べる．第3・4・7回のコードを組み合わせ，分析のどの段階に当たるかを確認する．

### 仮定とモデル

**同じ評価条件で，モデルごとの誤差を比べる**．第3・4回の二つの人口モデルを使う．

$$
\begin{aligned}
\dfrac{dN}{dt}&=rN,&N_{\mathrm{exp}}(t)&=N_0e^{rt},\\
\dfrac{dN}{dt}&=rN(1-N/K),&N_{\mathrm{log}}(t)&=\frac{K}{1+(K/N_0-1)e^{-rt}}.
\end{aligned}
$$

- $t$ ：1920年からの経過年数（年）．
- $N(t),N_0$ ：人口と1920年の初期人口（万人）． $N_0$ は観測値に固定する．
- $r>0$ ：一定の増加率（1/年）．両モデルで推定する．
- $K>N_0$ ：Logisticモデルの環境収容力（万人）．推定する．

### 人口データと既習関数

データを読み込み，時刻と人口の配列を準備する．千人単位の人口を万人へ換算する．

% cell:read
```python
population = pd.read_csv(DATA_DIR / "population_japan.csv")
years = population["year"].values
t_obs = (years - 1920).astype(float)
y_obs = population["total_population_thousand"].values / 10
N0 = y_obs[0]
print("期間:", years.min(), "〜", years.max())
print("観測点数:", len(years))
```

% output:read
```text
期間: 1920 〜 2020
観測点数: 101
```

第3・4回の解析解を，係数の配列から計算する関数として用意する．

% cell:models
```python
def predict_exponential(theta, t, N0):
    r = theta[0]
    return N0 * np.exp(r * t)


def predict_logistic(theta, t, N0):
    r, K = theta
    return K / (1 + (K / N0 - 1) * np.exp(-r * t))
```

### 推定期間と検証期間

- **訓練期間**：パラメタを推定するために使う期間．
- **検証期間**：推定に使わず，固定したパラメタによる計算を評価する期間．

基本条件は，1920〜1990年を訓練期間，1991〜2020年を検証期間とする．**検証期間の人口を初期条件に入れ直さず，1920年から計算を続ける**．第6回の観測値による初期値の再設定とは，評価している条件が異なる．

### 訓練期間だけを使う推定

第7回と同じ構造の残差関数を用意する．計算値から観測値を引き，訓練期間の残差だけを推定に使う．

% cell:residuals
```python
def residuals_exponential(theta, t_obs, y_obs, N0, train_mask):
    return (predict_exponential(theta, t_obs, N0) - y_obs)[train_mask]


def residuals_logistic(theta, t_obs, y_obs, N0, train_mask):
    return (predict_logistic(theta, t_obs, N0) - y_obs)[train_mask]
```

推定に使う期間を指定し，二つのモデルを当てはめる．

% cell:fit
```python
train_end = 1990
train_mask = years <= train_end
valid_mask = years > train_end
result_exp = least_squares(residuals_exponential, [0.01],
                           args=(t_obs, y_obs, N0, train_mask), bounds=([0.0], [0.2]))
result_log = least_squares(residuals_logistic, [0.03, 15000.0],
                           args=(t_obs, y_obs, N0, train_mask),
                           bounds=([0.0, N0 + 1], [0.2, 50000.0]))
theta_exp = result_exp.x
theta_log = result_log.x
N_exp = predict_exponential(theta_exp, t_obs, N0)
N_log = predict_logistic(theta_log, t_obs, N0)
```

- **コードの補足**：`valid_mask`は同じ終了年より後を選ぶ． $K$ の下限は今回の仮定 $K>N_0$ に対応し，上限50000万人は探索範囲として与えている．

### 検証と残差の確認

観測点の番号を $i$ ，その観測時刻を $t_i$ ，対象期間の観測点数を $n$ ，計算値を $N(t_i)$ ，観測値を $y_i$ とすると，

$$
\mathrm{RMSE}=\sqrt{\frac{1}{n}\sum_{i=1}^{n}\bigl(N(t_i)-y_i\bigr)^2}
$$

である．単位は人口と同じ万人となる．訓練期間・検証期間ごとに別々に計算する．

既習の表形式の表示で，同じ期間の指標を並べる．

% cell:report
```python
def rmse(y_model, y_data):
    return np.sqrt(np.mean((y_model - y_data) ** 2))


comparison = pd.DataFrame({
    "モデル": ["指数成長", "Logistic"],
    "訓練期間のRMSE": [rmse(N_exp[train_mask], y_obs[train_mask]), rmse(N_log[train_mask], y_obs[train_mask])],
    "検証期間のRMSE": [rmse(N_exp[valid_mask], y_obs[valid_mask]), rmse(N_log[valid_mask], y_obs[valid_mask])],
})
print("訓練期間の終了年:", train_end)
print(comparison.round(1).to_string(index=False))
```

% output:report
```text
訓練期間の終了年: 1990
     モデル  訓練期間のRMSE  検証期間のRMSE
    指数成長      233.1     3648.9
Logistic      141.0     2014.9
```

上段に人口，下段に残差を描き，検証期間へ背景色を付ける．

% cell:base_plot
```python
fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
axes[0].plot(years, y_obs, marker="o", linestyle="none", color="black", markersize=3, label="観測人口")
axes[0].plot(years, N_exp, color="tab:blue", label="指数成長")
axes[0].plot(years, N_log, color="tab:orange", label="Logistic")
axes[0].set_title("同じ期間で推定した人口モデル")
axes[0].set_ylabel("人口 [万人]")
axes[1].plot(years, N_exp - y_obs, color="tab:blue", label="指数成長")
axes[1].plot(years, N_log - y_obs, color="tab:orange", label="Logistic")
axes[1].axhline(0, color="black", linewidth=0.8)
axes[1].set_xlabel("年")
axes[1].set_ylabel("残差 [万人]")
for ax in axes:
    ax.axvspan(years[valid_mask].min(), years.max(), color="gray", alpha=0.12, label="検証期間")
    ax.grid(True)
    ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "base.png", dpi=150)
plt.show()
```

![訓練期間と検証期間の人口と残差](figs/12/base.png)

**同じ検証期間で誤差が小さいモデルを確認する**．その上で，残差が長く同じ符号になるかを調べる．正の定数 $r,K$ と $0<N_0<K$ のLogisticモデルは単調に増加するので，増加後に減少する現実の人口を説明するには，仮定を追加・変更する必要がある．

````{note} 演習1：推定期間の変更

1. 訓練期間を1980年までに変え，その後を検証期間として本文の推定と指標の計算を再実行し，<span style="color:red">二つのモデルの比較表を出力せよ</span>．
2. 変更後の計算結果を使い，本文と同じ<span style="color:red">人口と残差の図を出力せよ</span>．

````

````{visible-answer} 演習1の解答例

期間を決める値だけを変更し，二つのマスクを連動させる．

% cell:ex1_fit
```{code-block} python
:emphasize-lines: 1
:class: code-focus

train_end = 1980
train_mask = years <= train_end
valid_mask = years > train_end
result_exp = least_squares(residuals_exponential, [0.01],
                           args=(t_obs, y_obs, N0, train_mask), bounds=([0.0], [0.2]))
result_log = least_squares(residuals_logistic, [0.03, 15000.0],
                           args=(t_obs, y_obs, N0, train_mask),
                           bounds=([0.0, N0 + 1], [0.2, 50000.0]))
theta_exp = result_exp.x
theta_log = result_log.x
N_exp = predict_exponential(theta_exp, t_obs, N0)
N_log = predict_logistic(theta_log, t_obs, N0)
```

**1．比較表**

本文と同じ指標を，新しい期間で求める．

% cell:ex1_report
```python
def rmse(y_model, y_data):
    return np.sqrt(np.mean((y_model - y_data) ** 2))


comparison = pd.DataFrame({
    "モデル": ["指数成長", "Logistic"],
    "訓練期間のRMSE": [rmse(N_exp[train_mask], y_obs[train_mask]), rmse(N_log[train_mask], y_obs[train_mask])],
    "検証期間のRMSE": [rmse(N_exp[valid_mask], y_obs[valid_mask]), rmse(N_log[valid_mask], y_obs[valid_mask])],
})
print("訓練期間の終了年:", train_end)
print(comparison.round(1).to_string(index=False))
```

% output:ex1_report
```text
訓練期間の終了年: 1980
     モデル  訓練期間のRMSE  検証期間のRMSE
    指数成長      128.7     3645.5
Logistic      115.6     2705.6
```

**2．比較図**

本文の図を，新しい推定値と検証期間で描き直す．

% cell:ex1_plot
```python
fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
axes[0].plot(years, y_obs, marker="o", linestyle="none", color="black", markersize=3, label="観測人口")
axes[0].plot(years, N_exp, color="tab:blue", label="指数成長")
axes[0].plot(years, N_log, color="tab:orange", label="Logistic")
axes[0].set_title("1980年までで推定した人口モデル")
axes[0].set_ylabel("人口 [万人]")
axes[1].plot(years, N_exp - y_obs, color="tab:blue", label="指数成長")
axes[1].plot(years, N_log - y_obs, color="tab:orange", label="Logistic")
axes[1].axhline(0, color="black", linewidth=0.8)
axes[1].set_xlabel("年")
axes[1].set_ylabel("残差 [万人]")
for ax in axes:
    ax.axvspan(years[valid_mask].min(), years.max(), color="gray", alpha=0.12, label="検証期間")
    ax.grid(True)
    ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise1.png", dpi=150)
plt.show()
```

![推定期間を1980年までとした比較](figs/12/exercise1.png)

比較期間自体が変わっているため，基本条件のRMSEとの差には，推定値の変化と評価対象の変化の両方が含まれる．

````

## 追加データによるモデルの改良

### 残差から改良案への接続

通し例では，訓練期間と検証期間の両方でLogisticモデルのRMSEが指数成長モデルより小さくなった．一方，正の定数 $r,K$ と $0<N_0<K$ の仮定では，人口は単調に増加する．人口減少の要因を表すには，出生・死亡・移動などの追加情報が候補になる．

**残差の特徴と現象についての知識を結び付け，追加する要因を選ぶ**．

| 観察した結果・置いていた仮定 | 改良に使う追加データの候補 | モデルでの使い方の例 |
| --- | --- | --- |
| 一定の増加率では人口の変化を十分に表せない | 同じ地域・期間の出生数，死亡数，人口移動 | 人口の増加・減少の項や係数を定める |
| 一定の室温を仮定して温度を計算した | 実験中の室温の時系列 | 時間変化する外部入力へ置き換える |
| 一つの雨量観測地点で流域を代表させた | 流域内の別の地点の降水量 | 複数地点の雨量から流域への入力を作る |

ここでは改良案を挙げている．最終レポートでは，追加の実測データを取得し，式や入力に反映して再推定・検証まで実施する．追加データの入手先は[補助教材B](B_related_models.md)でも確認できる．

### 同じ条件での定量比較

基本モデルと改良モデルの両方について，**訓練期間だけで係数を推定し，固定した係数で同じ検証期間を評価する**．

| そろえる条件 | 確認する内容 |
| --- | --- |
| 観測量と単位 | 両モデルが同じデータを再現しているか |
| 初期条件と計算開始時刻 | 同じ時点から計算を続けているか |
| 訓練期間・検証期間・評価時点 | 追加データの欠測で期間が変わる場合，基本モデルも共通期間で推定・評価し直したか |
| 外部入力 | 検証期間に実測入力を与える場合，その入力を既知とした条件での再現性として説明したか |

報告する指標は，基本モデルと改良モデルそれぞれの訓練期間・検証期間のRMSEである．改良効果は，検証期間の**基本モデルのRMSEから改良モデルのRMSEを引いた差**で示す．差が正なら誤差は小さくなった．改善しなかった場合も，計算結果とその理由を記す．

検証結果を見ながらモデルを繰り返し選び直した場合は，その期間も選択に使ったことになる．選択に使っていない期間を確保して最終比較を行う．詳しい条件は[第13回](13_report.md#report-analysis-conditions)を参照する．

````{note} 演習2：追加データを使う改良案

次の設問に答えよ．

1. [補助教材C](C_report_workflow.md)の冷却モデルでは，飲み物の温度を $T(t)$ ，一定の室温を $T_a$ ，冷却係数を $k>0$ として， $\dfrac{dT}{dt}=-k(T-T_a)$ と表している．時刻 $t$ の単位は分，温度は℃， $k$ の単位は1/分である．実験中の室温の実測データも取得できたとき，<span style="color:red">改良したモデルの式と追加データの使い方を説明せよ</span>．推定対象と，比較する観測量も明記せよ．

````

````{visible-answer} 演習2の解答例

実測した室温を時間変化する入力 $T_a(t)$ とし，

$$
\dfrac{dT}{dt}=-k\bigl(T-T_a(t)\bigr)
$$

へ変更する．室温データは第6回の流量と同様に，`np.interp`で数値計算に必要な時刻の値へ補間する．飲み物の初期温度を与え，訓練期間の飲み物の温度から $k$ を推定する．

検証期間の室温を入力し，計算した飲み物の温度と観測した飲み物の温度を比較する．これは，室温を既知とした条件での再現性の評価になる．基本モデルも同じ期間で推定し直し，両モデルのRMSEを比較する．

````

## 自分の題材への置き換え

### 題材と研究質問

**何を，どの期間について，どのデータから説明・予測するかを一文で定める**．

- **データから出発する場合**：公開された時系列を確認し，変化を生じさせる増加・減少・移動の過程を考える．
- **現象から出発する場合**：考えた式の状態変数，入力，初期条件，評価対象に対応するデータを探す．

例えば通し例では，人口を対象に，1920年の初期人口と1990年までの観測から，その後の人口を再現できるかを問うた．自分の題材でも，対象・時刻・観測量を具体化する．

### 再利用するコードと変更箇所

| 処理 | 自分の題材で変更するもの | 参照する教材 |
| --- | --- | --- |
| データの準備 | ファイル名，列名，単位，欠損処理，時刻の原点 | [補助教材A](A_data_preprocessing.md) |
| モデルの計算 | 微分方程式，固定条件，初期状態，観測量への換算 | [第6回](6_reservoir_balance.md)〜[第11回](11_sir_model.md) |
| パラメタ推定 | 推定する係数，残差，探索の開始値・範囲，訓練期間 | [第7回](7_parameter_estimation.md) |
| 検証 | 係数を固定した計算，評価期間，RMSEの単位 | 本講義の通し例 |
| 改良 | 追加データの読み込みと時刻の対応，変更した式や入力 | [補助教材C](C_report_workflow.md) |

通し例では解析解から人口を計算した．解析解を使えないモデルでは，第7〜11回と同様に`solve_ivp`で状態を計算し，観測量へ対応させて残差を作る．**列名だけでなく，仮定・式・初期条件・観測量との対応も変更する**．

### 作業計画

まず基本データと追加データの入手先を確認し，基本モデルの図を1枚作る．その後，次の順に作業を進める．

1. データの確認と前処理を行い，出典・単位・加工方法を記録する．
2. 基本モデルを定義し，訓練期間で推定して検証期間のRMSEと残差を求める．
3. 訓練期間の残差や現象についての知識から改良方針を定め，追加データを取得してモデルへ組み込む．
4. 改良後も訓練期間だけで推定し，共通の検証期間で誤差を比較する．
5. 式・コード・図表・説明の対応を確認して本文へまとめる．

計画書は[第13回の雛形](13_report.md)を使い，各自の作業用として作成・保管する．**計画書の提出は不要である**．分析の途中で方針を変えた場合は，変更した点と理由を残す．

## レポート本文への整理

### 分析の作業と本文の対応

最終レポートの必須の13項目は[第13回の案内](13_report.md)で確認する．ここでは，分析の成果をどのまとまりへ配置するかを整理する．

| 分析で用意したもの | レポートに書く内容 |
| --- | --- |
| 問いと出典の記録 | 現象と研究質問，使用データ，前処理 |
| 仮定と量の対応 | モデル化の仮定，状態変数・係数・初期条件・入力，微分方程式の各項 |
| 計算と探索のコード | 数値計算の方法，パラメタサーチ，推定値，目的関数 |
| 観測値との比較図・RMSE・残差 | 観測データとの比較，モデルの限界 |
| 追加データと改良前後の比較 | 改良した式，追加データの使い方，改良効果と考察 |
| 図表から述べられる範囲 | 結論と残る課題 |

### 結果と考察

- **結果**：どの条件で何を計算し，どの値や傾向が得られたかを記す．
- **考察**：結果を仮定や現象と照らし合わせ，理由・限界・追加で調べる点を述べる．

通し例なら，Logisticモデルの検証期間のRMSEが指数成長モデルより小さいことは結果である．一定の増加率と環境収容力では人口減少への転換を表せず，出生・死亡などの情報が候補になることは考察に当たる．

最終レポートの考察では，改良案を選んだ根拠に加え，検証期間の具体的な一時点における観測値・両モデルの計算値・絶対誤差を，全期間のRMSEの変化と照らして解釈する．記載する項目は[第13回の比較条件](13_report.md#report-analysis-conditions)を参照する．

### 再実行と提出物

Notebookのカーネルを再起動し，上から順に実行して，同じ図と値が得られることを確かめる．本文とコードで，モデルの式・係数・初期条件・単位・期間を一致させる．

最終レポートは本文，再現用コード，データの入手手順，利用条件に応じたデータをまとめる．本文の形式，ファイル名，提出先，締切は[第13回の提出案内](13_report.md)に従う．自分のデータで手順を追うためのコード例は[補助教材C](C_report_workflow.md)を使う．

## まとめ

- **分析の流れ**：問いとデータを定め，仮定を式にし，訓練期間で推定して未使用期間で検証する．
- **モデルの改良**：追加の実測データを計算に組み込み，同じ条件で改良前後のRMSEと残差を比較する．
- **レポートの作成**：出典・仮定・式・コード・図表・考察を対応させ，第三者が再実行できる形にまとめる．

## 課題

````{warning} 課題：自分の題材のデータ確認

次の設問に答えよ．題材候補は[補助教材B](B_related_models.md)を参照してよい．

1. 自分の題材の実測時系列データを取得し，共通の`data`フォルダへ保存せよ．通し例の読み込み・配列の準備・描画コードを用い，<span style="color:red">観測時刻と観測量の時系列図をNotebookに出力せよ</span>．図のタイトルと軸名には対象と単位を示せ．
2. <span style="color:red">データの概要と分析方針をREADMEに記せ</span>．出典・観測量・単位・対象・期間，訓練期間と検証期間の候補，取得する追加データの入手先とモデルへの使い方を含めよ．

````

````{visible-answer} 課題の解答例

**1．時系列図**

以下は授業用人口データで処理の形を示した例である．自分の題材ではファイル名，列，単位，時刻の原点を変更する．

人口データを読み込み，年と人口の配列を用意する．

% cell:hw_read
```python
population = pd.read_csv(DATA_DIR / "population_japan.csv")
years = population["year"].values
y_obs = population["total_population_thousand"].values / 10
```

観測した人口を年に対して描く．

% cell:hw_plot
```python
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(years, y_obs, marker="o", markersize=3)
ax.set_title("日本の総人口の推移（1920〜2020年）")
ax.set_xlabel("年")
ax.set_ylabel("人口 [万人]")
ax.grid(True)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework_data.png", dpi=150)
plt.show()
```

![自分のデータの確認方法を示す人口の時系列図](figs/12/homework_data.png)

**2．データの概要と分析方針の記述例**

- **出典・観測量**：総務省統計局「人口推計」の長期時系列から作成された授業用CSVを使う．出典と加工の記録は[授業用データ一覧](../data/README.md)で確認する．自分で取得したデータでは，提供機関・資料名・URL・取得日・加工手順を記す．
- **単位・対象・期間**：日本の総人口を万人で扱い，1920〜2020年の各年10月1日の値を使う．ただし，1945〜1971年は沖縄県を含まないなどの収録範囲も確認する．
- **推定と検証の候補**：1920〜1990年を訓練期間，1991〜2020年を検証期間とする．初期人口は1920年の値に固定する．
- **追加データと使い方**：e-Statで公開されている厚生労働省「人口動態調査」を入手先候補とし，出生数と死亡数を人口の増加・減少の項に使う案を検討する．観測基準日と年間集計の範囲，人口の定義をそろえる．対象地域と列・期間を確認し，必要なら共通期間で基本モデルから推定し直す．

この例はデータ確認と分析方針の書き方を示している．最終レポートでは，追加データの取得・モデルへの組み込み・再推定・検証まで進める．題材とデータに関する実施条件は[第13回](13_report.md)に従う．

````

### 提出先・期限

- 提出場所：WebClass「第12回課題」．
- 提出物：`README.md`とNotebookファイル`validation.ipynb`．
- 提出期限：2026年12月26日(土)23:59．
