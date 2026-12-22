---
downloads:
  - file: ../data/population_japan_age_groups.csv
    filename: population_japan_age_groups.csv
    title: 日本の年齢3区分別人口（CSV）
  - file: ../data/population_japan.csv
    filename: population_japan.csv
    title: population_japan.csv
  - file: ../data/population_japan_births_deaths.csv
    filename: population_japan_births_deaths.csv
    title: 日本の出生数・死亡数（CSV）
---

# 第12回　データ分析の総括と最終レポートの進め方

### 今回の位置付け

今回は，**追加の実測データをモデルに組み込み，改良前後を定量的に比較する**．第1〜11回の分析手順を整理したうえで，年齢構成から総人口を予測する例を実施し，最終レポートの進め方へつなげる．

- **分析の振り返り**：人口，ダム，タンク，感染症の例で，何を入力し，何を計算し，何と比較したかを確認する．
- **新しい内容**：第11回の区画モデルを年齢別人口へ応用し，出生・加齢・死亡を表すモデルを基本モデルと比較する．
- **レポートへの接続**：同じ手順を自分の題材へ適用し，必要なデータ・計算・図表を準備する．

### 到達目標

- **分析手順**：研究質問・データ・仮定・モデル・推定・検証の対応を説明できる．
- **コードの再利用**：既習のコードから，自分の題材で変更する箇所を選べる．
- **追加データによる改良**：年齢別人口の時間変化を計算し，改良前後のRMSEと予測曲線を比較できる．
- **結果の解釈**：訓練期間だけで決めたモデルによる予測として，改善の範囲と残った誤差を説明できる．

% 105分の目安：準備・分析の全体像10分，既習の人口モデル20分，年齢構成を使う改良例35分，演習1に15分，課題説明・最終レポートの案内・質問20分，まとめ・質問5分．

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
│   ├── population_japan_age_groups.csv
│   ├── population_japan.csv
│   └── population_japan_births_deaths.csv
└── 12/
    ├── README.md
    ├── notebooks/
    │   └── validation.ipynb
    └── reports/figures/
```

2. ページタイトル右上のダウンロードボタンから3つのCSVを取得し，共通の`data`フォルダに保存せよ．
3. `notebooks`フォルダにPythonのNotebookを新規作成し，`validation.ipynb`として保存せよ．以下のコードはこのNotebookで実行せよ．
4. `12`フォルダに`README.md`を作成し，次の解答欄を記入せよ．

```markdown
# 応用プログラミングII 第12回

- 氏名：
- 学籍番号：

## 演習1：3区画モデルの推定と検証

1. （Notebookに4係数の推定値を出力）
2. （Notebookに訓練期間・検証期間のRMSEの比較表を出力）
3. （Notebookに観測人口と予測人口の比較図を出力）

## 課題1：年齢構成による将来人口の比較

1. （Notebookに二つの初期条件による総人口の比較図を出力）
2. 予測が変わる理由：

## 課題2：人口を増やす対策とモデルの改良

1. 提案する対策とその理由：
2. モデルの変更案・必要な追加データ・比較する量：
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
from scipy.integrate import solve_ivp

plt.rcParams["font.family"] = "Hiragino Sans"
PROJECT_DIR = Path.home() / "applied_programming_ii" / "12"
DATA_DIR = Path.home() / "applied_programming_ii" / "data"
FIGURE_DIR = PROJECT_DIR / "reports" / "figures"
FIGURE_DIR.mkdir(parents=True, exist_ok=True)
```

````

## これまでのデータ分析の全体像

**何を調べたいかを定め，その問いに対応する量をモデルとデータの両方でそろえる**．

```{mermaid}
flowchart TB
    Q["現象と問い<br/>説明したい変化を決める"] --> DATA["データの確認と前処理<br/>グラフで特徴を確認する"]
    DATA --> MODEL["仮定と立式<br/>状態変数・入力・初期条件を決める"]
    MODEL --> FIT["数値計算とパラメタ推定<br/>訓練期間の残差を減らす"]
    FIT --> CHECK["検証<br/>係数を固定し，検証期間のRMSEを求める"]
    CHECK --> REPORT["報告<br/>結果・仮定・限界を図表と文章にまとめる"]
    CHECK --> IMPROVE["追加データによる改良<br/>仮定・式・入力を更新する"]
    IMPROVE -->|"再推定・再評価"| MODEL
    classDef analysis fill:lightblue,stroke:steelblue,color:black;
    classDef improvement fill:bisque,stroke:darkorange,color:black;
    class Q,DATA,MODEL,FIT,CHECK,REPORT analysis;
    class IMPROVE improvement;
```

改良後も訓練期間で推定し，検証期間の誤差を比較する．検証結果からモデルを選び直す場合は，選択に使っていない期間で最終評価を行う．

| 段階 | 行うこと | 残すもの | 参照する講義・教材 |
| --- | --- | --- | --- |
| 現象と問い | 対象・期間・説明したい変化を決める | 具体的な研究質問 | [第1回](1_modeling.md) |
| データの確認と前処理 | 列，単位，欠損，観測時刻，集計方法を確認し，解析に使う形へ整える | 出典と前処理の記録 | [前期・応用プログラミングI](https://seminar.k16kgw.com/Class_Josai_Archive/2026/AppliedProgrammingI/) |
| グラフの作成 | 時系列や変数間の関係を描き，データの特徴を確認する | 時系列図，散布図 | [前期・応用プログラミングI](https://seminar.k16kgw.com/Class_Josai_Archive/2026/AppliedProgrammingI/) |
| 仮定と立式 | 増加・減少・移動を変化率として表す | 微分方程式，各項の意味 | [第4回](4_logistic.md)・[第6回](6_reservoir_balance.md) |
| 計算 | 初期条件を与え，観測時刻で解を求める | 計算方法と推定前の図 | [第2回](2_ode_simulation.md) |
| 推定 | 訓練期間の残差を小さくする係数を求める | 目的関数，探索条件，推定値 | [第5回](5_parameter_sweep.md)・[第7回](7_parameter_estimation.md) |
| 検証 | 係数を固定して未使用期間の観測量を計算する | 期間別のRMSE，残差の図 | [第7回](7_parameter_estimation.md) |
| 改良と再評価 | 省いた要因を追加データで表し，同じ条件で比較する | 改良した式とデータ，改良前後の指標 | 今回の新しい内容 |

### 題材ごとの状態変数・入力・観測量

**微分方程式で計算する状態と，データとして観測される量を対応付ける**．

| 題材 | 状態変数 | 固定条件・入力 | データと比較する量 | 講義回 |
| --- | --- | --- | --- | --- |
| 人口 | 人口 | 初期人口 | 計算した人口 | 第3〜5・7回 |
| ダム | 貯水量 | 観測した流入量・放流量，初期水位 | 換算した水位 | 第6・7回 |
| タンク | 流域内の貯留量 | 降水量，初期の観測流量 | 計算した流出量とダムへの観測流入量 | 第8回 |
| 周期応答 | 応答する量 | 周期的な目標値，初期状態 | 計算した応答 | 第9回 |
| 生態系 | 被食者と捕食者の個体数 | 初期個体数 | 課題では毛皮取引数へ直接対応させた量 | 第10回 |
| 感染症 | 各区画の人数 | 総人数，初期人数 | 日別新規感染者数を検査・報告の過程で新規陽性者数へ対応付ける | 第11回 |

第8回のタンクの貯留量と，第6・7回のダムの貯水量は，貯まる場所が異なる状態変数である．第11回でも，感染性を持つ人数と日別の新規感染者数は意味が異なった．**自分のCSVの列を，式のどの量に対応させるかを先に決める**．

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
axes[0].plot(years, N_exp, color="blue", label="指数成長")
axes[0].plot(years, N_log, color="orange", label="Logistic")
axes[0].set_title("同じ期間で推定した人口モデル")
axes[0].set_ylabel("人口 [万人]")
axes[1].plot(years, N_exp - y_obs, color="blue", label="指数成長")
axes[1].plot(years, N_log - y_obs, color="orange", label="Logistic")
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

## 追加データによるモデルの改良：年齢構成と人口予測

[第11回のSIRモデル](11_sir_model.md)では，人口を感染の状態で区画に分け，各区画の流入・流出から人数の変化率を求めた．今回は年齢で区画を分け，加齢による移行と出生・死亡による増減を同じ考え方で立式する．

**総人口が同じでも，年齢構成が異なれば出生数と死亡数は変わる．** 2000年から2010年にかけて，日本の総人口は約1%増えたが，15〜64歳人口は減り，65歳以上人口は約34%増えた．この違いを人口の増減に反映させる．[総務省統計局「人口推計」結果の概要，表4](https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf#page=5)

### 年齢3区分の収支

- $t$ ：2000年10月1日からの経過年数（年）．
- $C(t)$ ：15歳未満（Child）の区画の人口（万人）．
- $A(t)$ ：15〜64歳（Adult）の区画の人口（万人）．
- $E(t)$ ：65歳以上（Elderly）の区画の人口（万人）．

出生・死亡と加齢による移行を次のように近似する．

- **出生・死亡**：出生による増加を $bA$ ，死亡による減少を $dE$ とする（万人/年）． $b,d$ は一定の換算係数とする（1/年）．
- **加齢による移行**： $C$ から $A$ へ $uC$ ， $A$ から $E$ へ $vA$ が移る（万人/年）． $u,v$ は一定の移行率とする（1/年）．

各区分の流入から流出を引くと，次の連立微分方程式になる．

$$
\frac{dC}{dt}=bA-uC,\qquad
\frac{dA}{dt}=uC-vA,\qquad
\frac{dE}{dt}=vA-dE.
$$

- **総人口の収支**：第11回の区画間の移動と同様に，3式を足すと加齢の項は相殺される．出生による流入と死亡による流出が残り，総人口 $N=C+A+E$ の変化率は $bA-dE$ になる．
- **近似の範囲**：15〜64歳の男女計を出生に関わる人口の代理にし，全死亡を65歳以上の区分からの減少にまとめる．国際人口移動は省略し，4係数を集約した近似値として扱う．

**年齢3区分の移行と人口の収支**

```{mermaid}
flowchart LR
    B(["出生"]) -->|"$$bA(t)$$"| C["<div><div>15歳未満</div><div>$$C(t)$$</div></div>"]
    C -->|"$$uC(t)$$"| A["<div><div>15〜64歳</div><div>$$A(t)$$</div></div>"]
    A -->|"$$vA(t)$$"| E["<div><div>65歳以上</div><div>$$E(t)$$</div></div>"]
    E -->|"$$dE(t)$$"| D(["死亡"])
    classDef age fill:lightblue,stroke:steelblue,color:black;
    classDef external fill:bisque,stroke:darkorange,color:black;
    class C,A,E age;
    class B,D external;
```

矢印上の式は単位時間当たりの人数（万人/年）を表す．出生は $A(t)$ に応じて新たな人口が $C$ へ入る流れ，加齢は区画間の移動，死亡は $E$ から人口が出る流れである．

### 観測データからの係数の推定

**ある時点の人口と，一定期間に生じた出生・死亡の人数を区別する**．追加する二つのCSVは次のデータである．出典と加工方法は[授業用データ一覧](../data/README.md)を参照する．

| ファイル | 年・列の意味 | 集計の範囲 |
| --- | --- | --- |
| `population_japan_age_groups.csv` | `year`の10月1日現在の人数を3区分の列に収録（千人） | 2000・2005・2010年の3時点 |
| `population_japan_births_deaths.csv` | `births_thousand`は出生児数，`deaths_thousand`は死亡者数（千人） | 各行の`year`の前年10月〜当年9月の合計．2001〜2020年を収録 |

**年齢別人口の観測間隔に合わせ，出生・死亡も5年間ごとに集計する**．2001〜2005年の5行は2000年10月〜2005年9月，2006〜2010年の5行は2005年10月〜2010年9月に対応する．この2区間を係数の推定に使う．

年齢別人口を読み込み，単位を万人へ換算する．

% cell:age_data
```python
age = pd.read_csv(DATA_DIR / "population_japan_age_groups.csv")
groups = age[["age_0_14_thousand", "age_15_64_thousand", "age_65_plus_thousand"]].to_numpy() / 10
initial = groups[0]  # 2000年の C, A, E の観測値を初期条件に使う
vital = pd.read_csv(DATA_DIR / "population_japan_births_deaths.csv")
print(age.to_string(index=False))
```

% output:age_data
```text
year  age_0_14_thousand  age_15_64_thousand  age_65_plus_thousand
 2000              18505               86380                 22041
 2005              17585               84422                 25761
 2010              16839               81735                 29484
```

各区間の出生・死亡を合計し，万人単位の配列にする．

% cell:age_counts
```python
births = []
deaths = []
for start, end in [(2000, 2005), (2005, 2010)]:
    interval = vital.loc[(vital["year"] > start) & (vital["year"] <= end)]
    births.append(interval["births_thousand"].sum() / 10)
    deaths.append(interval["deaths_thousand"].sum() / 10)
births = np.array(births)
deaths = np.array(deaths)
print(pd.DataFrame({"区間": ["2000〜2005年", "2005〜2010年"],
                    "出生数 [万人]": births, "死亡者数 [万人]": deaths}).to_string(index=False))
```

% output:age_counts
```text
区間  出生数 [万人]  死亡者数 [万人]
2000〜2005年     571.2      507.2
2005〜2010年     547.1      567.0
```

**観測データと微分方程式で求める人口を記号で区別する**．観測時点を $t_0=0,t_1=5,t_2=10$ とし，観測データとそこから求める量には $\widetilde C_i$ のようにチルダを付ける．

- $C(t),A(t),E(t)$ ：微分方程式の解として求める3区画の人口（万人）．
- $\widetilde C_i,\widetilde A_i,\widetilde E_i$ ：観測時点 $t_i$ の3区画の人口の観測値（万人）．コードの`groups[i]`に対応する．
- $\widetilde B_i,\widetilde D_i$ ：区間 $[t_i,t_{i+1}]$ に観測された出生数・死亡者数（万人）．`births[i]`・`deaths[i]`に対応する．区間は $i=0,1$ の二つである．

モデルの $bA(t)$ は単位時間当たりの出生数（万人/年）なので，時間について積分すると区間内の出生数（万人）になる．この積分を観測データから近似するため，区間の両端の観測値を直線で結び，台形の面積を求める． $A$ の場合，観測データから求めた積分の近似値 $\widetilde J_{A,i}$ （万人・年）は次のとおりである． $\widetilde J_{C,i},\widetilde J_{E,i}$ も同様に定める．

$$
\widetilde J_{A,i}
=\frac{t_{i+1}-t_i}{2}(\widetilde A_i+\widetilde A_{i+1})
\approx\int_{t_i}^{t_{i+1}}A(t)\,dt.
$$

出生数・死亡者数を $b\widetilde J_{A,i},d\widetilde J_{E,i}$ で近似し，**2区間それぞれの残差の2乗和を最小にする係数**を求める． $b,d$ の目的関数は次のとおりである．

$$
\sum_{i=0}^{1}(b\widetilde J_{A,i}-\widetilde B_i)^2,\qquad
\sum_{i=0}^{1}(d\widetilde J_{E,i}-\widetilde D_i)^2.
$$

加齢による移行人数は，観測データの増減に本モデルの収支を当てはめて求める．観測人口の増減を次で定める（万人）．

$$
\Delta\widetilde C_i=\widetilde C_{i+1}-\widetilde C_i,\qquad
\Delta\widetilde E_i=\widetilde E_{i+1}-\widetilde E_i.
$$

- **観測データの収支から求める人数**： $C$ から $A$ への移行は $\widetilde B_i-\Delta\widetilde C_i$ ， $A$ から $E$ への移行は $\widetilde D_i+\Delta\widetilde E_i$ と推定する．本モデルで省いた死亡や人口移動などの影響も含む近似である．
- **係数を使って近似する人数**：それぞれ $u\widetilde J_{C,i},v\widetilde J_{A,i}$ で表す．人口の積分の近似値は観測データから求め，係数 $u,v$ を推定する．
- **推定に使う残差**： $u\widetilde J_{C,i}-(\widetilde B_i-\Delta\widetilde C_i)$ と $v\widetilde J_{A,i}-(\widetilde D_i+\Delta\widetilde E_i)$ である．それぞれの2乗和を小さくする．

観測データから人口の積分の近似値と増減を求める．この段階では微分方程式を解かず，CSVの値を使う．

% cell:age_intervals
```python
area_C, area_A, area_E = (5 * (groups[:-1] + groups[1:]) / 2).T
change_C = np.diff(groups[:, 0])
change_E = np.diff(groups[:, 2])
```

- **コードの補足**：`groups[:-1]`と`groups[1:]`で各区間の始点・終点を対応させる．`.T`で行と列を入れ替え，3区画それぞれの2区間分の積分値を取り出す．

係数と人口の積分の近似値の積から，観測データで求めた累計人数を引く残差関数を定義する．

% cell:age_residuals
```python
def residuals_count(theta, area, count):
    return theta[0] * area - count
```

| 引数 | 意味 |
| --- | --- |
| `theta` | 推定する係数を入れた配列．今回は1係数ずつ推定するので，`theta[0]`が $b,d,u,v$ のいずれかになる（1/年）． |
| `area` | 観測人口から台形の面積で求めた，各5年間の積分の近似値 $\widetilde J_{C,i},\widetilde J_{A,i},\widetilde J_{E,i}$ のいずれかを並べた配列（万人・年）． |
| `count` | 同じ区間の $\widetilde B_i,\widetilde D_i,\widetilde B_i-\Delta\widetilde C_i,\widetilde D_i+\Delta\widetilde E_i$ のいずれかを並べた配列（万人）．コードでは順に`births`，`deaths`，`births - change_C`，`deaths + change_E`に対応する． |

第7回の`least_squares`を使い，4係数をそれぞれ推定する．係数の範囲は非負とする．

% cell:age_rates
```python
b = least_squares(residuals_count, [0.01], args=(area_A, births), bounds=(0, np.inf)).x[0]
d = least_squares(residuals_count, [0.04], args=(area_E, deaths), bounds=(0, np.inf)).x[0]
u = least_squares(residuals_count, [0.07], args=(area_C, births - change_C), bounds=(0, np.inf)).x[0]
v = least_squares(residuals_count, [0.02], args=(area_A, deaths + change_E), bounds=(0, np.inf)).x[0]
print(f"係数 [1/年]：b = {b:.4f}, d = {d:.4f}, u = {u:.4f}, v = {v:.4f}")
```

% output:age_rates
```text
係数 [1/年]：b = 0.0133, d = 0.0416, u = 0.0729, v = 0.0216
```

### 年齢別人口の予測と検証

推定した係数と2000年の観測値を初期条件に使い，微分方程式を数値的に解いて $C(t),A(t),E(t)$ を求める．2011年以降も同じ係数を使い，将来の出生数・死亡数は各時刻の解 $A(t),E(t)$ から求める．

% cell:age_predict
```python
def age_rhs(t, state):
    C, A, E = state
    return [b * A - u * C, u * C - v * A, v * A - d * E]

common = population.loc[population["year"].between(2000, 2020)]
years_age = common["year"].to_numpy()
t_age = years_age - 2000
observed = common["total_population_thousand"].to_numpy() / 10
sol = solve_ivp(age_rhs, (0, 20), initial, t_eval=t_age, rtol=1e-8, atol=1e-7)
N_age = sol.y.sum(axis=0)  # 各年の3区分の合計
```

基本モデルも同じ2000年の初期人口から計算し，2000〜2010年の総人口だけで増加率を推定し直す．両モデルの総人口を同じ観測年で比較する．

% cell:age_report
```python
train = years_age <= 2010
valid = years_age > 2010
base = least_squares(residuals_exponential, [0.01],
                     args=(t_age, observed, initial.sum(), train), bounds=([0.0], [0.2]))
N_base = predict_exponential(base.x, t_age, initial.sum())
for label, values in [("指数成長", N_base), ("年齢3区分", N_age)]:
    print(f"{label}：訓練期間のRMSE {rmse(values[train], observed[train]):.1f} 万人，"
          f"検証期間のRMSE {rmse(values[valid], observed[valid]):.1f} 万人")
```

% output:age_report
```text
指数成長：訓練期間のRMSE 21.4 万人，検証期間のRMSE 229.5 万人
年齢3区分：訓練期間のRMSE 45.6 万人，検証期間のRMSE 117.3 万人
```

観測人口に両モデルを重ね，検証期間の増減の向きと誤差を読む．

% cell:age_plot
```python
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(years_age, observed, marker="o", linestyle="none", color="black", markersize=4, label="観測人口")
ax.plot(years_age, N_base, label="指数成長")
ax.plot(years_age, N_age, label="年齢3区分")
ax.axvspan(2011, 2020, color="gray", alpha=0.15, label="検証期間")
ax.set(title="年齢構成を使った総人口の予測", xlabel="年", ylabel="総人口 [万人]",
       xticks=[2000, 2005, 2010, 2015, 2020])
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "age_structure_forecast.png", dpi=150)
plt.show()
```

![指数成長モデルは増加を続け，年齢3区分モデルは人口減少に転じる．検証期間後半では減少幅を過大に予測している．](figs/12/age_structure_forecast.png)

年齢3区分モデルは人口減少への転換を表し，検証期間のRMSEを小さくした．ただし2020年には減少幅を過大に予測している．区分内の年齢構成や係数が時間とともに変わる可能性は，この近似に残る課題である．

````{note} 演習1：3区画モデルの推定と検証

2000〜2005年を訓練期間，2006〜2020年を検証期間として，年齢3区分モデルを計算する．

1. 本文の係数の推定コードを使い，2000年・2005年の年齢別人口と，その間の5年間の出生数・死亡者数から係数を求めよ．結果を`b_5y,d_5y,u_5y,v_5y`に保存し，<span style="color:red">4係数の推定値をNotebookに出力せよ</span>．人口の時間積分は，二つの観測時点を結ぶ台形の面積で近似し，本文の`residuals_count`と`least_squares`を用いよ．
2. 求めた係数を使う右辺を`age_rhs_5y`として定義せよ．係数を固定し，本文と同じ2000年の初期値から2020年まで計算した総人口を`N_5y`に保存せよ．本文の`rmse`による計算を使い，<span style="color:red">訓練期間と検証期間のRMSEを比較表としてNotebookに出力せよ</span>．
3. 本文の描画コードを使い，観測人口`observed`と予測人口`N_5y`を重ねよ．2006〜2020年の検証期間を背景色で区別し，<span style="color:red">総人口の比較図をNotebookに出力せよ</span>．

````

````{visible-answer} 演習1の解答例

**1．5年間のデータによる推定**

本文で作成した配列から最初の5年区間を選び，同じ残差関数と推定コードを使う．

% cell:age_ex1_fit
```{code-block} python
:emphasize-lines: 1-3
:class: code-focus

groups_5y = groups[:2]
births_5y = births[:1]
deaths_5y = deaths[:1]
area_C_5y, area_A_5y, area_E_5y = (5 * (groups_5y[:-1] + groups_5y[1:]) / 2).T
change_C_5y = np.diff(groups_5y[:, 0])
change_E_5y = np.diff(groups_5y[:, 2])
b_5y = least_squares(residuals_count, [0.01], args=(area_A_5y, births_5y), bounds=(0, np.inf)).x[0]
d_5y = least_squares(residuals_count, [0.04], args=(area_E_5y, deaths_5y), bounds=(0, np.inf)).x[0]
u_5y = least_squares(residuals_count, [0.07], args=(area_C_5y, births_5y - change_C_5y), bounds=(0, np.inf)).x[0]
v_5y = least_squares(residuals_count, [0.02], args=(area_A_5y, deaths_5y + change_E_5y), bounds=(0, np.inf)).x[0]
print(f"係数 [1/年]：b = {b_5y:.4f}, d = {d_5y:.4f}, u = {u_5y:.4f}, v = {v_5y:.4f}")
```

本文は2区間の残差の2乗和を最小にし，この演習は最初の1区間の値に一致する係数を求めている．

% output:age_ex1_fit
```text
係数 [1/年]：b = 0.0134, d = 0.0424, u = 0.0735, v = 0.0206
```

**2．係数を固定した予測と検証**

本文と同じ右辺の式に5年間から求めた係数を入れ，3区画の人口を計算する．初期値は2000年のままとし，総人口を各年の3区画の合計で求める．

% cell:age_ex1_predict
```python
def age_rhs_5y(t, state):
    C, A, E = state
    return [b_5y * A - u_5y * C, u_5y * C - v_5y * A, v_5y * A - d_5y * E]

sol_5y = solve_ivp(age_rhs_5y, (0, 20), initial, t_eval=t_age, rtol=1e-8, atol=1e-7)
N_5y = sol_5y.y.sum(axis=0)
```

観測年の条件を変更し，推定に使った期間と，その後の期間のRMSEを分けて求める．

% cell:age_ex1_report
```{code-block} python
:emphasize-lines: 1-2
:class: code-focus

train_5y = years_age <= 2005
valid_5y = years_age > 2005
comparison_5y = pd.DataFrame({
    "モデル": ["年齢3区分"],
    "訓練期間のRMSE": [rmse(N_5y[train_5y], observed[train_5y])],
    "検証期間のRMSE": [rmse(N_5y[valid_5y], observed[valid_5y])],
})
print("RMSEの単位：万人")
print(comparison_5y.round(1).to_string(index=False))
```

% output:age_ex1_report
```text
RMSEの単位：万人
  モデル  訓練期間のRMSE  検証期間のRMSE
年齢3区分       22.1       75.5
```

**3．観測人口と予測人口の比較**

本文の描画コードで，モデルの計算値を`N_5y`，背景色を付ける期間を2006〜2020年に変更する．

% cell:age_ex1_plot
```{code-block} python
:emphasize-lines: 4
:class: code-focus

fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(years_age, observed, marker="o", linestyle="none", color="black", markersize=4, label="観測人口")
ax.plot(years_age, N_5y, label="年齢3区分（2005年までで推定）")
ax.axvspan(2006, 2020, color="gray", alpha=0.15, label="検証期間")
ax.set(title="5年間のデータから推定した総人口の予測", xlabel="年", ylabel="総人口 [万人]",
       xticks=[2000, 2005, 2010, 2015, 2020])
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise1_validation.png", dpi=150)
plt.show()
```

![2000〜2005年のデータで推定した年齢3区分モデルと観測人口の比較．背景色は2006〜2020年の検証期間を表す](figs/12/exercise1_validation.png)

検証期間の人口は係数の推定に使わず，固定したモデルの予測との比較に使う．訓練期間の当てはまりと，将来への予測の誤差を分けて評価している．

````

## まとめ

- **分析の流れ**：問いとデータを定め，仮定を式にし，訓練期間で推定して未使用期間で検証する．
- **追加データによる改良**：年齢別人口と出生・死亡の観測から区分間の移行と増減を推定し，3区分の合計で総人口を予測する．基本モデルも共通期間で推定し直し，RMSEを比較する．
- **レポートの作成**：出典・仮定・式・コード・図表・考察を対応させ，第三者が再実行できる形にまとめる．

## 学生アンケート回答のお願い

```{tip} 学生アンケート
- [https://forms.cloud.microsoft/r/BX3gAWf5sd](https://forms.cloud.microsoft/r/BX3gAWf5sd)にアクセスしてアンケートに回答して下さい．
- 回答内容は個人が特定されないように注意して下さい．
- 本アンケートは文部科学省が実施する「全国学生調査」の一環として実施され，全国の大学の教育の質の評価のために利用されます．
```

## 課題

````{warning} 課題1：年齢構成による将来人口の比較

年齢3区分モデルの初期条件を変更し，その影響を20年間の人口の時間変化で調べる．係数と計算期間は本文と同じにする．

1. 2000年の15〜64歳人口を100万人減らし，65歳以上人口を100万人増やした初期値`initial_older`を設定せよ．本文の`solve_ivp`による計算を実行し，結果の総人口を`N_older`に保存せよ．本文の`N_age`と重ね，<span style="color:red">二つの初期条件による総人口の比較図をNotebookに出力せよ</span>．
2. 比較図とモデルの式に基づき，<span style="color:red">初期の総人口が同じでも予測が変わる理由を，出生と死亡の項を用いて2文程度でREADMEに説明せよ</span>．

````

````{visible-answer} 課題1の解答例

**1．総人口の比較図**

本文の計算コードの初期値を変更し，年齢3区分の人数の合計を求める．

% cell:hw_calc
```{code-block} python
:emphasize-lines: 1
:class: code-focus

initial_older = [initial[0], initial[1] - 100, initial[2] + 100]
sol_older = solve_ivp(age_rhs, (0, 20), initial_older, t_eval=t_age, rtol=1e-8, atol=1e-7)
N_older = sol_older.y.sum(axis=0)
```

本文の人口の描画コードを使い，二つの条件による計算結果を重ねる．

% cell:hw_plot
```python
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(years_age, N_age, label="2000年の年齢構成")
ax.plot(years_age, N_older, label="15〜64歳から65歳以上へ100万人移した条件")
ax.set(title="初期の年齢構成による総人口の比較", xlabel="年", ylabel="総人口 [万人]",
       xticks=[2000, 2005, 2010, 2015, 2020])
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework_age_comparison.png", dpi=150)
plt.show()
```

![初期総人口を保って65歳以上を増やした条件では，20年後の総人口も基本条件より少なくなる](figs/12/homework_age_comparison.png)

**2．予測が変わる理由**

15〜64歳人口を減らし65歳以上人口を増やすと，初期の出生による増加 $bA$ が小さくなり，死亡による減少 $dE$ が大きくなる．初期の総人口が等しくても，区分ごとの人数がその後の出生・死亡と加齢による移行に影響し，総人口の時間変化に差が生じる．

````

````{warning} 課題2：人口を増やす対策とモデルの改良

少子高齢化の進む日本の人口を増やすための対策と，その効果を調べるモデルの変更を考える．次の設問に答えよ．

1. 対策を一つ選び，<span style="color:red">どのような対策が良いと考えるか，人口の増加につながると考える理由とともにREADMEに記せ</span>．
2. <span style="color:red">その効果を検証するためのモデルの変更案をREADMEに記せ</span>．本文の3区画モデルを基に，変更する係数や項，必要な追加データ，効果を評価するために比較する量を示せ．

````

````{visible-answer} 課題2の解答例

**1．対策とその理由**

子どもを持つことを希望する人の育児負担を軽減する対策として，保育サービスの利用支援を提案する．希望する出産を実現しやすくすることで出生数が増える可能性を考え，出生による人口の増加に結び付ける．

**2．モデルの変更と評価方法**

対策が出生に関わる係数を増やすという仮定を置き，一定の $b$ を時間に依存する $b(t)$ に変更する．本文で推定した係数を $b_0$ ，施策の導入時刻を $t_s$ （2000年10月1日からの経過年数），係数の増加量を $\Delta b>0$ （1/年）とすると，例えば次のように表せる．

$$
b(t)=
\begin{cases}
b_0 & (t<t_s),\\
b_0+\Delta b & (t\geq t_s).
\end{cases}
$$

変更したモデルは次のとおりである．

$$
\frac{dC}{dt}=b(t)A-uC,\qquad
\frac{dA}{dt}=uC-vA,\qquad
\frac{dE}{dt}=vA-dE.
$$

- **必要なデータ**：施策の実施時期・保育サービスの利用状況と，出生数・年齢別人口をそろえる．導入前後と条件の近い未導入地域のデータを比較し，出生に関わる係数の変化量を推定する．所得や人口移動など，同時に変化した要因も確認する．
- **モデルでの比較**：同じ初期人口・初期年齢構成・計算期間で， $b(t)=b_0$ とする場合と，施策の導入後に係数が変わる場合を計算し，総人口 $N(t)$ と出生数を比較する．さらに $\dfrac{dN}{dt}=b(t)A-dE$ が正になるかを調べ，人口が増加に転じる条件を検討する．
- **結果の解釈**：係数を変えた計算は，仮定した効果の下での人口推移を示す．施策が係数をどの程度変えるかは，追加データから推定して確かめる必要がある．

出生などの仮定を変えて将来人口への影響を調べる例として，国立社会保障・人口問題研究所の[条件付推計](https://www.ipss.go.jp/pp-zenkoku/j/zenkoku2023/db_zenkoku2023/db_zenkoku2023jokentsukikekka.html)も参照できる．

````

### 提出先・期限

- 提出場所：WebClass「第12回課題」．
- 提出物：`README.md`とNotebookファイル`validation.ipynb`．
- 提出期限：2026年12月26日(土)23:59．

## 最終レポートの案内

最終レポートでは，**各自で取得したデータから数理モデルを構築し，推定・検証・追加データによる改良まで実施する**．冬休み中から，次の手順で分析を進めること．

### 作業ファイルの準備

最終レポート用の作業フォルダを作成する．データはこれまでと共通の`~/applied_programming_ii/data/`に保存する．

```bash
mkdir -p ~/applied_programming_ii/13/notebooks
mkdir -p ~/applied_programming_ii/13/reports/figures
```

- **分析用Notebook**：`13/notebooks/report.ipynb`を作成し，データの確認，モデルの定義，推定，描画の順にコードを置く．
- **計画書**：`13/plan.md`に，調べたい問い，使用データ，微分方程式，推定するパラメタ，訓練期間と検証期間，改良の候補を箇条書きでまとめる．分析の進行に合わせて更新し，各自で保管する．提出は不要である．
- **データの入手記録**：`13/data_sources.md`に，提供機関，データ名，URL，取得日，利用条件と，ダウンロード・前処理の手順を記す．

### データ取得からモデルの改良までの手順

1. **題材の選択とデータ取得**：何の時間変化を説明・予測したいかを1文で定め，対応するオープンデータを各自で取得せよ．列名，単位，期間，欠損値を確認し，時系列を描け．授業で扱った題材でも，地域や期間などを自分で選び直してよい．

2. **基本モデルの構築**：状態変数，仮定，各項の意味を定め，時間変化を常微分方程式で表せ．観測量との対応，初期条件，固定する値と推定するパラメタを整理せよ．まずは既習のモデルを参考に，少数のパラメタを持つモデルから始める．

3. **パラメタ推定と検証**：データを時間順に訓練期間と検証期間に分け，訓練期間だけでパラメタを推定せよ．推定値を固定して検証期間まで計算し，両期間のRMSEを求めよ．観測量と計算結果を重ねた図，残差の時系列も作成せよ．

4. **改良方針と必要なデータの検討**：訓練期間の残差や現象についての知識を根拠に，基本モデルで省いた要因を一つ選べ．その要因を式のどこに組み込むか，推定する係数とそのために必要なデータを具体化せよ．

5. **追加データの取得と再推定**：改良に必要な追加の実測データを1種類以上取得し，期間・単位をそろえてモデルの計算や係数の推定に使え．改良モデルのパラメタも訓練期間だけで推定せよ．今回の人口の例では，総人口に加えて年齢別人口と出生・死亡数を取得し，年齢3区分の収支から係数を推定した．

6. **改良前後の比較と考察**：同じ観測量・単位・訓練期間・検証期間・評価時点で，両モデルのRMSEと図を比較せよ．検証期間のRMSEについて，基本モデルの値から改良モデルの値を引いた差を求めよ．誤差が小さくなったかを述べ，結果とその理由をまとめよ．RMSEが低下しなかった場合も，実施した改良と限界を報告する．

**改良方針は訓練期間の分析から定め，検証期間はその評価に使う**．検証結果を見てモデルを繰り返し選び直した場合は，選択に使っていない別の期間を確保して最終比較を行う．

### 冬休み中の進め方

まずは**データの読み込み・時系列の描画・基本モデルの推定**まで動かし，改良に必要な追加データの入手先を確認すること．その後，追加データの取得と改良モデルの実装へ進む．計算結果と，仮定や式を変更した理由をNotebookに残しておくと，レポート本文を整理しやすい．

題材とデータの候補は[補助教材B](B_related_models.md)，自分のデータで読み込みから推定・検証まで進めるコード例は[補助教材C](C_report_workflow.md)を参照すること．

**提出物・構成・期限などの詳細は，第13回講義ノートを参照すること．** 第13回は対面での講義は実施せず，各自で講義ノートを読んで分析とレポート作成を進める．
