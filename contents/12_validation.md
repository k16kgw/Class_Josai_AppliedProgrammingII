---
downloads:
  - file: ../data/population_japan.csv
    filename: population_japan.csv
    title: population_japan.csv
---

# 第12回　モデルの検証と発展

### 今回の位置付け

1. 現象の理解
2. 仮定の設定
3. 数理モデルの構築
4. 数値シミュレーション
5. <span style="color:red">データとの比較</span>
6. パラメタ推定
7. <span style="color:red">モデルの検証と改善</span>

- **第7回**：推定期間と未使用期間を分け，パラメタを固定して評価した．
- **第10・11回**：相互作用や区画間移動の仮定を式にした．
- **第12回**：人口データに題材を絞り，誤差と仮定の対応を確認して最終レポートへつなぐ．

### 到達目標

今回は**推定に使った期間と使わなかった期間の評価**をまとめ，**モデルの仮定の変更**を検討する．

- **比較条件**：初期条件・データの単位・評価期間をそろえ，複数モデルを比較できる．
- **診断**：RMSEと残差の偏りを併用し，誤差の大きさと系統的なずれを区別できる．
- **改善**：計算精度の変更とモデル構造の変更を区別し，追加の仮定を根拠とともに提案できる．

<!--
105分の目安：準備・既習モデル15分，同じ条件での推定と演習1に30分，残差と演習2に20分，数値誤差と演習3に20分，まとめ・課題説明10分，予備10分．発展課題は自主学習用．
-->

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
## 演習2：検証期間の残差の偏り
1. （Notebookに残差の平均を出力）
2. 偏りの意味：
## 演習3：数値誤差と観測値との差
1. （Notebookに二つの差を出力）
## 課題1：推定期間を延ばした比較
1. （Notebookに比較表を出力）
2. （Notebookに比較図を出力）
## 課題2：増加率の時間変化
1. （Notebookに関数と推定結果を記載）
2. （Notebookに比較表を出力）
3. （Notebookに比較図を出力）
4. 改善の評価と追加で必要な確認：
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
from scipy.optimize import least_squares

plt.rcParams["font.family"] = "Hiragino Sans"
PROJECT_DIR = Path.home() / "applied_programming_ii" / "12"
DATA_DIR = Path.home() / "applied_programming_ii" / "data"
FIGURE_DIR = PROJECT_DIR / "reports" / "figures"
FIGURE_DIR.mkdir(parents=True, exist_ok=True)
```

````

## 復習と比較条件

**同じ評価条件で，モデルごとの誤差を比べる**．第3・4回の二つの人口モデルを使う．

$$
\begin{aligned}
N'&=rN,&N_{\mathrm{exp}}(t)&=N_0e^{rt},\\
N'&=rN(1-N/K),&N_{\mathrm{log}}(t)&=\frac{K}{1+(K/N_0-1)e^{-rt}}.
\end{aligned}
$$

- $t$ ：1920年からの経過年数（年）．
- $N(t),N_0$ ：人口と1920年の初期人口（万人）． $N_0$ は観測値に固定する．
- $r>0$ ：一定の増加率（1/年）．両モデルで推定する．
- $K>N_0$ ：Logisticモデルの環境収容力（万人）．推定する．

### 人口データと既習関数

データを読み込み，時刻と人口の配列を準備する．

千人単位の人口を万人へ換算する．

<!-- cell:read -->
```python
population = pd.read_csv(DATA_DIR / "population_japan.csv")
years = population["year"].values
t_obs = (years - 1920).astype(float)
y_obs = population["total_population_thousand"].values / 10
N0 = y_obs[0]
print("期間:", years.min(), "〜", years.max())
print("観測点数:", len(years))
```

<!-- output:read -->
```text
期間: 1920 〜 2020
観測点数: 101
```

第3・4回の解析解を，係数の配列から計算する関数として用意する．

<!-- cell:models -->
```python
def predict_exponential(theta, t, N0):
    r = theta[0]
    return N0 * np.exp(r * t)


def predict_logistic(theta, t, N0):
    r, K = theta
    return K / (1 + (K / N0 - 1) * np.exp(-r * t))
```

## 推定期間と検証期間

- **訓練期間**：パラメタを推定するために使う期間．
- **検証期間**：推定に使わず，固定したパラメタによる計算を評価する期間．

基本条件は，1920〜1990年を訓練期間，1991〜2020年を検証期間とする．**検証期間の人口を初期条件に入れ直さず，1920年から計算を続ける**．第6回の観測値による初期値の再設定とは，評価している条件が異なる．

### 残差と推定の実装

残差関数では，計算値から観測値を引き，訓練期間だけを取り出す．

第7回と同じ構造の残差関数を，モデルごとに用意する．

<!-- cell:residuals -->
```python
def residuals_exponential(theta, t_obs, y_obs, N0, train_mask):
    return (predict_exponential(theta, t_obs, N0) - y_obs)[train_mask]


def residuals_logistic(theta, t_obs, y_obs, N0, train_mask):
    return (predict_logistic(theta, t_obs, N0) - y_obs)[train_mask]
```

推定に使う期間を指定し，二つのモデルを当てはめる．

<!-- cell:fit -->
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

### RMSEによる比較

観測点の番号を $i$，対象期間の観測点数を $n$，計算値を $N(t_i)$，観測値を $y_i$ とすると，

$$
\mathrm{RMSE}=\sqrt{\frac1n\sum_i\bigl(N(t_i)-y_i\bigr)^2}
$$

である．単位は人口と同じ万人となる．訓練期間・検証期間ごとに別々に計算する．

既習の表形式の表示で，同じ期間の指標を並べる．

<!-- cell:report -->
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

<!-- output:report -->
```text
訓練期間の終了年: 1990
     モデル  訓練期間のRMSE  検証期間のRMSE
    指数成長      233.1     3648.9
Logistic      141.0     2014.9
```

上段に人口，下段に残差を描き，検証期間へ背景色を付ける．

<!-- cell:base_plot -->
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

<!-- cell:ex1_fit -->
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

<!-- cell:ex1_report -->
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

<!-- output:ex1_report -->
```text
訓練期間の終了年: 1980
     モデル  訓練期間のRMSE  検証期間のRMSE
    指数成長      128.7     3645.5
Logistic      115.6     2705.6
```

**2．比較図**

本文の図を，新しい推定値と検証期間で描き直す．

<!-- cell:ex1_plot -->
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

## 残差の偏りとモデルの仮定

- **残差の偏り**：同じ符号の残差が一定期間続くなど，ずれに規則性があること．正の残差は過大な計算値，負の残差は過小な計算値を表す．
- **平均残差**：符号を残した残差の平均．二乗して大きさを評価するRMSEと併せて，過大・過小の傾向を見る．正負が打ち消し合うため，平均が0に近いだけで当てはまりがよいとは限らない．

以降の診断では基本条件へ戻し，比較の前提を固定する．

基本条件の推定を再実行する．

<!-- cell:reset -->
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

````{note} 演習2：検証期間の残差の偏り

1. 本文の残差の式を使い，検証期間における二つのモデルの<span style="color:red">平均残差を出力せよ</span>．変数名は`mean_error_exp,mean_error_log`とせよ．
2. 図と平均残差を併せて，<span style="color:red">計算値が観測値に対してどちらへ偏るかを説明せよ</span>．

````

````{visible-answer} 演習2の解答例

観測値との差を取り，検証期間だけの平均を求める．

<!-- cell:ex2_report -->
```python
mean_error_exp = np.mean((N_exp - y_obs)[valid_mask])
mean_error_log = np.mean((N_log - y_obs)[valid_mask])
print(f"指数成長の平均残差: {mean_error_exp:.1f} 万人")
print(f"Logisticの平均残差: {mean_error_log:.1f} 万人")
```

<!-- output:ex2_report -->
```text
指数成長の平均残差: 3266.6 万人
Logisticの平均残差: 1790.1 万人
```

**2．解釈**：この条件では両モデルとも平均残差が正となり，検証期間の人口を全体として過大に計算している．基本条件の図と照合して，後半に向けたずれの変化も確認する．

````

## 数値誤差と観測値との差

- **数値誤差**：微分方程式の解を数値計算で近似することによる差．解析解や許容誤差を変えた数値解と比較する．
- **観測値との差**：モデルの仮定，パラメタ，観測過程，数値計算などの影響を含む差．計算精度を上げたときに減る部分を確認してから，モデルの改善を検討する．

第4回の右辺と第2回の`solve_ivp`を使い，推定したLogisticモデルの数値解を求める．

同じ係数・初期条件で，解析解と数値解を比較する準備をする．

<!-- cell:numeric -->
```python
def logistic_rhs(t, N, r, K):
    return r * N * (1 - N / K)


sol = solve_ivp(logistic_rhs, (t_obs[0], t_obs[-1]), [N0],
                t_eval=t_obs, args=(theta_log[0], theta_log[1]), rtol=1e-8, atol=1e-7)
N_numeric = sol.y[0]
```

````{note} 演習3：数値誤差と観測値との差

1. `N_numeric,N_log,y_obs`を使い，<span style="color:red">数値解と解析解の最大差，解析解と観測値の最大差を出力せよ</span>．両者を同じ万人の単位で比較せよ．

````

````{visible-answer} 演習3の解答例

比較する二つの差を分けて計算する．

<!-- cell:ex3_report -->
```python
numerical_difference = np.max(np.abs(N_numeric - N_log))
data_difference = np.max(np.abs(N_log - y_obs))
print(f"数値解と解析解の最大差: {numerical_difference:.6f} 万人")
print(f"解析解と観測値の最大差: {data_difference:.1f} 万人")
```

<!-- output:ex3_report -->
```text
数値解と解析解の最大差: 0.000852 万人
解析解と観測値の最大差: 3486.5 万人
```

この条件では，数値解の近似による差は観測値との差に比べて十分小さい．さらに観測値へ近づけるには，モデルや推定・観測の仮定を検討する．

````

## まとめ

- **比較条件**：訓練・検証の期間，初期条件，観測量をそろえる．
- **診断**：RMSEで誤差の大きさ，残差で偏りや時間変化を調べる．
- **改善**：数値計算の精度とモデルの仮定を区別し，追加の係数やデータが必要な理由を示す．

最終レポートでは，データの出典・モデルの仮定・推定に使う期間・評価方法を一つの手順として記録する．

## 課題

````{warning} 課題1：推定期間を延ばした比較

1. 訓練期間を2000年まで，その後を検証期間として，本文の推定と指標の計算を再構成し，<span style="color:red">二つのモデルの比較表を出力せよ</span>．
2. 同じ検証期間の人口と残差を，本文と同じ方法で<span style="color:red">比較図として出力せよ</span>．

````

````{visible-answer} 課題1の解答例

基本条件から，訓練期間の終了年だけを変更する．

<!-- cell:hw1_fit -->
```{code-block} python
:emphasize-lines: 1
:class: code-focus

train_end = 2000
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

変更後の期間で，同じ二つの指標を計算する．

<!-- cell:hw1_report -->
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

<!-- output:hw1_report -->
```text
訓練期間の終了年: 2000
     モデル  訓練期間のRMSE  検証期間のRMSE
    指数成長      463.8     3381.0
Logistic      207.3     1342.3
```

**2．比較図**

本文の図へ，変更後の推定値を渡す．

<!-- cell:hw1_plot -->
```python
fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
axes[0].plot(years, y_obs, marker="o", linestyle="none", color="black", markersize=3, label="観測人口")
axes[0].plot(years, N_exp, color="tab:blue", label="指数成長")
axes[0].plot(years, N_log, color="tab:orange", label="Logistic")
axes[0].set_title("2000年までで推定した人口モデル")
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
fig.savefig(FIGURE_DIR / "homework1.png", dpi=150)
plt.show()
```

![推定期間を延ばした比較](figs/12/homework1.png)

````

### 課題2の準備：増加率が時間で変わる仮定

一定だった増加率を $r(t)=a+bt$ へ変更する． $a$ は1920年の増加率（1/年）， $b$ は増加率の時間変化（1/年²）である． $b<0$ なら増加率が下がり，負になると $0<N<K$ の人口は減少する． $K$ は引き続き一定とする．

$$
N'=(a+bt)N(1-N/K),\qquad
N(t)=\frac{K}{1+(K/N_0-1)\exp[-at-bt^2/2]}.
$$

 $0<N_0<K$ の下で，左辺を $N(1-N/K)$ で割って時間で積分すると，連鎖律より

$$
\log\frac{N(t)}{K-N(t)}-\log\frac{N_0}{K-N_0}
=\int_0^t(a+bu)\,du=at+bt^2/2
$$

となり，上の解析解が得られる． $u$ は積分の変数である．このモデルは増加率の時間変化を記述する仮定であり，変化の原因を特定するには別の資料が必要になる．

````{warning} 課題2：増加率の時間変化

1. 基本条件の1990年までの推定を再実行せよ．その後，本文のLogisticの計算・残差・推定コードを参考に，関数`predict_time`・`residuals_time`を作れ．係数を`[a,b,K]`，開始値を`[0.03,0.0,15000.0]`，探索範囲を`([0.0,-0.002,N0+1],[0.2,0.002,50000.0])`として，<span style="color:red">関数と推定結果をNotebookに記載せよ</span>．推定結果は`theta_time`，計算値は`N_time`とせよ．
2. 本文の表へ拡張モデルを追加し，<span style="color:red">同じ期間のRMSEの比較表を出力せよ</span>．
3. 本文の図へ拡張モデルを追加し，<span style="color:red">人口と残差の比較図を出力せよ</span>．
4. モデルの改善を判断する際に，<span style="color:red">今回の結果から分かることと，追加で必要な確認を2文程度で述べよ</span>．

````

````{visible-answer} 課題2の解答例

モデル間で条件をそろえるため，1990年までの推定へ戻す．

<!-- cell:hw2_reset -->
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

本文の指数部分を，時間変化する増加率の積分へ変更する．

<!-- cell:hw2_fit -->
```{code-block} python
:emphasize-lines: 2-3
:class: code-focus

def predict_time(theta, t, N0):
    a, b, K = theta
    return K / (1 + (K / N0 - 1) * np.exp(-a * t - b * t ** 2 / 2))


def residuals_time(theta, t_obs, y_obs, N0, train_mask):
    return (predict_time(theta, t_obs, N0) - y_obs)[train_mask]


result_time = least_squares(residuals_time, [0.03, 0.0, 15000.0],
                            args=(t_obs, y_obs, N0, train_mask),
                            bounds=([0.0, -0.002, N0 + 1], [0.2, 0.002, 50000.0]))
theta_time = result_time.x
N_time = predict_time(theta_time, t_obs, N0)
print("推定した a, b, K:", theta_time)
print("停止条件:", result_time.success)
```

<!-- output:hw2_fit -->
```text
推定した a, b, K: [1.89455378e-02 3.32816405e-04 1.50320033e+04]
停止条件: True
```

**2．比較表**

同じ観測点で，各モデルのRMSEを求める．

<!-- cell:hw2_report -->
```python
comparison_time = pd.DataFrame({
    "モデル": ["指数成長", "Logistic", "増加率が時間で変化"],
    "係数の個数": [1, 2, 3],
    "訓練期間のRMSE": [rmse(N_exp[train_mask], y_obs[train_mask]), rmse(N_log[train_mask], y_obs[train_mask]), rmse(N_time[train_mask], y_obs[train_mask])],
    "検証期間のRMSE": [rmse(N_exp[valid_mask], y_obs[valid_mask]), rmse(N_log[valid_mask], y_obs[valid_mask]), rmse(N_time[valid_mask], y_obs[valid_mask])],
})
print(comparison_time.round(1).to_string(index=False))
```

<!-- output:hw2_report -->
```text
      モデル  係数の個数  訓練期間のRMSE  検証期間のRMSE
     指数成長      1      233.1     3648.9
 Logistic      2      141.0     2014.9
増加率が時間で変化      3      122.3     1029.3
```

**3．比較図**

本文の2段の図に，拡張モデルの計算値と残差を加える．

<!-- cell:hw2_plot -->
```python
fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
axes[0].plot(years, y_obs, marker="o", linestyle="none", color="black", markersize=3, label="観測人口")
axes[0].plot(years, N_exp, color="tab:blue", label="指数成長")
axes[0].plot(years, N_log, color="tab:orange", label="Logistic")
axes[0].plot(years, N_time, color="gray", linestyle="--", label="増加率が時間で変化")
axes[0].set_title("増加率の時間変化を加えた比較")
axes[0].set_ylabel("人口 [万人]")
axes[1].plot(years, N_exp - y_obs, color="tab:blue", label="指数成長")
axes[1].plot(years, N_log - y_obs, color="tab:orange", label="Logistic")
axes[1].plot(years, N_time - y_obs, color="gray", linestyle="--", label="増加率が時間で変化")
axes[1].axhline(0, color="black", linewidth=0.8)
axes[1].set_xlabel("年")
axes[1].set_ylabel("残差 [万人]")
for ax in axes:
    ax.axvspan(years[valid_mask].min(), years.max(), color="gray", alpha=0.12, label="検証期間")
    ax.grid(True)
    ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework2.png", dpi=150)
plt.show()
```

![基本モデルと拡張モデルの比較](figs/12/homework2.png)

**4．判断**：両期間のRMSEは小さくなるが，推定された $b$ は正であり，人口の増加後の減少は表せていない．検証結果を見てモデルを選んだ後は，さらに独立した期間や別の根拠に基づくデータで評価する必要がある．

````

### 提出先・期限

- 提出場所：WebClass「第12回課題」．
- 提出物：`README.md`とNotebookファイル`validation.ipynb`．
- 提出期限：2026年12月26日(土)23:59．

## 自主学習用の発展課題

### モデルの包含関係と最小二乗誤差

**過学習**は，訓練データ固有の変動に合わせ過ぎて，未使用データへの精度が低下することをいう．訓練期間の誤差が小さいだけでは，この現象が起きたかは判断できない．

モデルの複雑さと訓練期間の最小二乗誤差の関係を，式から検討する．

````{note} 発展課題：モデルの包含関係と評価

1. 課題2の拡張モデルに`b=0`を与えると，基本のLogisticモデルになる．同じ訓練データ・初期条件・対応する探索範囲で厳密に最小化できたとき，<span style="color:red">拡張後の残差二乗和の最小値が拡張前より大きくならないことを証明せよ</span>．
2. 同じ条件で拡張後の訓練期間のRMSEが大きく出た場合に，<span style="color:red">数値計算で確認すべきことを二つ述べよ</span>．

````

````{visible-answer} 発展課題の解答例

**1．主張**：基本モデルの係数の許容範囲が拡張モデルの $b=0$ の範囲に含まれるなら，拡張モデルの残差二乗和の最小値は基本モデルの最小値以下である．

**証明・ステップ1：候補の包含**

基本モデルの任意の係数 $(r,K)$ は，拡張モデルの $(a,b,K)=(r,0,K)$ として同じ曲線を与える．したがって，同じ観測点における残差二乗和も同じである．

**証明・ステップ2：最小化**

拡張モデルの最小値は，候補を $b=0$ に制限して得る最小値以下である．制限した問題は基本モデルと一致するため，主張を得る．

**条件の確認**：同じデータ・初期条件・評価関数を使い，基本モデルの候補が拡張モデルの探索範囲へ含まれることが必要である．有限精度の探索で，常にこの最小値へ到達できるとは限らない．

**2．確認事項**

- 探索の開始値や停止理由を確認し，初期値を変えて小さい目的関数値へ到達するかを調べる．
- 訓練期間・初期条件・係数の範囲が同じ比較になっているかを確認する．

````
