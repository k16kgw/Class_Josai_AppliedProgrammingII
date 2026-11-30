---
downloads:
  - file: ../data/covid19_new_cases_daily.csv
    filename: covid19_new_cases_daily.csv
    title: covid19_new_cases_daily.csv
---

# 第11回　感染症モデル

### 今回の位置付け

1. 現象の理解
2. <span style="color:red">仮定の設定</span>
3. <span style="color:red">数理モデルの構築</span>
4. <span style="color:red">数値シミュレーション</span>
5. データとの比較
6. パラメタ推定
7. モデルの検証と改善

- **第10回**：個体群間の接触を二つの個体数の積で表した．
- **第11回**：感染可能な人と感染性を持つ人の接触をモデル化し，区画間の移動を計算する．

### 到達目標

今回は**区画の間を移る人数の収支**と，**感染性を持つ人数と日別の新規感染者数の区別**を扱う．

- **立式**：SIRの三つの区画を定義し，移行する人数の流れから連立系を作れる．
- **増減の条件**：基本再生産数と初期の感受性者数から，感染者数が増える条件を説明できる．
- **観測との対応**：状態変数から日別の新規感染者数を計算し，報告データとの対応を説明できる．

<!--
105分の目安：準備・データ確認15分，仮定・立式と演習1に25分，保存則・再生産数と演習2に25分，観測量と演習3に20分，まとめ・課題説明10分，予備10分．発展課題は自主学習用．
-->

## 準備

````{note} 演習0：作業フォルダとNotebookの準備

1. 第11回のフォルダを作成せよ．

```bash
mkdir -p ~/applied_programming_ii/11/notebooks
mkdir -p ~/applied_programming_ii/11/reports/figures
cd ~/applied_programming_ii/11
```

作成するファイルは次のとおりである．データは共通の`data`フォルダに保存する．

```text
applied_programming_ii/
├── data/
│   └── covid19_new_cases_daily.csv
└── 11/
    ├── README.md
    ├── notebooks/
    │   └── sir_model.ipynb
    └── reports/figures/
```

2. ページタイトル右上のダウンロードボタンからCSVを取得し，共通の`data`フォルダに保存せよ．
3. `notebooks`フォルダにPythonのNotebookを新規作成し，`sir_model.ipynb`として保存せよ．以下のコードはこのNotebookで実行せよ．
4. `11`フォルダに`README.md`を作成し，次の解答欄を記入せよ．

```markdown
# 応用プログラミングII 第11回

- 氏名：
- 学籍番号：

## 演習1：区画間移動の実装
1. （Notebookに関数を定義）
## 演習2：感染率の変更
1. （Notebookに比較図を出力）
2. （Notebookに基本再生産数を出力）
## 演習3：状態変数と日別人数
1. （Notebookに比較図を出力）
2. 観測データと比較する量：
## 課題1：平均感染性期間の変更
1. （Notebookに基本再生産数を出力）
2. （Notebookに比較図を出力）
## 課題2：初めから免疫を持つ人の導入
1. （Notebookに比較図を出力）
2. 計算開始時の増減とその理由：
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
PROJECT_DIR = Path.home() / "applied_programming_ii" / "11"
DATA_DIR = Path.home() / "applied_programming_ii" / "data"
FIGURE_DIR = PROJECT_DIR / "reports" / "figures"
FIGURE_DIR.mkdir(parents=True, exist_ok=True)
```

````

## 復習と報告データの確認

- **連立系**：状態変数の数だけ変化率を返す．第10回の2成分から3成分へ増やす．
- **収支**：区画から出た人数は，移動先の区画へ同じ人数だけ入る．

厚生労働省の[公開データ](https://www.mhlw.go.jp/stf/covid-19/open-data.html)から作成した授業用CSVを使う．各列は報告日別の新規陽性者数（人）であり，全国・埼玉県・東京都を収録している．

日付を日時型として読み込む．

<!-- cell:read -->
```python
cases = pd.read_csv(DATA_DIR / "covid19_new_cases_daily.csv", parse_dates=["date"])
```

列名・期間・欠損値を確認する．

<!-- cell:inspect -->
```python
print(cases.head())
print("期間:", cases["date"].min().date(), "〜", cases["date"].max().date())
print(cases.isna().sum().to_string())
```

<!-- output:inspect -->
```text
        date  new_cases_japan  new_cases_saitama  new_cases_tokyo
0 2020-01-16                1                  0                0
1 2020-01-17                0                  0                0
2 2020-01-18                0                  0                0
3 2020-01-19                0                  0                0
4 2020-01-20                0                  0                0
期間: 2020-01-16 〜 2023-05-08
date                 0
new_cases_japan      0
new_cases_saitama    0
new_cases_tokyo      0
```

全国の2022年7〜9月の報告数を取り出す．

<!-- cell:data_prepare -->
```python
wave = cases[(cases["date"] >= "2022-07-01") & (cases["date"] <= "2022-09-30")].copy()
```

報告日の順に日別人数を描く．

<!-- cell:data_plot -->
```python
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(wave["date"], wave["new_cases_japan"], color="black")
ax.set_title("全国の報告日別新規陽性者数（2022年7〜9月）")
ax.set_xlabel("報告日")
ax.set_ylabel("日別の新規陽性者数 [人]")
ax.grid(True)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "data.png", dpi=150)
plt.show()
```

![報告日別の新規陽性者数](figs/11/data.png)

この波を考える出発点として，以下では仮想の集団の感染を計算する．報告数には検査・報告の遅れや報告される割合も関わるため，実測値への当てはめにはその過程の仮定が必要となる．

## 区画間移動とSIRモデル

### 仮定と方程式

- **閉じた集団**：対象期間中の出生・死亡・転入・転出を省略し，総人数を一定とする．
- **接触**：集団が一様に混ざり，感染性を持つ人が感受性者と接触する頻度を，感受性者の割合に比例させる．
- **移行**：感染した直後から感染性を持ち，一定の率で感染伝播に関与しない区画へ移る．移行後は対象期間中に再感染しないとする．

この仮定に対応する**SIRモデル**は，次の三本の式である．

$$
S'=-\beta SI/N,\qquad
I'=\beta SI/N-\gamma I,\qquad
R'=\gamma I.
$$

- $t$ ：経過時間（日）．
- $S(t)$ ：感受性者数（人）．感染する可能性がある人の数．第8回の貯留量とは別の記号の使い方である．
- $I(t)$ ：感染性を持つ人数（人）．他の人へ感染させる可能性がある人の数．
- $R(t)$ ：除去者数（人）．回復・隔離などにより感染伝播へ関与しない人の数．
- $N=S+I+R$ ：一定の総人数（人）．
- $\beta>0$ ：感染率（1/日）．全員が感受性者であるときの，感染性を持つ人一人あたりの新規感染の発生率．
- $\gamma>0$ ：除去率（1/日）．感染性を持つ人が感染伝播に関与しなくなる率．一定率で除去される仮定の下では，感染性を持ち始めてから除去されるまでの平均時間である**平均感染性期間**は $1/\gamma$ 日となる．

第10回と同様に積 $SI$ を使うが，感受性者の**割合**を $S/N$ としている．流れ $\beta SI/N$ は $S$ から出て $I$ に入り，流れ $\gamma I$ は $I$ から出て $R$ に入る．モデルの背景は[感染症の数理モデルの研究論文](https://www.nature.com/articles/s41592-020-0822-z)も参照できる．

### 右辺の実装

````{note} 演習1：区画間移動の実装

1. 各区画への流入・流出を確認して【】を埋め，<span style="color:red">右辺の関数を定義せよ</span>．

移行する人数の率を先に計算し，三つの変化率を返す．

```python
def sir_rhs(t, state, beta, gamma, N):
    S, I, R = state
    infection = beta * S * I / N
    removal = gamma * I
    return 【S・I・Rの変化率を順に並べたリスト】
```

````

````{visible-answer} 演習1の解答例

同じ流れを，移動元では負，移動先では正として書く．

<!-- cell:rhs -->
```python
def sir_rhs(t, state, beta, gamma, N):
    S, I, R = state
    infection = beta * S * I / N
    removal = gamma * I
    return [-infection, infection - removal, removal]
```

````

## 数値計算と増減の条件

### 計算関数と初期条件

総人数・係数・初期の感染者数と除去者数から，感受性者数を求めて計算する．

初期値を三つ並べ，数値解の3行を返す．

<!-- cell:simulate_function -->
```python
def simulate_sir(beta, gamma, N, I0, R_initial, t_eval):
    S_initial = N - I0 - R_initial
    sol = solve_ivp(sir_rhs, (t_eval[0], t_eval[-1]),
                    [S_initial, I0, R_initial], t_eval=t_eval,
                    args=(beta, gamma, N), rtol=1e-8, atol=1e-7)
    return sol.y
```

- **コードの補足**：戻り値は3行の配列で，各行が時刻順の`S,I,R`に対応する．初期人数はすべて0以上になるよう設定する．

仮想の10万人の集団を160日間計算する．

<!-- cell:base -->
```python
N = 100000.0
beta, gamma = 0.3, 0.1
I0, R_initial = 100.0, 0.0
t_eval = np.arange(161, dtype=float)
S, I, R = simulate_sir(beta, gamma, N, I0, R_initial, t_eval)
print(f"感染者数の最大値: {I.max():.0f} 人")
print(f"総人数の最大のずれ: {np.max(np.abs(S + I + R - N)):.2e} 人")
```

<!-- output:base -->
```text
感染者数の最大値: 30062 人
総人数の最大のずれ: 5.82e-11 人
```

三本の式を足すと $S'+I'+R'=0$ となるため， $S+I+R=N$ が保たれる．数値解でもそのずれを確認した．

三つの区画の人数を同じ時間軸に描く．

<!-- cell:base_plot -->
```python
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_eval, S, color="gray", label="感受性者 S")
ax.plot(t_eval, I, color="tab:blue", label="感染性を持つ人 I")
ax.plot(t_eval, R, color="tab:orange", label="除去者 R")
ax.set_title("SIRモデルの三つの区画")
ax.set_xlabel("経過時間 [日]")
ax.set_ylabel("人数 [人]")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "base.png", dpi=150)
plt.show()
```

![SIRモデルの三つの区画](figs/11/base.png)

### 基本再生産数と感染者数の増減

- **基本再生産数** $\mathcal R_0$ ：全員が感受性者である集団で，一人の感染者が感染性を失うまでに生む新規感染者数の期待値．このモデルでは感染の発生率と平均感染性期間の積 $\beta/\gamma$ である．
- **実効再生産数** $\mathcal R_{\mathrm{eff}}(t)$ ：その時刻の感受性者の割合を反映した $\mathcal R_0 S(t)/N$ ．

$$
I'=\gamma I\left(\mathcal R_0\frac{S}{N}-1\right).
$$

 $I>0$ では $\mathcal R_{\mathrm{eff}}>1$ なら増加，1未満なら減少する． $\mathcal R_0$ は初期除去者数の記号とは区別し，コードでは`reproduction`とする．

````{note} 演習2：感染率の変更

1. 本文の感染率を0.15（1/日）へ変更し，他の条件を固定せよ．結果を`S_low,I_low,R_low`へ保存し，基本条件の`I`と重ねた<span style="color:red">比較図を出力せよ</span>．
2. 基本条件と変更後の<span style="color:red">基本再生産数を出力せよ</span>．

````

````{visible-answer} 演習2の解答例

感染率のみを変え，本文の計算関数を呼ぶ．

<!-- cell:ex2_calc -->
```{code-block} python
:emphasize-lines: 1
:class: code-focus

beta_low = 0.15
S_low, I_low, R_low = simulate_sir(beta_low, gamma, N, I0, R_initial, t_eval)
```

感染性を持つ人数を重ねて比較する．

<!-- cell:ex2_plot -->
```python
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_eval, I, color="tab:blue", label="基本条件")
ax.plot(t_eval, I_low, color="tab:orange", linestyle="--", label="変更後")
ax.set_xlabel("経過時間 [日]")
ax.set_ylabel("感染性を持つ人数 [人]")
ax.set_title("感染率による流行の違い")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise2.png", dpi=150)
plt.show()
```

![感染率を変えた場合](figs/11/exercise2.png)

感染率を除去率で割り，基本再生産数を求める．

<!-- cell:ex2_report -->
```python
print(f"基本条件の基本再生産数: {beta / gamma:.1f}")
print(f"変更後の基本再生産数: {beta_low / gamma:.1f}")
```

<!-- output:ex2_report -->
```text
基本条件の基本再生産数: 3.0
変更後の基本再生産数: 1.5
```

````

## 観測量と状態変数の対応

### 日別の新規感染者数

**感染性を持つ人数** $I(t)$ と，**一日の間に新しく感染した人数**は，異なる量である．モデルの瞬間的な新規感染発生率は $c(t)=\beta S(t)I(t)/N$（人/日）である．時刻 $t_i$ から1日間の新規感染者数を $D_i$（人）とすると，

$$
D_i=\int_{t_i}^{t_i+1}c(u)\,du=S(t_i)-S(t_i+1)
$$

となる．添字 $i$ は日区間の番号， $u$ は積分の変数である．1日刻みの数値解の隣接差から，この日別人数を求められる．

隣り合う日の感受性者数の差を取り，日区間の中央に配置する．

<!-- cell:incidence -->
```python
daily = S[:-1] - S[1:]
t_daily = t_eval[:-1] + 0.5
print(f"モデルの日別新規感染者数の最大値: {daily.max():.0f} 人")
```

- **コードの補足**：`S[:-1]`と`S[1:]`は，日区間の始めと終わりを対応させる．161時点の状態から160日区間の人数を求める．

<!-- output:incidence -->
```text
モデルの日別新規感染者数の最大値: 4146 人
```

````{note} 演習3：状態変数と日別人数

1. 本文の描画コードを使い，上段に`t_eval,I`，下段に`t_daily,daily`を描く<span style="color:red">2段の比較図を出力せよ</span>．
2. 冒頭の報告日別データに対応させるべきモデルの量を，<span style="color:red">状態変数との違いを含めて2文程度で説明せよ</span>．

````

````{visible-answer} 演習3の解答例

人数の意味を混同しないよう，状態と日別人数を別の段に表示する．

<!-- cell:ex3_plot -->
```python
fig, axes = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
axes[0].plot(t_eval, I, color="tab:blue")
axes[0].set_ylabel("感染性を持つ人数 [人]")
axes[0].set_title("状態変数と日別の新規感染者数")
axes[1].plot(t_daily, daily, color="tab:orange")
axes[1].set_ylabel("日別新規感染者数 [人]")
axes[1].set_xlabel("経過時間 [日]")
for ax in axes:
    ax.grid(True)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise3.png", dpi=150)
plt.show()
```

![状態変数と日別人数の比較](figs/11/exercise3.png)

**2．対応**：日別の新規陽性者数に対応させる出発点は，モデルの新規感染者数である．感染性を持つ人数`I`はその時刻の状態であり，日別の新規人数とは区別し，さらに検査や報告の過程を観測モデルに加える必要がある．

````

## まとめ

- **区画の収支**：人が移る流れを，移動元と移動先で同じ大きさ・逆の符号で記述する．
- **増減の条件**：感染者数の増減は，基本再生産数と残る感受性者の割合で決まる．
- **観測モデル**：状態変数と日別の新規人数を区別し，観測データの集計方法に対応させる．

## 課題

````{warning} 課題1：平均感染性期間の変更

1. 平均感染性期間を5日に変更し，感染率は本文の0.3（1/日）に固定せよ．除去率を`gamma_short`へ保存し，<span style="color:red">基本再生産数を出力せよ</span>．
2. 結果を`S_short,I_short,R_short`へ保存し，演習2の描画を使って，<span style="color:red">本文の感染者数との比較図を出力せよ</span>．

````

````{visible-answer} 課題1の解答例

平均感染性期間の逆数を除去率に使う．

<!-- cell:hw1_calc -->
```{code-block} python
:emphasize-lines: 1
:class: code-focus

gamma_short = 1 / 5
print(f"基本再生産数: {beta / gamma_short:.1f}")
S_short, I_short, R_short = simulate_sir(beta, gamma_short, N, I0, R_initial, t_eval)
```

<!-- output:hw1_calc -->
```text
基本再生産数: 1.5
```

演習2の変更後の系列を置き換えて比較する．

<!-- cell:hw1_plot -->
```python
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_eval, I, color="tab:blue", label="基本条件")
ax.plot(t_eval, I_short, color="tab:orange", linestyle="--", label="変更後")
ax.set_xlabel("経過時間 [日]")
ax.set_ylabel("感染性を持つ人数 [人]")
ax.set_title("平均感染性期間を5日とした場合")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework1.png", dpi=150)
plt.show()
```

![平均感染性期間の変更](figs/11/homework1.png)

````

### 課題2の準備：初期の免疫の扱い

初めから感染伝播に関与せず，再感染しない人を $R(0)$ に含める仮定を置く． $S(0)=N-I(0)-R(0)$ なので，本文の計算関数は初期除去者数を変えるだけでこの条件を扱える．

````{warning} 課題2：初めから免疫を持つ人の導入

1. 本文の係数と総人数を固定し，初期除去者数を80000人に変えよ．結果を`S_immune,I_immune,R_immune`へ保存し，<span style="color:red">基本条件の感染者数と重ねた図を出力せよ</span>．
2. 計算開始時の実効再生産数を式から求め，<span style="color:red">感染者数の初期の増減を理由とともに説明せよ</span>．

````

````{visible-answer} 課題2の解答例

初期除去者数だけを変更する．

<!-- cell:hw2_calc -->
```{code-block} python
:emphasize-lines: 1
:class: code-focus

R_immune_initial = 80000.0
S_immune, I_immune, R_immune = simulate_sir(beta, gamma, N, I0, R_immune_initial, t_eval)
reproduction_initial = (beta / gamma) * S_immune[0] / N
print(f"初期の実効再生産数: {reproduction_initial:.3f}")
```

<!-- output:hw2_calc -->
```text
初期の実効再生産数: 0.597
```

演習2の図と同じ方法で，初期条件の違いを重ねる．

<!-- cell:hw2_plot -->
```python
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_eval, I, color="tab:blue", label="基本条件")
ax.plot(t_eval, I_immune, color="tab:orange", linestyle="--", label="変更後")
ax.set_xlabel("経過時間 [日]")
ax.set_ylabel("感染性を持つ人数 [人]")
ax.set_title("初期除去者数を8万人とした場合")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework2.png", dpi=150)
plt.show()
```

![初期免疫の仮定による違い](figs/11/homework2.png)

**2．増減**：初期の実効再生産数は0.597で1未満なので，感染者数は計算開始時から減少する．これは，初期感受性者数が19900人となり，感染による流入より除去による流出が大きくなるためである．

````

### 提出先・期限

- 提出場所：WebClass「第11回課題」．
- 提出物：`README.md`とNotebookファイル`sir_model.ipynb`．
- 提出期限：2026年12月19日(土)23:59．

## 自主学習用の発展課題

### 感染性獲得までの待ち時間

感染してから感染性を持つまでの区画 $E(t)$（人）を追加すると，**SEIRモデル**となる．この待ち時間は，感染から発症までの潜伏期間とは区別する．新たな係数 $\sigma>0$（1/日）は感染性を獲得する率であり，平均待ち時間を $1/\sigma$ 日とする．

$$
S'=-\beta SI/N,\quad E'=\beta SI/N-\sigma E,\quad
I'=\sigma E-\gamma I,\quad R'=\gamma I.
$$

総人数は $S+E+I+R=N$ である．

````{note} 発展課題：SEIRへの拡張

1. 本文の`sir_rhs`と`simulate_sir`を参考に，状態を`[S,E,I,R]`へ増やせ．初期の`E`を0人，平均待ち時間を3日として，<span style="color:red">SEIRの関数を定義し数値計算せよ</span>．その他の条件は本文と同じにし，結果を`S_seir,E_seir,I_seir,R_seir`に保存せよ．
2. 本文の`I`と`I_seir`を重ねた<span style="color:red">比較図を出力せよ</span>．

````

````{visible-answer} 発展課題の解答例

区画を一つ増やし，感染による流入先をEへ変更する．

<!-- cell:advanced_calc -->
```python
def seir_rhs(t, state, beta, gamma, sigma, N):
    S, E, I, R = state
    infection = beta * S * I / N
    onset = sigma * E
    removal = gamma * I
    return [-infection, infection - onset, onset - removal, removal]


def simulate_seir(beta, gamma, sigma, N, E0, I0, R_initial, t_eval):
    S_initial = N - E0 - I0 - R_initial
    sol = solve_ivp(seir_rhs, (t_eval[0], t_eval[-1]),
                    [S_initial, E0, I0, R_initial], t_eval=t_eval,
                    args=(beta, gamma, sigma, N), rtol=1e-8, atol=1e-7)
    return sol.y


sigma = 1 / 3
S_seir, E_seir, I_seir, R_seir = simulate_seir(beta, gamma, sigma, N, 0.0, I0, R_initial, t_eval)
print(f"総人数の最大のずれ: {np.max(np.abs(S_seir + E_seir + I_seir + R_seir - N)):.2e} 人")
```

<!-- output:advanced_calc -->
```text
総人数の最大のずれ: 4.37e-11 人
```

演習2の描画を使い，待ち時間を追加した感染者数を比較する．

<!-- cell:advanced_plot -->
```python
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_eval, I, color="tab:blue", label="基本条件")
ax.plot(t_eval, I_seir, color="tab:orange", linestyle="--", label="SEIR")
ax.set_xlabel("経過時間 [日]")
ax.set_ylabel("感染性を持つ人数 [人]")
ax.set_title("感染性獲得までの待ち時間の追加")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "advanced.png", dpi=150)
plt.show()
```

![SIRとSEIRの比較](figs/11/advanced.png)

追加の区画で待つため，同じ感染率でも感染が次の感染へつながる時間が変わる．なお，新規感染はSからEへの移行であり，EからIへの移行は感染性の獲得を表す．

````
