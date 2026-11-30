---
downloads:
  - file: ../data/visitors_monthly.csv
    filename: visitors_monthly.csv
    title: 訪日外客数の月次データ（CSV）
  - file: ../data/periodic_response_practice.csv
    filename: periodic_response_practice.csv
    title: 緩和係数の推定用人工データ（CSV）
---

# 第9回　観光・電力需要と周期的外力

### 今回の位置付け

1. 現象の理解
2. <span style="color:red">仮定の設定</span>
3. <span style="color:red">数理モデルの構築</span>
4. <span style="color:red">数値シミュレーション</span>
5. データとの比較
6. <span style="color:red">パラメタ推定</span>
7. モデルの検証と改善

- **第8回**：観測した降水量を入力として，集水域の貯留とダムへの流入量を計算した．
- **第9回**：繰り返す変動を周期関数で表し，その関数を入力とする微分方程式の応答を計算する．

### 到達目標

今回は**時間で変わる入力を正弦関数で表すこと**と，**入力と応答の振幅・山の時刻の違い**を扱い，応答のデータから緩和係数を推定する．

- **周期関数**：振幅・周期・位相を変えたときの，グラフの変化を説明できる．
- **データとの対応**：トレンドと年周期を組み合わせ，同じ期間の訪日外客数に当てはめて残差を求められる．
- **微分方程式の応答と推定**：周期入力と状態変数を区別し，応答のデータから緩和係数を推定できる．

<!--
105分の目安：準備とデータの確認10分，周期関数と演習1に20分，最小二乗法・周期成分の抽出と演習2・3に25分，周期入力への応答と演習4に25分，緩和係数の推定手順10分，まとめと課題の説明5分，操作・質問の予備10分．
緩和係数の推定手順は本文の計算済み応答で説明し，配布した人工観測データでの推定は課題2で行う．別期間への適用，電力データの取得，半年周期の追加は本文の実習に含めない．
-->

## 準備

````{note} 演習0：作業フォルダとNotebookの準備

1. 第9回の作業フォルダを作成せよ．

```bash
mkdir -p ~/applied_programming_ii/09/notebooks
mkdir -p ~/applied_programming_ii/09/reports/figures
cd ~/applied_programming_ii/09
```

作成するディレクトリ構成は次のとおりである．

```text
applied_programming_ii/
├── data/
│   ├── visitors_monthly.csv
│   └── periodic_response_practice.csv
└── 09/
    ├── README.md
    ├── notebooks/
    │   └── periodic_forcing.ipynb
    └── reports/
        └── figures/
```

2. 講義タイトル右上のダウンロードボタンから`visitors_monthly.csv`と`periodic_response_practice.csv`を取得し，共通の`data`フォルダに保存せよ．前者は訪日外客数の実測データ，後者は課題2で使う人工観測データである．出典と作成条件は[授業用データ一覧](../data/README.md)を参照せよ．
3. `~/applied_programming_ii/09/notebooks/`にPythonのNotebookを新規作成し，ファイル名を`periodic_forcing.ipynb`として保存せよ．以降のコードはこのNotebookに入力せよ．
4. `09`フォルダに`README.md`を作成し，次の解答欄を記入せよ．

```markdown
# 応用プログラミングII 第9回

- 氏名：
- 学籍番号：

## 演習1：時間方向への波形の移動
1. （Notebookに比較図を出力）

## 演習2：周期モデルの実装と推定
1. （Notebookに周期モデルの関数を定義）
2. （Notebookに残差関数を定義）
3. （Notebookに推定コードを記載して実行）

## 演習3：周期成分の抽出
1. （Notebookに図を出力）
2. 周期成分と残差の違い：

## 演習4：緩和係数の変更
1. （Notebookに図を出力）
2. 振幅と山の時刻の違い：

## 課題1：トレンドと年周期の比較
1. （Notebookに各モデルのRMSEを出力）
2. （Notebookに比較図を出力）

## 課題2：応答データからの緩和係数の推定
1. （Notebookに推定係数・時定数・RMSEを出力）
2. （Notebookに入力・人工観測値・推定した応答の比較図を出力）
```

5. `periodic_forcing.ipynb`の最初のコードセルに，ライブラリと保存先の設定をまとめて入力し，実行せよ．

<!-- cell:setup -->
```python
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from scipy.integrate import solve_ivp
from scipy.optimize import least_squares

plt.rcParams["font.family"] = "Hiragino Sans"
PROJECT_DIR = Path.home() / "applied_programming_ii" / "09"
DATA_DIR = Path.home() / "applied_programming_ii" / "data"
FIGURE_DIR = PROJECT_DIR / "reports" / "figures"
FIGURE_DIR.mkdir(parents=True, exist_ok=True)
print("データの有無:", (DATA_DIR / "visitors_monthly.csv").exists())
```
````

## 復習とデータの準備

- **外部入力**：第8回では観測された降水量を補間して右辺に与えた．今回は周期関数を右辺に与える．
- **パラメタ推定**：第7・8回と同じく，計算値から観測値を引いた残差を`least_squares`に渡す．

### 訪日外客数の確認

日本政府観光局（JNTO）の訪日外客数は，月ごとの入国外国人旅行者数である．[集計の定義](https://statistics.jnto.go.jp/faq/)には駐在員や留学生なども含まれ，入国の都度数える．

授業用CSVを`visitors`に読み込む．

<!-- cell:read -->
```python
visitors = pd.read_csv(DATA_DIR / "visitors_monthly.csv")
```

先頭の行から列の意味を確認し，欠損値の数を調べる．

<!-- cell:inspect -->
```python
print(visitors.head())
print("欠損値の数:")
print(visitors.isna().sum().to_string())
```

<!-- output:inspect -->
```text
   year  month  visitors
0  2003      1    450847
1  2003      2    394869
2  2003      3    456614
3  2003      4    354054
4  2003      5    288562
欠損値の数:
year        0
month       0
visitors    0
```

当てはめと比較に使う期間を2012〜2019年に固定し，時間と人数の配列を準備する．

<!-- cell:prepare -->
```python
fit_data = visitors[(visitors["year"] >= 2012) & (visitors["year"] <= 2019)].copy()
t_obs = (fit_data["year"].values - 2012) + (fit_data["month"].values - 0.5) / 12
y_obs = fit_data["visitors"].values / 10000
print("観測点数:", len(t_obs))
```

- **コードの補足**：2012年の年初を時刻0とし，月別合計を各月の中央に対応させる．人数は人から万人へ換算する．

<!-- output:prepare -->
```text
観測点数: 96
```

観測値を描き，長期的な増加と年内の上下を確認する．

<!-- cell:observed_plot -->
```python
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(t_obs + 2012, y_obs, color="black", marker="o", markersize=3)
ax.set_title("月別の訪日外客数（2012〜2019年）")
ax.set_xlabel("年")
ax.set_ylabel("訪日外客数 [万人/月]")
ax.grid(True)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "observed.png", dpi=150)
plt.show()
```

![月別の訪日外客数](figs/09/observed.png)

**長期的な増加傾向と繰り返す変動を分けて表す**．ここでは，月別合計を万人/月の水準として扱う．これは日本に滞在している人数を表す量とは区別する．

## 周期関数による変動の表現

### 振幅・周期・位相

同じ形の変動を一定の時間間隔で繰り返す関数を考える．

- **周期関数**：正の定数 $T$ に対して，すべての時刻 $t$ で $f(t+T)=f(t)$ を満たす関数 $f$．この $T$ を周期という．
- **ラジアン**：円の弧の長さと半径の比で角度を表す単位．1周は $2\pi$ ラジアン，半周は $\pi$ ラジアンに当たる．

正弦関数は角度が $2\pi$ 増えると同じ値を取る．時刻が $T$ 進んだときに角度が $2\pi$ 増えるよう，時刻 $t$ を $2\pi t/T$ へ換算する．

周期的な変動を，次の正弦関数で表す．

$$
s(t)=A\sin\left(\frac{2\pi t}{T}+\phi\right).
$$

- $t$ ：経過時間（年）．
- $s(t)$ ：基準値からの周期的なずれ．
- $A\geq0$ ：振幅．基準値からのずれの最大値で，単位は $s$ と同じ．
- $T>0$ ：周期（年）．同じ変動を繰り返す時間間隔．
- $\phi$ ：位相（ラジアン）．山や谷が現れる時刻を決める．

ここでは**3年間の変動をデモとして計算する**．時刻0〜3年を301点に分け，振幅と周期を固定して位相0の波形を求める．この節の $s$ は単位を付けずに比較する．

<!-- cell:sine -->
```python
t_demo = np.linspace(0, 3, 301)
A = 1.0
T = 1.0
phi = 0.0
s_demo = A * np.sin(2 * np.pi * t_demo / T + phi)
```

- **コードの補足**：`np.sin`は配列の各要素の正弦を求める．引数の角度はラジアンで与え，`np.pi`は円周率を表す．

3年間の波形を描く．

<!-- cell:sine_plot -->
```python
fig, ax = plt.subplots(figsize=(8, 3.5))
ax.plot(t_demo, s_demo, color="tab:blue", label="位相0")
ax.set_title("1年周期の正弦関数")
ax.set_xlabel("経過時間 [年]")
ax.set_ylabel("s(t)")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "sine.png", dpi=150)
plt.show()
```

![1年周期の正弦関数](figs/09/sine.png)

**位相の変更は，波形の時間方向の移動に対応する**．引数を次のように書き直すと，その関係が分かる．

$$
A\sin\left(\frac{2\pi t}{T}+\phi\right)
=A\sin\left[\frac{2\pi}{T}\left(t+\frac{\phi T}{2\pi}\right)\right].
$$

移動させたい時間を $h>0$（年）とすると，移動方向と位相の対応は次のとおりである．

| 移動方向 | 移動後の波形 | 設定する位相 |
| --- | --- | --- |
| 山を $h$ 年後へ移す・右へずらす | $A\sin[2\pi(t-h)/T]$ | $\phi=-2\pi h/T$ |
| 山を $h$ 年前へ移す・左へずらす | $A\sin[2\pi(t+h)/T]$ | $\phi=+2\pi h/T$ |

位相0では，最初の山は $t=T/4$ に現れる．**山を後の時刻へ移すときは，正弦関数の引数から移動量に対応する角度を引く**．

````{note} 演習1：時間方向への波形の移動

1. 振幅と周期を固定し，元の波形の山が，周期の4分の1に当たる時間だけ**後の時刻**に現れるように，波形全体を右へずらせ．移動する時間を`time_shift`，移動後の計算結果を`s_shift`に保存し，本文のコードから位相を設定して，元の波形と重ねた<span style="color:red">比較図をNotebookに出力せよ</span>．
````

````{visible-answer} 演習1の解答例

周期を基準に移動時間を決め，後の時刻へ移すため位相を負にする．

<!-- cell:answer1_calc -->
```{code-block} python
:linenos:
:emphasize-lines: 1-2
:class: code-focus

time_shift = T / 4
phi = -2 * np.pi * time_shift / T
s_shift = A * np.sin(2 * np.pi * t_demo / T + phi)
```

本文の図に，位相を変えた波形を追加する．

<!-- cell:answer1_plot -->
```{code-block} python
:linenos:
:emphasize-lines: 3
:class: code-focus

fig, ax = plt.subplots(figsize=(8, 3.5))
ax.plot(t_demo, s_demo, color="tab:blue", label="位相0")
ax.plot(t_demo, s_shift, color="tab:orange", label="元よりT/4年後へ移動")
ax.set_title("周期の4分の1だけ後へ移した波形")
ax.set_xlabel("経過時間 [年]")
ax.set_ylabel("s(t)")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise1.png", dpi=150)
plt.show()
```

![位相の比較](figs/09/exercise1.png)

この条件では移動時間は0.25年で，最初の山は0.25年から0.5年へ移る．
````

### トレンドと年周期の組合せ

- **トレンド**：時系列の長期的な増加・減少の傾向．ここでは直線で近似する．
- **周期成分**：一定の時間間隔で繰り返す変動を表す部分．ここでは1年周期の正弦・余弦を使う．

訪日外客数を，トレンドと年周期の和で表す．時刻 $t$ の単位は年であり，周期 $T=1$ として $2\pi t/T=2\pi t$ と書く．

$$
g(t)=b_0+b_1t+b_s\sin(2\pi t)+b_c\cos(2\pi t).
$$

- $g(t)$ ：計算する訪日外客数の月次水準（万人/月）．
- $b_0$ ：直線部分の時刻0での値（万人/月）．
- $b_1$ ：直線部分の1年あたりの増加量（万人/月/年）．
- $b_s,b_c$ ：正弦・余弦の係数（万人/月）．この4係数を推定する．

正弦と余弦を組み合わせると，**山の時刻もデータに合わせて変えられる**．加法定理によって，振幅 $A$ と位相 $\phi$ を持つ年周期の変動は次のように書ける．

$$
A\sin(2\pi t+\phi)
=A\cos\phi\sin(2\pi t)+A\sin\phi\cos(2\pi t).
$$

係数を対応させると $b_s=A\cos\phi$， $b_c=A\sin\phi$ となる．したがって，

$$
b_s^2+b_c^2=A^2(\cos^2\phi+\sin^2\phi)=A^2,
\qquad A=\sqrt{b_s^2+b_c^2}.
$$

**正弦・余弦の係数を推定すれば，振幅と山の時刻をデータに合わせられる**．正弦・余弦を使った回帰を**調和回帰**という．

## 既習の最小二乗法による当てはめ

### 計算値と残差の関数

| 関数 | 入力 | 出力 |
| --- | --- | --- |
| `periodic_level` | 時刻と4係数 | 各時刻の訪日外客数の計算値 |
| `residuals_periodic` | 4係数・観測時刻・観測値 | 計算値から観測値を引いた残差の配列 |

既習の`least_squares`に残差関数・探索の開始値・固定する配列を渡し，返された結果の`x`から推定係数を取り出す．引数と戻り値は[第7回](7_parameter_estimation.md)を参照する．

````{note} 演習2：周期モデルの実装と推定

1. 上の周期モデルの式を使い，【】を埋めて<span style="color:red">関数`periodic_level`を定義せよ</span>．

4係数を取り出し，時刻ごとの計算値を返す．

```python
def periodic_level(t, beta):
    b0, b1, bs, bc = beta
    return 【トレンドと年周期を合わせた式】
```

2. 計算値から観測値を引いた配列を返すように，【】を埋めて<span style="color:red">関数`residuals_periodic`を定義せよ</span>．

設問1の関数を呼び出し，残差を求める．

```python
def residuals_periodic(beta, t_obs, y_obs):
    return 【周期モデルの計算値から観測値を引いた配列】
```

3. `result`と`beta`へ代入する右辺を埋め，<span style="color:red">係数を推定するコードを実行せよ</span>．

残差関数を最小二乗法へ渡し，推定係数と停止条件を表示する．

```python
beta_initial = [100.0, 20.0, 0.0, 0.0]
result = 【残差関数・開始値・固定する配列を指定した推定処理】
beta = 【推定結果から取り出す係数の配列】
print("停止条件:", result.success)
print("係数 b0, b1, bs, bc:", beta.round(2))
```
````

````{visible-answer} 演習2の解答例

**1．周期モデルの関数**

トレンドと年周期の式をそのまま実装する．

<!-- cell:periodic_level -->
```python
def periodic_level(t, beta):
    b0, b1, bs, bc = beta
    return b0 + b1 * t + bs * np.sin(2 * np.pi * t) + bc * np.cos(2 * np.pi * t)
```

**2．残差関数**

計算値から観測値を引き，最適化で用いる残差配列を返す．

<!-- cell:residuals -->
```python
def residuals_periodic(beta, t_obs, y_obs):
    return periodic_level(t_obs, beta) - y_obs
```

**3．パラメタ推定**

第7回と同じ呼び出し方で残差関数と固定値を渡し，`result.x`から係数を得る．

<!-- cell:fit -->
```python
beta_initial = [100.0, 20.0, 0.0, 0.0]
result = least_squares(residuals_periodic, beta_initial, args=(t_obs, y_obs))
beta = result.x
print("停止条件:", result.success)
print("係数 b0, b1, bs, bc:", beta.round(2))
```

<!-- output:fit -->
```text
停止条件: True
係数 b0, b1, bs, bc: [48.22 31.61  9.59 -8.73]
```
````

### 推定と同じ期間での比較

推定結果から計算値と残差を求める．

<!-- cell:fit_report -->
```python
g_fit = periodic_level(t_obs, beta)
residual_fit = g_fit - y_obs
rmse_fit = np.sqrt(np.mean(residual_fit ** 2))
amplitude = np.sqrt(beta[2] ** 2 + beta[3] ** 2)
print(f"年周期の振幅: {amplitude:.1f} 万人/月")
print(f"当てはめ期間のRMSE: {rmse_fit:.1f} 万人/月")
```

<!-- output:fit_report -->
```text
年周期の振幅: 13.0 万人/月
当てはめ期間のRMSE: 18.0 万人/月
```

観測値・計算値を上段，残差を下段に描く．

<!-- cell:fit_plot -->
```python
fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
axes[0].plot(t_obs + 2012, y_obs, color="black", marker="o", markersize=3, label="観測値")
axes[0].plot(t_obs + 2012, g_fit, color="tab:blue", label="トレンド＋年周期")
axes[0].set_title("訪日外客数への当てはめ（2012〜2019年）")
axes[0].set_ylabel("訪日外客数 [万人/月]")
axes[0].legend()
axes[1].plot(t_obs + 2012, residual_fit, color="tab:blue")
axes[1].axhline(0, color="black", linewidth=0.8)
axes[1].set_ylabel("残差 [万人/月]")
axes[1].set_xlabel("年")
for ax in axes:
    ax.grid(True)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "periodic_fit.png", dpi=150)
plt.show()
```

![トレンドと年周期の当てはめと残差](figs/09/periodic_fit.png)

**年周期を加えても残差は残る**．直線で表した増加傾向のずれや，各年固有の変動も含まれる．残差は，追加すべき要因を考える材料になる．


````{note} 演習3：周期成分の抽出

1. 推定した`beta`と`g_fit`を使って【】を埋めよ．本文の2段の描画コードをコピーし，下段の`residual_fit`を`seasonal_component`に変えて，<span style="color:red">上段に観測値と当てはめた曲線，下段に周期成分を示す図を出力せよ</span>．下段の縦軸名も対応させよ．

トレンドの部分を取り出し，当てはめた曲線との差から周期成分を求める．

```python
trend_component = 【推定した係数で表した直線部分】
seasonal_component = 【当てはめた曲線から直線部分を除いた値】
```

2. 本文の残差の図と比較し，<span style="color:red">周期成分と残差がそれぞれ何を表すかを2文程度で説明せよ</span>．
````

````{visible-answer} 演習3の解答例

**1．周期成分の抽出と図**

本文の式の直線部分を，推定した係数から計算する．周期成分は計算値からその直線部分を引いた値である．

<!-- cell:answer3_calc -->
```python
trend_component = beta[0] + beta[1] * t_obs
seasonal_component = g_fit - trend_component
```

本文の図で，下段に渡す配列を周期成分へ変更する．

<!-- cell:answer3_plot -->
```{code-block} python
:linenos:
:emphasize-lines: 7
:class: code-focus

fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
axes[0].plot(t_obs + 2012, y_obs, color="black", marker="o", markersize=3, label="観測値")
axes[0].plot(t_obs + 2012, g_fit, color="tab:blue", label="トレンド＋年周期")
axes[0].set_title("当てはめた曲線と周期成分")
axes[0].set_ylabel("訪日外客数 [万人/月]")
axes[0].legend()
axes[1].plot(t_obs + 2012, seasonal_component, color="tab:blue")
axes[1].axhline(0, color="black", linewidth=0.8)
axes[1].set_ylabel("周期成分 [万人/月]")
axes[1].set_xlabel("年")
for ax in axes:
    ax.grid(True)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise3.png", dpi=150)
plt.show()
```

**コードの補足**：`seasonal_component`はモデルが表す周期成分であり，推定した曲線とトレンドの差から求める．

![当てはめた曲線と周期成分](figs/09/exercise3.png)

**2．違い**：周期成分は，モデルに含めた年周期の変動を表す．残差は，トレンドと年周期を合わせた計算値と観測値の差であり，モデルで説明しきれていない変動を表す．
````

## 周期入力に対する微分方程式の応答

### 入力と状態変数の区別

ここまでの $g(t)$ は，時刻から値を直接求める関数だった．次は，**状態変数が目標値との差に比例する速さで変化する**と仮定する．

$$
\frac{dx}{dt}=\lambda\bigl(g(t)-x(t)\bigr).
$$

- $x(t)$ ：目標に近づく状態変数（万人/月）．
- $g(t)$ ：外部から与える目標値（万人/月）．
- $\lambda>0$ ：緩和係数（1/年）．値を指定して応答の違いを調べた後，応答のデータから推定する．

この形を**緩和モデル**という．一定の目標値との差は指数減衰し，時定数は $1/\lambda$ である． $x<g$ なら増加， $x>g$ なら減少する．

訪日外客数への適用には，移動の計画などにより月次水準の調整に時間がかかる，という仮定が必要になる．ここでは**周期入力と応答の違いを確かめる数値実験**として，目標値を単純な年周期に固定する．推定した訪日外客数の曲線を使う場合も，同じ右辺の構造で計算できる．

### 右辺と初期条件

数値実験では，目標値を次の周期関数で与える．

$$
g(t)=200+20\sin\left(\frac{2\pi t}{T}\right).
$$

- **基準値**：200万人/月．周期変動の中心となる水準．
- **振幅**：20万人/月．目標値は180〜220万人/月の範囲で変動する．
- $T$ ：周期（年）．コードでは`period`に対応し，以下の基本条件では1年とする．

時刻`t`と周期`period`から，その時刻の目標値を返す関数を定義する．

<!-- cell:target -->
```python
def periodic_target(t, period):
    return 200.0 + 20.0 * np.sin(2 * np.pi * t / period)
```

第8回の降水入力と同様に，時刻から求めた値を微分方程式の右辺で参照する．

<!-- cell:rhs -->
```python
def relaxation_rhs(t, x, lam, period):
    return lam * (periodic_target(t, period) - x)
```

3年間の応答を，初期値200，緩和係数12（1/年）で計算する．時定数は1か月になる．

<!-- cell:response -->
```python
period = 1.0
lam = 12.0
x0 = 200.0
sol = solve_ivp(
    relaxation_rhs, (t_demo[0], t_demo[-1]), [x0],
    t_eval=t_demo, args=(lam, period), max_step=1 / 48,
    rtol=1e-7, atol=1e-7,
)
x_response = sol.y[0]
g_demo = periodic_target(t_demo, period)
print(f"時定数: {12 / lam:.1f} か月")
```

- **コードの補足**：`max_step=1 / 48`は，1年周期の変化を細かく追うための刻み幅の上限（年）．`t_eval`は結果を受け取る時刻の配列である．

<!-- output:response -->
```text
時定数: 1.0 か月
```

入力した目標値と，計算した状態変数を重ねる．

<!-- cell:response_plot -->
```python
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_demo, g_demo, color="black", linestyle="--", label="目標値 g(t)")
ax.plot(t_demo, x_response, color="tab:blue", label="応答 x(t)：λ=12")
ax.set_title("周期入力と緩和モデルの応答")
ax.set_xlabel("経過時間 [年]")
ax.set_ylabel("月次水準 [万人/月]")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "response.png", dpi=150)
plt.show()
```

![周期入力と応答の比較](figs/09/response.png)

応答の山は目標値の山より遅れ，振幅も小さくなる．第8回の[3.3節「保存則と観測モデル」](8_tank_model.md#tank-balance)でも，入力をいったん貯留し，貯留量に応じて流出するモデルを用いた．流出量の計算結果は[第8回4.2節「流入量と残差の比較」](8_tank_model.md#tank-plot)で確認した．

**繰り返す応答は，初期条件の影響が小さくなってから比較する**．同じ入力と係数で，初期値だけが異なる二つの解を $x_1,x_2$ とすると，差 $\delta(t)=x_1(t)-x_2(t)$ の式では入力項が打ち消し合い，

$$
\frac{d\delta}{dt}=-\lambda\delta,\qquad
\delta(t)=\delta(0)e^{-\lambda t}
$$

を満たす．つまり，初期値の違いによる差は，第8回の減衰モデルと同じく時間とともに小さくなる．演習で使う遅い方の係数 $\lambda=3$ でも，2年後には初めの差の $e^{-6}\approx0.0025$ 倍，約0.25%となる．このため，演習4では2〜3年の区間を比較する．

````{note} 演習4：緩和係数の変更

1. 本文の計算コードをコピーし，緩和係数を3（1/年）に変えよ．初期値・周期・計算期間は固定し，計算結果を`x_slow`に保存せよ．本文の描画に追加して，<span style="color:red">目標値・係数12の応答・係数3の応答の比較図を出力せよ</span>．
2. 計算開始直後の影響が小さい2〜3年の区間で比較し，係数を小さくしたときの<span style="color:red">振幅と山の時刻の変化を2文程度で説明せよ</span>．
````

````{visible-answer} 演習4の解答例

本文の係数だけを変え，同じ初期値と入力で計算する．

<!-- cell:answer4_calc -->
```{code-block} python
:linenos:
:emphasize-lines: 1
:class: code-focus

lam = 3.0
sol = solve_ivp(
    relaxation_rhs, (t_demo[0], t_demo[-1]), [x0],
    t_eval=t_demo, args=(lam, period), max_step=1 / 48,
    rtol=1e-7, atol=1e-7,
)
x_slow = sol.y[0]
```

本文の図に，係数3の応答を加える．

<!-- cell:answer4_plot -->
```{code-block} python
:linenos:
:emphasize-lines: 4
:class: code-focus

fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_demo, g_demo, color="black", linestyle="--", label="目標値 g(t)")
ax.plot(t_demo, x_response, color="tab:blue", label="応答 x(t)：λ=12")
ax.plot(t_demo, x_slow, color="tab:orange", label="応答 x(t)：λ=3")
ax.set_title("緩和係数による応答の違い")
ax.set_xlabel("経過時間 [年]")
ax.set_ylabel("月次水準 [万人/月]")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise4.png", dpi=150)
plt.show()
```

![緩和係数を変えた応答](figs/09/exercise4.png)

**2．比較**：係数3の応答は，係数12より振幅が小さい．山が現れる時刻も遅く，入力の変化に追いつくまでに時間を要する．
````

(relaxation-estimation)=
### 応答データからの緩和係数の推定

**入力と初期値を固定し，応答のデータに合う緩和係数を求める**．第8回の降水量から流入量を求めるモデルと同じく，外部入力から応答を数値計算して残差を返す．

| 役割 | 今回与える量 |
| --- | --- |
| 入力 | $g(t)=200+20\sin(2\pi t)$ ．基準値・振幅・周期・位相を固定 |
| 初期条件 | $x(0)=200$ ．データ作成時に与えた既知の値 |
| 比較するデータ | 各時刻の応答の値 |
| 推定する係数 | $\lambda$ ．応答の振幅と遅れを決める係数 |

訪日外客数への当てはめでは，観測量を $g(t)$ で直接表した．ここでは，既知の入力 $g(t)$ に対する応答 $x(t)$ のデータを使う．**入力の条件と応答の観測値を区別することが，係数を解釈する前提となる**．

まず，本文で計算した`x_response`をデータとして元の係数を推定し直す．課題2では，同じ入力の下で別の係数から作成し，観測誤差を加えた人工データを使う．

候補の係数`lam`と時刻の配列`t_response`，初期値`x_initial`，周期`period`を受け取り，各時刻の応答を返す関数を定義する．本文の`solve_ivp`の計算を関数にまとめる．時刻はすべて，初期条件を与えた時刻を0とする．

<!-- cell:response_predict -->
```python
def predict_response(lam, t_response, x_initial, period):
    sol = solve_ivp(
        relaxation_rhs, (0.0, t_response[-1]), [x_initial],
        t_eval=t_response, args=(lam, period), max_step=1 / 48,
        rtol=1e-7, atol=1e-7,
    )
    return sol.y[0]
```

観測時刻を $t_i$ ，そこでの応答データを $y_i$ とする．候補の係数 $\lambda$ による計算値を $x(t_i;\lambda)$ と書くと，残差は

$$
e_i(\lambda)=x(t_i;\lambda)-y_i
$$

である． $i$ はデータの番号を表す．コードでは，時刻を`t_response`，応答データを`y_response`に保存する．

第7・8回の残差関数と同じ形で，係数の配列`theta`を受け取り，残差の配列を返す．

<!-- cell:response_residuals -->
```python
def residuals_response(theta, t_response, y_response, x_initial, period):
    lam = theta[0]
    x_model = predict_response(lam, t_response, x_initial, period)
    return x_model - y_response
```

- **コードの補足**：推定する係数が一つの場合も，`least_squares`は係数を配列として渡す．`theta[0]`で緩和係数を取り出す．

残差二乗和 $\sum_i e_i(\lambda)^2$ が小さくなる係数を探す．探索の開始値は3（1/年），探索範囲は計算上の設定として0.1〜100（1/年）とする．この開始値は，状態変数の初期値 $x(0)=200$ とは別の量である．

本文で計算した応答を推定用の配列に入れ，周期と初期条件を固定する．

<!-- cell:response_fit_data -->
```python
t_response = t_demo
y_response = x_response
period = 1.0
x_initial = 200.0
```

残差関数を`least_squares`に渡し，推定係数を取り出す．

<!-- cell:response_fit -->
```python
theta_initial = [3.0]
result_response = least_squares(
    residuals_response, theta_initial,
    args=(t_response, y_response, x_initial, period),
    bounds=([0.1], [100.0]),
)
lam_est = result_response.x[0]
```

- **コードの補足**：`args`には残差関数の`theta`以降の引数を順に渡す．`result_response.x[0]`が推定された緩和係数である．

推定した係数で応答とRMSEを計算する．時刻の単位が年なので，時定数を月で表すには $1/\hat{\lambda}$ を12倍する． $\hat{\lambda}$ は緩和係数の推定値である．

<!-- cell:response_fit_report -->
```python
x_est = predict_response(lam_est, t_response, x_initial, period)
rmse_response = np.sqrt(np.mean((x_est - y_response) ** 2))
print("停止条件:", result_response.success)
print(f"推定した緩和係数: {lam_est:.2f} 1/年")
print(f"時定数: {12 / lam_est:.2f} か月")
print(f"RMSE: {rmse_response:.2f} 万人/月")
```

<!-- output:response_fit_report -->
```text
停止条件: True
推定した緩和係数: 12.00 1/年
時定数: 1.00 か月
RMSE: 0.00 万人/月
```

元の係数12（1/年）と時定数1か月が得られる．ここでは同じ微分方程式で計算した応答を使っており，推定手順によって元の係数を回復できることを確認した．

```{tip} 電力需要への接続
電力需要にも，日内・曜日・季節による変動がある．異なる周期の正弦・余弦を加えると，複数の時間間隔の変動を表せる．訪日外客数と同様に，観測量を周期関数で直接表す方法と，需要の変化に応答する機器や蓄電量の微分方程式を区別してモデル化する．
```

## まとめ

- **周期性の表現**：振幅・周期・位相で変動の大きさと時間的な配置を表す．
- **入力と応答の区別**：周期関数を右辺に与えると，状態変数の振幅や山の時刻は入力と異なり得る．
- **応答からの推定**：入力と初期値を固定し，計算した応答とデータの残差から，応答の速さを決める緩和係数を推定する．

## 課題

````{warning} 課題1：トレンドと年周期の比較

1. 本文の`periodic_level`・残差関数・推定・描画をコピーし，周期項を除いた直線 $b_0+b_1t$ のモデルも同じ期間に当てはめよ．関数名を`trend_level`・`residuals_trend`，係数を`beta_trend`，計算結果を`g_trend`とせよ．<span style="color:red">各モデルのRMSEをNotebookに出力せよ</span>．
2. 本文の描画コードに直線モデルの結果を追加し，<span style="color:red">観測値・二つの計算値・残差の比較図をNotebookに出力せよ</span>．
````

````{visible-answer} 課題1の解答例

**1．RMSEの比較**

本文の関数から正弦・余弦の項を除き，係数を二つにする．

<!-- cell:homework1_fit -->
```python
def trend_level(t, beta_trend):
    b0, b1 = beta_trend
    return b0 + b1 * t


def residuals_trend(beta_trend, t_obs, y_obs):
    return trend_level(t_obs, beta_trend) - y_obs


beta_initial = [100.0, 20.0]
result = least_squares(residuals_trend, beta_initial, args=(t_obs, y_obs))
beta_trend = result.x
g_trend = trend_level(t_obs, beta_trend)
residual_trend = g_trend - y_obs
rmse_trend = np.sqrt(np.mean(residual_trend ** 2))
print(f"トレンドのみのRMSE: {rmse_trend:.1f} 万人/月")
print(f"トレンド＋年周期のRMSE: {rmse_fit:.1f} 万人/月")
```

<!-- output:homework1_fit -->
```text
トレンドのみのRMSE: 20.2 万人/月
トレンド＋年周期のRMSE: 18.0 万人/月
```

**2．比較図**

本文の2段の図に，直線モデルの計算値と残差を追加する．

<!-- cell:homework1_plot -->
```python
fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True)
axes[0].plot(t_obs + 2012, y_obs, color="black", marker="o", markersize=3, label="観測値")
axes[0].plot(t_obs + 2012, g_fit, color="tab:blue", label="トレンド＋年周期")
axes[0].plot(t_obs + 2012, g_trend, color="tab:orange", label="トレンドのみ")
axes[0].set_title("トレンドと年周期の比較")
axes[0].set_ylabel("訪日外客数 [万人/月]")
axes[0].legend()
axes[1].plot(t_obs + 2012, residual_fit, color="tab:blue", label="トレンド＋年周期")
axes[1].plot(t_obs + 2012, residual_trend, color="tab:orange", label="トレンドのみ")
axes[1].axhline(0, color="black", linewidth=0.8)
axes[1].set_ylabel("残差 [万人/月]")
axes[1].set_xlabel("年")
axes[1].legend()
for ax in axes:
    ax.grid(True)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework1.png", dpi=150)
plt.show()
```

![直線モデルと周期モデルの比較](figs/09/homework1.png)

年周期を加えることで，同じ期間の残差二乗和は小さくなる．ただし残差には，直線トレンドと実際の増加の違いなども残る．
````

**課題2のデータ**

`periodic_response_practice.csv`は，既知の年周期入力 $g(t)=200+20\sin(2\pi t)$ と初期条件 $x(0)=200$ から計算した応答に，観測誤差を加えた人工データである．緩和係数は本文と異なる値で作成している．

- `elapsed_years`：初期条件を与えた時刻からの経過年数．0〜3年の37時点を収録．
- `response`：誤差を含む応答の値（万人/月）．初期条件には，既知の200を使う．

````{warning} 課題2：応答データからの緩和係数の推定

1. [本文の推定手順](#relaxation-estimation)を使い，配布CSVの応答から緩和係数を推定せよ．データを`response_data`に読み込み，`elapsed_years`を`t_response`，`response`を`y_response`に入れよ．入力・周期・初期条件・探索の開始値・範囲は本文と同じにし，<span style="color:red">推定係数・時定数・RMSEをNotebookに出力せよ</span>．
2. 本文の描画コードを使い，`t_demo`上の入力と推定した応答を曲線で，`t_response`上の人工観測値を点で示せ．推定した応答を`x_est_demo`に保存し，<span style="color:red">三つを重ねた比較図をNotebookに出力せよ</span>．
````

````{visible-answer} 課題2の解答例

**1．緩和係数・時定数・RMSE**

本文のCSVの読み込みを使い，課題用の応答データを確認する．

<!-- cell:homework2_read -->
```python
response_data = pd.read_csv(DATA_DIR / "periodic_response_practice.csv")
print(response_data.head())
```

<!-- output:homework2_read -->
```text
   elapsed_years    response
0       0.000000  199.800086
1       0.083333  201.545799
2       0.166667  205.863589
3       0.250000  211.807426
4       0.333333  214.255926
```

本文の`t_demo`と`x_response`に代えて，配布CSVの時刻と応答を使う．入力と初期条件は本文の設定を保つ．

<!-- cell:homework2_data -->
```python
t_response = response_data["elapsed_years"].values
y_response = response_data["response"].values
period = 1.0
x_initial = 200.0
```

**時刻と応答の配列を入れ替えることで，同じ残差関数を配布データに適用できる**．本文の推定コードをそのまま実行する．

<!-- cell:homework2_fit -->
```python
theta_initial = [3.0]
result_response = least_squares(
    residuals_response, theta_initial,
    args=(t_response, y_response, x_initial, period),
    bounds=([0.1], [100.0]),
)
lam_est = result_response.x[0]
```

本文と同じ計算で推定結果を表示する．

<!-- cell:homework2_report -->
```python
x_est = predict_response(lam_est, t_response, x_initial, period)
rmse_response = np.sqrt(np.mean((x_est - y_response) ** 2))
print("停止条件:", result_response.success)
print(f"推定した緩和係数: {lam_est:.2f} 1/年")
print(f"時定数: {12 / lam_est:.2f} か月")
print(f"RMSE: {rmse_response:.2f} 万人/月")
```

<!-- output:homework2_report -->
```text
停止条件: True
推定した緩和係数: 5.89 1/年
時定数: 2.04 か月
RMSE: 0.63 万人/月
```

**2．入力・人工観測値・推定した応答の比較図**

描画用の細かい時刻で，同じ推定係数による応答を計算する．

<!-- cell:homework2_calc -->
```python
x_est_demo = predict_response(lam_est, t_demo, x_initial, period)
g_demo = periodic_target(t_demo, period)
```

本文の入力と応答の図に，配布データの点を追加する．

<!-- cell:homework2_plot -->
```{code-block} python
:linenos:
:emphasize-lines: 4
:class: code-focus

fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_demo, g_demo, color="black", linestyle="--", label="目標値 g(t)")
ax.plot(t_demo, x_est_demo, color="tab:blue", label="推定した応答")
ax.plot(t_response, y_response, color="tab:orange", marker="o", linestyle="none", markersize=4, label="人工観測値")
ax.set_title("応答データからの緩和係数の推定")
ax.set_xlabel("経過時間 [年]")
ax.set_ylabel("月次水準 [万人/月]")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework2.png", dpi=150)
plt.show()
```

![人工観測データから推定した緩和モデルの応答](figs/09/homework2.png)

入力より小さい振幅と遅い山の時刻を，推定した応答が再現している．RMSEは，推定した応答と人工観測値の差の大きさを表す．
````

### 提出先・期限

- 提出場所：WebClass「第9回課題」．
- 提出物：`README.md`とNotebookファイル`periodic_forcing.ipynb`．
- 提出期限：2026年12月5日(土)23:59．

## 自主学習用の発展課題

### 半年周期の追加

````{note} 発展課題1：半年周期の追加

本文の`periodic_level`に半年周期の正弦・余弦を追加し，同じ2012〜2019年のデータを使う．

1. 係数を六つに増やして再推定し，<span style="color:red">本文のモデルと今回のモデルのRMSEを出力せよ</span>．
2. 本文の描画コードに新しい計算値を追加し，<span style="color:red">比較図をNotebookに出力せよ</span>．
3. 当てはめの改善と係数の増加を踏まえ，モデルを比較するために<span style="color:red">追加で確認したいことを一つ述べよ</span>．
````

````{visible-answer} 発展課題1の解答例

**1．RMSEの比較**

本文の関数に周期0.5年の項を追加する．残差関数と推定の手順は同じである．

<!-- cell:advanced_fit -->
```python
def periodic_level_two(t, beta_two):
    b0, b1, bs, bc, bs2, bc2 = beta_two
    return (b0 + b1 * t + bs * np.sin(2 * np.pi * t) + bc * np.cos(2 * np.pi * t)
            + bs2 * np.sin(4 * np.pi * t) + bc2 * np.cos(4 * np.pi * t))


def residuals_two(beta_two, t_obs, y_obs):
    return periodic_level_two(t_obs, beta_two) - y_obs


beta_initial = [100.0, 20.0, 0.0, 0.0, 0.0, 0.0]
result = least_squares(residuals_two, beta_initial, args=(t_obs, y_obs))
beta_two = result.x
g_two = periodic_level_two(t_obs, beta_two)
residual_two = g_two - y_obs
rmse_two = np.sqrt(np.mean(residual_two ** 2))
print(f"年周期のRMSE: {rmse_fit:.2f} 万人/月")
print(f"年周期＋半年周期のRMSE: {rmse_two:.2f} 万人/月")
```

<!-- output:advanced_fit -->
```text
年周期のRMSE: 18.00 万人/月
年周期＋半年周期のRMSE: 17.95 万人/月
```

**2．比較図**

本文の観測値と周期モデルの図に，半年周期を追加した結果を重ねる．

<!-- cell:advanced_plot -->
```python
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(t_obs + 2012, y_obs, color="black", marker="o", markersize=3, label="観測値")
ax.plot(t_obs + 2012, g_fit, color="tab:blue", label="年周期")
ax.plot(t_obs + 2012, g_two, color="tab:orange", linestyle="--", label="年周期＋半年周期")
ax.set_title("半年周期を追加した当てはめ")
ax.set_xlabel("年")
ax.set_ylabel("訪日外客数 [万人/月]")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "advanced.png", dpi=150)
plt.show()
```

![半年周期の追加](figs/09/advanced.png)

**3．追加の確認**：係数を固定して別の期間の誤差を比較する．係数を増やすと同じ期間への当てはまりは改善し得るため，未使用データでも改善するかを確かめる．
````


### 周期応答の解析解と緩和係数の識別

一般の周期入力を $g(t)=m+A\sin(\omega t)$ とする． $m$ は基準値， $A>0$ は入力の振幅で，いずれも $x$ と同じ単位を持つ． $\omega=2\pi/T$ は角周波数（ラジアン/年）， $T>0$ は周期（年）である．緩和係数 $\lambda>0$ と初期値 $x(0)=x_0$ を与える．

**周期解**は，入力と同じ周期で繰り返す解を指す．ここでは $x_{\mathrm{p}}(t)$ と書く．

````{note} 発展課題2：解析解による応答の検証

1. $x_{\mathrm{p}}(t)=m+a\sin(\omega t)+b\cos(\omega t)$ と置き，微分方程式 $x'=\lambda(g-x)$ に代入せよ．係数比較から $a,b$ を求め，<span style="color:red">初期条件も満たす解 $x(t)$ を導け</span>．周期解との差が満たす微分方程式に注目せよ．
2. 本文と同じ $m=200$， $A=20$， $T=1$， $\lambda=12$， $x_0=200$ を使え．導いた解析解を`t_demo`で計算し，本文の`x_response`と重ねた<span style="color:red">解析解と数値解の比較図をNotebookに出力せよ</span>．
3. 周期解の振幅を $B=\sqrt{a^2+b^2}$ とする．入力の $A,T$ が既知のとき， $0<B<A$ から $\lambda$ を求める式を導き， $B$ が $A$ に近いと推定値が観測誤差に敏感になる理由を，<span style="color:red">式とその説明を用いて答えよ</span>．
````

````{visible-answer} 発展課題2の解答例

**1．主張**

 $\lambda>0$， $\omega>0$ の下で，初期値問題の解は

$$
\begin{aligned}
a&=\frac{A\lambda^2}{\lambda^2+\omega^2},\qquad
b=-\frac{A\lambda\omega}{\lambda^2+\omega^2},\\
x(t)&=m+a\sin(\omega t)+b\cos(\omega t)
       +(x_0-m-b)e^{-\lambda t}
\end{aligned}
$$

である．

**証明・ステップ1：周期解の係数比較**

仮定した周期解を微分し，右辺へ代入する．

$$
\omega a\cos(\omega t)-\omega b\sin(\omega t)
=\lambda\bigl((A-a)\sin(\omega t)-b\cos(\omega t)\bigr).
$$

正弦と余弦の係数をそれぞれ比較すると

$$
-\omega b=\lambda(A-a),\qquad \omega a=-\lambda b.
$$

第2式から $b=-\omega a/\lambda$ を得る．これを第1式へ代入して

$$
\frac{\omega^2}{\lambda}a=\lambda(A-a)
\quad\Longrightarrow\quad
(\lambda^2+\omega^2)a=\lambda^2A
$$

となり，主張の $a,b$ が得られる．

**証明・ステップ2：周期解との差**

解と周期解の差を $z=x-x_{\mathrm{p}}$ と置くと，入力項が消えて $z'=-\lambda z$ となる．したがって $z(t)=z(0)e^{-\lambda t}$ であり， $z(0)=x_0-m-b$ より解の式を得る．この差を**過渡成分**といい，初期条件に依存して指数関数的に減衰する．

**初期条件と長時間後の確認**

 $t=0$ を代入すると $x(0)=m+b+x_0-m-b=x_0$ となる．また， $t\to\infty$ で過渡成分が0へ近づき，解は周期解に近づく．

**2．解析解と数値解の比較**

本文の入力条件と初期値を使い，導いた式を配列で計算する．

<!-- cell:advanced_response_exact -->
```python
period = 1.0
lam = 12.0
x0 = 200.0
m = 200.0
A = 20.0
omega = 2 * np.pi / period
a = A * lam ** 2 / (lam ** 2 + omega ** 2)
b = -A * lam * omega / (lam ** 2 + omega ** 2)
x_exact = (m + a * np.sin(omega * t_demo) + b * np.cos(omega * t_demo)
           + (x0 - m - b) * np.exp(-lam * t_demo))
```

- **コードの補足**：`np.exp`は指数関数を配列の各要素に適用する．最後の項が初期条件による過渡成分である．

本文の目標値と応答の図に，解析解を破線で追加する．

<!-- cell:advanced_response_plot -->
```{code-block} python
:linenos:
:emphasize-lines: 4
:class: code-focus

fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_demo, g_demo, color="black", linestyle="--", label="目標値 g(t)")
ax.plot(t_demo, x_response, color="tab:blue", label="数値解")
ax.plot(t_demo, x_exact, color="tab:orange", linestyle="--", label="解析解")
ax.set_title("周期入力への応答：解析解と数値解")
ax.set_xlabel("経過時間 [年]")
ax.set_ylabel("月次水準 [万人/月]")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "advanced_response.png", dpi=150)
plt.show()
```

![解析解と数値解の比較](figs/09/advanced_response.png)

解析解と数値解は図上でほぼ重なる．入力だけでなく過渡成分を含めることで，計算開始直後も本文の初期条件と一致する．

**3．振幅からの推定と誤差の影響**

係数の式から，周期解の振幅は

$$
B=\sqrt{a^2+b^2}=\frac{A\lambda}{\sqrt{\lambda^2+\omega^2}}
$$

となる．両辺を二乗して整理すると

$$
B^2\omega^2=\lambda^2(A^2-B^2),\qquad
\lambda=\frac{\omega B}{\sqrt{A^2-B^2}}.
$$

 $B\to A$ では分母が0に近づく．さらに

$$
\frac{d\lambda}{dB}=\frac{\omega A^2}{(A^2-B^2)^{3/2}}
$$

も大きくなるため，振幅の小さな測定誤差が，緩和係数の大きな変化につながる．**入力と応答の振幅がほぼ等しい場合は，振幅だけから緩和係数を精度よく決めにくい**．第5・7回の，計算結果がほぼ同じになるパラメタを区別しにくい状況と対応する．
````
