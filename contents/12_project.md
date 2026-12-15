---
downloads:
  - file: ../data/population_japan.csv
    filename: population_japan.csv
    title: population_japan.csv
  - file: ../data/population_japan_births_deaths.csv
    filename: population_japan_births_deaths.csv
    title: 日本の出生数・死亡数（CSV）
---

# 第12回　データ分析の総括と最終レポートの進め方

### 今回の位置付け

今回は，**追加の実測データをモデルに組み込み，改良前後を定量的に比較する**．第1〜11回の分析手順を整理したうえで，出生数・死亡数の変化もモデル化して人口を予測する例を実施し，最終レポートの進め方へつなげる．

- **分析の振り返り**：人口，ダム，タンク，感染症の例で，何を入力し，何を計算し，何と比較したかを確認する．
- **新しい内容**：出生数・死亡数の変化を訓練期間から推定し，それらの将来値を使う人口の収支モデルを基本モデルと比較する．
- **レポートへの接続**：同じ手順を自分の題材へ適用し，必要なデータ・計算・図表を準備する．

### 到達目標

- **分析手順**：研究質問・データ・仮定・モデル・推定・検証の対応を説明できる．
- **コードの再利用**：既習のコードから，自分の題材で変更する箇所を選べる．
- **追加データによる改良**：出生数・死亡数の将来値を入力する人口モデルを計算し，改良前後のRMSEと残差を比較できる．
- **結果の解釈**：訓練期間だけで決めたモデルによる予測として，改善の範囲と残った誤差を説明できる．

% 105分の目安：準備・分析の全体像10分，既習の人口モデル20分，演習1に10分，出生・死亡を使う改良例35分，演習2に10分，題材選択・執筆・課題説明15分，まとめ・質問5分．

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
│   ├── population_japan.csv
│   └── population_japan_births_deaths.csv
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

## 演習2：補正項の有無の比較

1. （Notebookに比較表を出力）
2. 補正項を加える理由：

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

| 段階 | 行うこと | 残すもの | 参照する回 |
| --- | --- | --- | --- |
| 現象と問い | 対象・期間・説明したい変化を決める | 具体的な研究質問 | [第1回](1_modeling.md) |
| データの確認 | 列，単位，欠損，観測時刻，集計方法を確認する | 出典と前処理の記録，時系列図 | [補助教材A](A_data_preprocessing.md) |
| 仮定と立式 | 増加・減少・移動を変化率として表す | 微分方程式，各項の意味 | [第4回](4_logistic.md)・[第6回](6_reservoir_balance.md) |
| 計算 | 初期条件を与え，観測時刻で解を求める | 計算方法と推定前の図 | [第2回](2_ode_simulation.md) |
| 推定 | 訓練期間の残差を小さくする係数を求める | 目的関数，探索条件，推定値 | [第5回](5_parameter_sweep.md)・[第7回](7_parameter_estimation.md) |
| 検証 | 係数を固定して未使用期間の観測量を計算する | 期間別のRMSE，残差の図 | [第7回](7_parameter_estimation.md) |
| 改良と再評価 | 省いた要因を追加データで表し，同じ条件で比較する | 改良した式とデータ，改良前後の指標 | 今回の新しい内容 |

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

### 改良方針と追加データ

一定の正の増加率を仮定したモデルでは，人口減少への転換を表せない．**人口の変化を出生・死亡・移動などの収支に分け，出生数・死亡数の実測データからそれぞれの変化を推定し，将来値を人口モデルの外部入力にする**．

使うのは総務省統計局[人口推計2024年の結果の概要](https://www.stat.go.jp/data/jinsui/2024np/pdf/2024gaiyou.pdf)の第2表から作成した`population_japan_births_deaths.csv`である．出典・加工方法は[授業用データ一覧](../data/README.md#population-births-deaths-data)に示す．

| 列 | 内容 | 単位・時点 |
| --- | --- | --- |
| `year` | 集計期間の終了年 | 例えば2001は2000年10月〜2001年9月 |
| `births_thousand` | その期間の出生児数 | 千人 |
| `deaths_thousand` | その期間の死亡者数 | 千人 |

追加データは外国人を含む総人口に対応し，人口データの10月1日から次の10月1日までの変化と期間をそろえられる．CSVには2001〜2020年の20区間を収録した．**比較対象の人口は2000〜2020年にそろえ，基本モデルもこの期間で推定し直す**．開始年は追加データの利用可能期間に合わせたものであり，2000年に人口の変化の仕組みが切り替わったという仮定は置かない．この比較で検証するのは，2000年以降のデータからその後を予測する性能である．

追加データを読み込み，先頭・末尾・欠損値を確認する．

% cell:vital_read
```python
vital = pd.read_csv(DATA_DIR / "population_japan_births_deaths.csv")
print(vital.head(2).to_string(index=False))
print(vital.tail(2).to_string(index=False))
print("欠損値の総数:", vital.isna().sum().sum())
```

% output:vital_read
```text
 year  births_thousand  deaths_thousand
 2001             1185              966
 2002             1176              981
 year  births_thousand  deaths_thousand
 2019              895             1380
 2020              871             1372
欠損値の総数: 0
```

人口の対象期間を選び直し，出生・死亡の人数を万人へ換算する．各区間の長さは1年なので，年間人数の数値をその区間の平均の変化率として使う．

% cell:common_data
```python
population_common = population.loc[(population["year"] >= 2000) & (population["year"] <= 2020)]
years_common = population_common["year"].values
t_common = (years_common - 2000).astype(float)
y_common = population_common["total_population_thousand"].values / 10
N0_common = y_common[0]
birth_rate = vital["births_thousand"].values / 10
death_rate = vital["deaths_thousand"].values / 10
print("人口の期間:", years_common[0], "〜", years_common[-1])
print("区間の終了年が一致:", np.array_equal(vital["year"].values, years_common[1:]))
```

- **コードの補足**：`np.array_equal`は二つの配列の形と各要素が一致するかを返す．出生・死亡の最初の行は，初期人口の翌年までの区間に対応する．

% output:common_data
```text
人口の期間: 2000 〜 2020
区間の終了年が一致: True
```

出生と死亡の変化を重ねて，人口が増加する要因と減少する要因の大きさを確認する．

% cell:vital_plot
```python
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(vital["year"], birth_rate, marker="o", label="出生")
ax.plot(vital["year"], death_rate, marker="o", label="死亡")
ax.set_title("人口の収支に使う追加データ")
ax.set_xlabel("集計終了年（前年10月〜当年9月）")
ax.set_ylabel("出生・死亡の年間平均 [万人/年]")
ax.set_xticks([2001, 2005, 2010, 2015, 2020])
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "births_deaths.png", dpi=150)
plt.show()
```

![人口モデルへの追加データとして使う出生数と死亡者数](figs/12/births_deaths.png)

### 出生・死亡を入力にする収支モデル

第6回の貯水量と同様に，人口の変化を増加・減少の収支として表す．出生と死亡をそれぞれ正・負の項にし，それ以外の寄与を一定の補正項にまとめる．

$$
\dfrac{dN}{dt}=B(t)-D(t)+m,\qquad N(0)=N_{0,\mathrm{common}}.
$$

- $t$ ：2000年10月1日からの経過年数（年）．
- $N(t),N_{0,\mathrm{common}}$ ：人口と2000年10月1日の初期人口（万人）．初期人口は観測値に固定する．
- $B(t),D(t)$ ：出生による増加と死亡による減少の大きさ（万人/年）．訓練期間の追加データからモデル化した値を与え，各1年区間で一定とする．区間ごとの解を連続につなぐ．
- $m$ ：出生・死亡以外の寄与をまとめた一定の補正項（万人/年）．訓練期間の人口から推定する．正負の両方を許す．

出生・死亡以外には，次の寄与がある．

- **社会増減**：入国者数から出国者数を引いた人数．
- **補間補正**：国勢調査間の人口推計と次の国勢調査人口との差を，各年に配分して調整すること．

このため，**推定した $m$ は移動だけでなく，人口推計の補正なども含めた寄与**として解釈する．

各区間内で右辺が一定なので，1年間の変化率を積分して翌年の人口を求められる． $t_i=i$ を各年10月1日の時刻， $B_i,D_i$ を区間 $[t_{i-1},t_i)$ の入力とすると，

$$
N(t_i)=N(t_{i-1})+(B_i-D_i+m)(t_i-t_{i-1}).
$$

ここで $i=1,\ldots,20$ は1年間の区間の番号である．この年間変化を初期人口に順に足し合わせる関数を用意する．後で求める出生・死亡のモデルの値を，この関数の入力に渡す．

% cell:balance_model
```python
def predict_balance(theta, t, birth_rate, death_rate, N0):
    m = theta[0]
    annual_change = (birth_rate - death_rate + m) * np.diff(t)
    return np.concatenate(([N0], N0 + np.cumsum(annual_change)))
```

````{dropdown} コードの補足：年間の変化の積み上げ

- `np.diff(t)`：隣り合う時刻の差を求める．今回はすべて1年である．
- `np.cumsum(annual_change)`：年間変化を，最初の区間から順に累積した配列を作る．
- `np.concatenate`：初期人口1点と，累積変化を加えた20点を結合する．入力の20区間に対し，人口は初期値を含む21時点で求まる．

````

### 出生・死亡の将来値の推定

**2010年までのデータで係数を決め，2011年以降の出生・死亡も予測する**．検証期間の人口・出生数・死亡数は，予測結果との比較に使う．訓練期間より後への外挿を，過去のデータで検証する構成である．統計は取得時点の改訂値を使い，観測年に基づいて期間を分ける．

第3回の指数関数と対数線形の最小二乗法を再利用する．出生・死亡の年間平均の変化率を，それぞれ次の指数関数で近似する．

$$
\widehat B_i=B_*e^{q_B u_i},\qquad
\widehat D_i=D_*e^{q_D u_i},\qquad u_i=t_{i-1}.
$$

- $u_i$ ：各1年区間の開始時刻（2000年10月1日からの経過年数）．
- $\widehat B_i,\widehat D_i$ ：各区間の出生・死亡についてモデルで求める入力（万人/年）．
- $B_*,D_*>0$ ：最初の区間の入力の大きさ（万人/年）．推定する．
- $q_B,q_D$ ：入力の変化の係数（1/年）．推定する．負なら減少，正なら増加を表す．

対数を取れば，例えば $\log\widehat B_i=\log B_*+q_Bu_i$ という一次式になる．**2001〜2010年の行だけ**を使い，傾きと切片を求める．期間は人口モデルの訓練期間と対応させる．

出生・死亡の対数に直線を当てはめ，推定した係数から全20区間の入力を計算する．

% cell:input_fit
```python
train_end_common = 2010
train_common = years_common <= train_end_common
valid_common = years_common > train_end_common
input_time = t_common[:-1]
input_train = vital["year"].values <= train_end_common
q_birth, a_birth = np.polyfit(input_time[input_train], np.log(birth_rate[input_train]), 1)
q_death, a_death = np.polyfit(input_time[input_train], np.log(death_rate[input_train]), 1)
birth_model = np.exp(a_birth + q_birth * input_time)
death_model = np.exp(a_death + q_death * input_time)
print(f"出生：B_* = {np.exp(a_birth):.2f} 万人/年，q_B = {q_birth:.4f} 1/年")
print(f"死亡：D_* = {np.exp(a_death):.2f} 万人/年，q_D = {q_death:.4f} 1/年")
```

- **コードの補足**：第3回の`np.polyfit(..., 1)`と同じく，対数を取った値に一次式を当てはめる．`input_train`で選んだ期間の値だけが係数の推定に使われる．

% output:input_fit
```text
出生：B_* = 116.62 万人/年，q_B = -0.0094 1/年
死亡：D_* = 96.80 万人/年，q_D = 0.0226 1/年
```

実測値とモデルの入力を重ね，訓練期間の当てはまりと検証期間への外挿を確認する．同じ量の実測値と計算値は同じ色で示す．

% cell:input_plot
```python
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(vital["year"], birth_rate, marker="o", linestyle="none", color="tab:blue", label="出生の実測値")
ax.plot(vital["year"], birth_model, color="tab:blue", label="出生のモデル")
ax.plot(vital["year"], death_rate, marker="o", linestyle="none", color="tab:orange", label="死亡の実測値")
ax.plot(vital["year"], death_model, color="tab:orange", label="死亡のモデル")
ax.axvspan(train_end_common, years_common[-1], color="gray", alpha=0.12, label="検証期間")
ax.set_title("訓練期間から推定した出生・死亡の将来値")
ax.set_xlabel("集計終了年（前年10月〜当年9月）")
ax.set_ylabel("出生・死亡の年間平均 [万人/年]")
ax.set_xticks([2001, 2005, 2010, 2015, 2020])
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "births_deaths_forecast.png", dpi=150)
plt.show()
```

![訓練期間だけで推定した出生・死亡のモデルと検証期間の実測値](figs/12/births_deaths_forecast.png)

### 共通期間での再推定

基本モデルは既習の指数成長モデルとする．両モデルの条件を次のようにそろえる．

| 条件 | 両モデルで共通の設定 |
| --- | --- |
| 初期条件 | 2000年10月1日の観測人口 |
| 訓練期間 | 2000〜2010年の人口11点 |
| 検証期間 | 2011〜2020年の人口10点 |
| 評価対象 | 同じ年の総人口，単位は万人 |
| 計算 | 2000年から続け，検証期間の人口で初期値を再設定しない |
| 使用するデータ | 人口・出生・死亡とも2010年までで係数を推定し，2011年以降の実測値は評価に使う |

改良モデルの残差関数も，計算した人口から観測人口を引き，訓練期間だけを取り出す形にする．

% cell:balance_residuals
```python
def residuals_balance(theta, t_obs, y_obs, N0, train_mask, birth_rate, death_rate):
    N_model = predict_balance(theta, t_obs, birth_rate, death_rate, N0)
    return (N_model - y_obs)[train_mask]
```

出生・死亡の推定値を入力にし，基本モデルの $r$ と改良モデルの $m$ を，それぞれ訓練期間の人口の残差から推定する．入力の係数も含め，ここで決めた値を検証期間には変更しない．出生・死亡のモデル化にも誤差があるので，推定した $m$ にはその誤差を補う寄与も含まれる．

% cell:balance_fit
```python
result_base = least_squares(residuals_exponential, [0.01],
                            args=(t_common, y_common, N0_common, train_common),
                            bounds=([0.0], [0.2]))
result_balance = least_squares(residuals_balance, [0.0],
                               args=(t_common, y_common, N0_common, train_common,
                                     birth_model, death_model))
theta_base = result_base.x
theta_balance = result_balance.x
print(f"基本モデルの r: {theta_base[0]:.6f} 1/年")
print(f"収支モデルの m: {theta_balance[0]:.2f} 万人/年")
```

- **コードの補足**：出生・死亡も訓練期間から推定したモデルの値を渡す．検証期間の実測値を変えても，推定係数と予測人口は変わらない．

% output:balance_fit
```text
基本モデルの r: 0.001132 1/年
収支モデルの m: 6.29 万人/年
```

### 改良前後のRMSEと残差

推定した係数を固定して，全期間の人口を計算する．

% cell:balance_predict
```python
N_base = predict_exponential(theta_base, t_common, N0_common)
N_balance = predict_balance(theta_balance, t_common, birth_model, death_model, N0_common)
```

本文の`rmse`関数を使い，両モデルを同じ期間で評価する．改善量は，検証期間の基本モデルのRMSEから改良モデルのRMSEを引いて求める．

% cell:balance_report
```python
comparison = pd.DataFrame({
    "モデル": ["指数成長", "出生・死亡も予測する収支モデル"],
    "訓練期間のRMSE": [rmse(N_base[train_common], y_common[train_common]),
                       rmse(N_balance[train_common], y_common[train_common])],
    "検証期間のRMSE": [rmse(N_base[valid_common], y_common[valid_common]),
                       rmse(N_balance[valid_common], y_common[valid_common])],
})
improvement = comparison.loc[0, "検証期間のRMSE"] - comparison.loc[1, "検証期間のRMSE"]
print("RMSEの単位：万人")
print(comparison.round(1).to_string(index=False))
print(f"検証期間のRMSEの改善量: {improvement:.1f} 万人")
print(f"2020年：観測 {y_common[-1]:.1f}，基本 {N_base[-1]:.1f}，改良 {N_balance[-1]:.1f} 万人")
print(f"2020年の絶対誤差：基本 {abs(N_base[-1] - y_common[-1]):.1f}，改良 {abs(N_balance[-1] - y_common[-1]):.1f} 万人")
```

% output:balance_report
```text
RMSEの単位：万人
            モデル  訓練期間のRMSE  検証期間のRMSE
           指数成長       21.4      229.5
出生・死亡も予測する収支モデル        7.2       43.1
検証期間のRMSEの改善量: 186.4 万人
2020年：観測 12614.6，基本 12983.2，改良 12532.8 万人
2020年の絶対誤差：基本 368.6，改良 81.8 万人
```

人口と残差を上下に並べ，人口減少の再現と，残っている誤差の傾向を確認する．

% cell:balance_plot
```python
fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
axes[0].plot(years_common, y_common, marker="o", linestyle="none", color="black", label="観測人口")
axes[0].plot(years_common, N_base, color="tab:blue", label="指数成長")
axes[0].plot(years_common, N_balance, color="tab:orange", label="出生・死亡も予測する収支モデル")
axes[0].set_title("追加データによる人口モデルの改良")
axes[0].set_ylabel("人口 [万人]")
axes[1].plot(years_common, N_base - y_common, color="tab:blue", label="指数成長")
axes[1].plot(years_common, N_balance - y_common, color="tab:orange", label="出生・死亡も予測する収支モデル")
axes[1].axhline(0, color="black", linewidth=0.8)
axes[1].set_xlabel("年")
axes[1].set_ylabel("残差 [万人]")
axes[1].set_xticks([2000, 2005, 2010, 2015, 2020])
for ax in axes:
    ax.axvspan(train_end_common, years_common[-1], color="gray", alpha=0.12, label="検証期間")
    ax.grid(True)
    ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "population_improvement.png", dpi=150)
plt.show()
```

![出生と死亡の予測値を入力した人口モデルと基本モデルの人口・残差の比較](figs/12/population_improvement.png)

- **改善した点**：出生・死亡の変化を入力することで人口減少を表せるようになり，検証期間のRMSEは229.5万人から43.1万人へ小さくなった．2020年の絶対誤差も368.6万人から81.8万人へ小さくなった．
- **残った課題**：後半には人口を過小に予測している．出生・死亡の入力の予測誤差と，移動などの寄与を一定の $m$ とした仮定の両方が，誤差の要因となる．
- **評価した範囲**：2010年までの人口・出生・死亡から，2011〜2020年の人口を予測する性能である．出生・死亡の傾向と補正項が今後も続くという仮定に基づく予測であり，年齢構成や社会状況の変化に応じて精度は変わる．

人口推計自体の作成にも出生・死亡の統計が使われるため，入力と評価対象は資料の作成過程で関係している．**今回の改善は，訓練期間から推定した人口収支の変化を予測に反映した効果**として解釈する．検証期間の実測値はどの係数の推定にも使っていない．

### 自分の題材での比較条件

追加データで期間が短くなる場合は，今回のように**基本モデルも共通期間で推定し直す**．両モデルの観測量・単位・初期条件・評価時点をそろえ，追加データを何の入力や係数に使ったかを明示する．追加データの候補は[補助教材B](B_related_models.md)でも確認できる．

検証結果を見ながらモデルを繰り返し選び直した場合は，その期間も選択に使ったことになる．選択に使っていない期間を確保して最終比較を行う．詳しい条件は[第13回](13_report.md#report-analysis-conditions)を参照する．

````{note} 演習2：補正項の有無の比較

次の設問に答えよ．期間・出生と死亡の予測値・初期人口は本文と同じにする．

1. 収支モデルの補正項を $m=0$ とした人口を計算し，本文で推定した $m$ を使う場合と比べよ．本文のRMSEの計算を組み合わせ，<span style="color:red">補正なし・補正ありの訓練期間と検証期間のRMSEをNotebookに比較表として出力せよ</span>．
2. 人口が出生・死亡以外の要因でも変化することを踏まえ，<span style="color:red">補正項を加える理由を2文程度でREADMEに記せ</span>．

````

````{visible-answer} 演習2の解答例

**1．補正の有無による比較表**

本文の`predict_balance`に渡す係数を0に変え，補正なしの人口を計算する．

% cell:ex2_predict
```{code-block} python
:emphasize-lines: 1
:class: code-focus

N_uncorrected = predict_balance([0.0], t_common, birth_model, death_model, N0_common)
```

本文と同じRMSEの計算を，補正なし・補正ありの人口に適用する．

% cell:ex2_report
```python
comparison = pd.DataFrame({
    "モデル": ["補正なし", "訓練期間で補正"],
    "訓練期間のRMSE": [rmse(N_uncorrected[train_common], y_common[train_common]),
                       rmse(N_balance[train_common], y_common[train_common])],
    "検証期間のRMSE": [rmse(N_uncorrected[valid_common], y_common[valid_common]),
                       rmse(N_balance[valid_common], y_common[valid_common])],
})
print("RMSEの単位：万人")
print(comparison.round(1).to_string(index=False))
```

% output:ex2_report
```text
RMSEの単位：万人
    モデル  訓練期間のRMSE  検証期間のRMSE
   補正なし       37.9      129.9
訓練期間で補正        7.2       43.1
```

**2．補正項を加える理由**

出生と死亡を積み上げただけでは，人口移動や人口推計の補間補正による変化が残る．訓練期間で一定の補正項を推定すると，それらの寄与を平均的に補える．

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
| 改良 | 追加データの読み込みと時刻の対応，変更した式や入力 | 本講義の出生・死亡の例，[補助教材C](C_report_workflow.md) |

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
- **追加データによる改良**：出生数・死亡数の変化も訓練期間から推定し，それらの将来値を使って人口を予測する．基本モデルも共通期間で推定し直し，RMSE・残差を比較する．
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
- **推定と検証の候補**：追加データとそろう2000〜2020年を使い，2000〜2010年を訓練期間，2011〜2020年を検証期間とする．初期人口は2000年の値に固定する．
- **追加データと使い方**：総務省統計局「人口推計2024年の結果の概要」第2表の出生児数・死亡者数を，人口の収支式の入力に使う．本文で取得したCSVは前年10月〜当年9月の集計なので，総人口の観測基準日と対応する．出生・死亡の変化も訓練期間から推定し，その将来値を人口モデルへ入力して検証する．

この例はデータ確認と分析方針の書き方を示している．最終レポートでは，追加データの取得・モデルへの組み込み・再推定・検証まで進める．題材とデータに関する実施条件は[第13回](13_report.md)に従う．

````

### 提出先・期限

- 提出場所：WebClass「第12回課題」．
- 提出物：`README.md`とNotebookファイル`validation.ipynb`．
- 提出期限：2026年12月26日(土)23:59．
