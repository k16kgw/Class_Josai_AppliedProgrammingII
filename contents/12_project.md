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

% 105分の目安：準備・分析の全体像10分，既習の人口モデル20分，年齢構成を使う改良例35分，演習1に10分，題材選択・執筆・課題説明25分，まとめ・質問5分．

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

## 演習1：初期の年齢構成と人口増減

1. 初期の総人口の変化率の差（万人/年）：

## 課題：年齢構成による将来人口の比較

1. （Notebookに二つの初期条件による総人口の比較図を出力）
2. 予測が変わる理由：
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

例えば`year=2001`の出生数は2000年10月〜2001年9月の合計である．**2001〜2010年の10行を足すと，2000年10月から2010年9月までの10年間の出生数**になる．死亡者数も同じ期間で合計し，単位を万人へ換算する．

% cell:age_data
```python
age = pd.read_csv(DATA_DIR / "population_japan_age_groups.csv")
groups = age[["age_0_14_thousand", "age_15_64_thousand", "age_65_plus_thousand"]].to_numpy() / 10
initial = groups[0]  # 2000年の C, A, E
vital = pd.read_csv(DATA_DIR / "population_japan_births_deaths.csv")
train_vital = vital.loc[vital["year"].between(2001, 2010)]  # 2000年10月〜2010年9月
births = train_vital["births_thousand"].sum() / 10
deaths = train_vital["deaths_thousand"].sum() / 10
print(age.to_string(index=False))
print(f"10年間の合計：出生 {births:.1f} 万人，死亡 {deaths:.1f} 万人")
```

% output:age_data
```text
year  age_0_14_thousand  age_15_64_thousand  age_65_plus_thousand
 2000              18505               86380                 22041
 2005              17585               84422                 25761
 2010              16839               81735                 29484
10年間の合計：出生 1118.3 万人，死亡 1074.2 万人
```

モデルの $bA(t)$ は，単位時間当たりの出生数（万人/年）である．これを時間について積分すると，その期間の出生数（万人）になる．観測した10年間の出生数・死亡者数を $B_{10},D_{10}$ とすると，対応は次のとおりである．

$$
B_{10}\simeq\int_0^{10}bA(t)\,dt=b\int_0^{10}A(t)\,dt,\qquad
D_{10}\simeq d\int_0^{10}E(t)\,dt.
$$

観測合計をモデルの積分に合わせ， $b=B_{10}/\int_0^{10}A(t)\,dt$ として求める． $d$ も同様である．加齢による移行の累計は収支から求め， $C$ から出た人数を $C(0)+B_{10}-C(10)$ ， $A$ から $E$ へ入った人数を $E(10)-E(0)+D_{10}$ とする．

区分ごとの人口を観測年の間で直線補間し，5年ごとの台形の面積を足して人口の時間積分（万人・年）を求める．

% cell:age_rates
```python
first, middle, last = groups  # 2000年，2005年，2010年
area_C, area_A, area_E = 5 * (first + middle) / 2 + 5 * (middle + last) / 2
b = births / area_A
d = deaths / area_E
u = (first[0] + births - last[0]) / area_C
v = (last[2] - first[2] + deaths) / area_A
print(f"係数 [1/年]：b = {b:.4f}, d = {d:.4f}, u = {u:.4f}, v = {v:.4f}")
```

% output:age_rates
```text
係数 [1/年]：b = 0.0133, d = 0.0417, u = 0.0729, v = 0.0216
```

### 年齢別人口の予測と検証

3区分とも2000年の観測値から計算を続ける．2011年以降も同じ係数を使い，将来の出生数・死亡数は各時刻の $A,E$ から求める．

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
年齢3区分：訓練期間のRMSE 46.5 万人，検証期間のRMSE 119.7 万人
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

````{note} 演習1：初期の年齢構成と人口増減

1. 2000年の総人口を保ったまま，15〜64歳を100万人減らし，65歳以上を100万人増やすと仮定する．係数を本文と同じにして，<span style="color:red">初期時刻の総人口の変化率がいくら変わるかを求めよ</span>．

````

````{visible-answer} 演習1の解答例

総人口の変化率は $bA-dE$ なので，変更後から変更前を引くと $-100(b+d)$ になる．出生による増加が小さくなり，死亡による減少が大きくなる．本文で推定した係数を代入する．

% cell:age_ex1
```python
print(f"初期の変化率の差：{-100 * (b + d):.1f} 万人/年")
```

% output:age_ex1
```text
初期の変化率の差：-5.5 万人/年
```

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

````{warning} 課題：年齢構成による将来人口の比較

演習1の初期条件の変更を用い，その影響を20年間の人口の時間変化で調べる．係数と計算期間は本文と同じにする．

1. 2000年の15〜64歳人口を100万人減らし，65歳以上人口を100万人増やした初期値`initial_older`を設定せよ．本文の`solve_ivp`による計算を実行し，結果の総人口を`N_older`に保存せよ．本文の`N_age`と重ね，<span style="color:red">二つの初期条件による総人口の比較図をNotebookに出力せよ</span>．
2. 比較図とモデルの式に基づき，<span style="color:red">初期の総人口が同じでも予測が変わる理由を，出生と死亡の項を用いて2文程度でREADMEに説明せよ</span>．

````

````{visible-answer} 課題の解答例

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

### 提出先・期限

- 提出場所：WebClass「第12回課題」．
- 提出物：`README.md`とNotebookファイル`validation.ipynb`．
- 提出期限：2026年12月26日(土)23:59．

## 最終レポートの準備

第13回の対面での講義は実施せず，各自で最終レポートの準備を進める．実施条件と提出方法は[第13回の案内](13_report.md)で確認する．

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
| 改良 | 追加データの読み込みと時刻の対応，変更した式や入力 | 本講義の年齢3区分の例，[補助教材C](C_report_workflow.md) |

通し例では解析解から人口を計算した．解析解を使えないモデルでは，第7〜11回と同様に`solve_ivp`で状態を計算し，観測量へ対応させて残差を作る．**列名だけでなく，仮定・式・初期条件・観測量との対応も変更する**．

### 作業計画

まず基本データと追加データの入手先を確認し，基本モデルの図を1枚作る．その後，次の順に作業を進める．

1. データの確認と前処理を行い，出典・単位・加工方法を記録する．
2. 基本モデルを定義し，訓練期間で推定して検証期間のRMSEと残差を求める．
3. 訓練期間の残差や現象についての知識から改良方針を定め，追加データを取得してモデルへ組み込む．
4. 改良後も訓練期間だけで推定し，共通の検証期間で誤差を比較する．
5. 式・コード・図表・説明の対応を確認して本文へまとめる．

計画書は[第13回の雛形](13_report.md)を使い，各自の作業用として作成・保管する．**計画書の提出は不要である**．分析の途中で方針を変えた場合は，変更した点と理由を残す．

## 最終レポートの説明と提出案内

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

通し例なら，Logisticモデルの検証期間のRMSEが指数成長モデルより小さいことは結果である．年齢3区分モデルで人口減少への転換が生じた理由を，出生による増加と死亡による減少の大きさから説明することは考察に当たる．

最終レポートの考察では，改良案を選んだ根拠に加え，検証期間の具体的な一時点における観測値・両モデルの計算値・絶対誤差を，全期間のRMSEの変化と照らして解釈する．記載する項目は[第13回の比較条件](13_report.md#report-analysis-conditions)を参照する．

### 再実行と提出物

Notebookのカーネルを再起動し，上から順に実行して，同じ図と値が得られることを確かめる．本文とコードで，モデルの式・係数・初期条件・単位・期間を一致させる．

最終レポートは本文，再現用コード，データの入手手順，利用条件に応じたデータをまとめる．本文の形式，ファイル名，提出先，締切は[第13回の提出案内](13_report.md)に従う．自分のデータで手順を追うためのコード例は[補助教材C](C_report_workflow.md)を使う．
