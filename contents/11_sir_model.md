---
downloads:
  - file: ../data/covid19_new_cases_daily.csv
    filename: covid19_new_cases_daily.csv
    title: 報告日別新規陽性者数（CSV）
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
- **第11回**：感染可能な人と感染性を持つ人の接触をモデル化し，集団を区画（コンパートメント）に分けて人数の移動を計算する．

### 到達目標

今回は**同じ集団の中で感染の状態が変わる過程**を，区画間の人数の移動として表す．第10回の相平面を使い，感染性を持つ人数が増加から減少へ切り替わる条件と，報告データに対応する量を調べる．

- **立式**：三つの区画 $S,I,R$ を説明し，移行する人数の流れから連立系を作れる．
- **増減の条件**：基本再生産数と初期の感受性者数から，感染性を持つ人数 $I(t)$ が増える条件を説明できる．
- **相平面の解析**：感受性者数と感染性を持つ人数の軌道から，感染性を持つ人数 $I(t)$ のピークの条件と流行の進行方向を説明できる．
- **観測との対応**：状態変数から日別新規感染者数を計算し，報告データとの対応を説明できる．

% 105分の目安：準備・報告データ10分，区画・立式と演習1に20分，保存則・再生産数と演習2に20分，相平面・ピークと演習3に20分，観測量と演習4に20分，まとめ・課題説明5分，操作・質問の予備10分．補足と発展課題は自主学習または時間に余裕がある場合に扱う．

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

2. ページタイトル右上のダウンロードボタンから`covid19_new_cases_daily.csv`を取得し，共通の`data`フォルダに保存せよ．
3. `~/applied_programming_ii/11/notebooks/`にPythonのNotebookを新規作成し，`sir_model.ipynb`として保存せよ．以下のコードはこのNotebookで実行せよ．
4. `11`フォルダに`README.md`を作成し，次の解答欄を記入せよ．

```markdown
# 応用プログラミングII 第11回

- 氏名：
- 学籍番号：

## 演習1：区画間移動の実装
1. （Notebookに関数を定義）

## 演習2：感染伝播率の変更
1. （Notebookに比較図を出力）
2. （Notebookに基本再生産数を出力）

## 演習3：初期に感染性を持つ人数とそのピーク
1. （Notebookに感染性を持つ人数のピークの比較表を出力）
2. （Notebookに相平面の比較図を出力）

## 演習4：状態変数と日別新規感染者数
1. （Notebookに比較図を出力）
2. 観測データと比較する量：

## 課題1：パラメタと初期値によるダイナミクスの変化
1. （Notebookに3条件の比較図を出力）
2. 計算開始時の増減と実効再生産数による説明：

## 課題2：SEIRモデルへの拡張
1. （Notebookに関数を定義して数値計算）
2. （NotebookにSIRモデルとSEIRモデルの比較図を出力）
```

5. 最初のコードセルにライブラリと保存先の設定をまとめて入力し，実行せよ．

ライブラリを読み込み，図の保存先を準備する．

% cell:setup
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

- **連立微分方程式**：第10回と同じく，初期状態と右辺が返す変化率の順序をそろえる．今回は3成分を扱う．
- **収支**：区画から出た人数は移動先の区画へ同じ人数だけ入る．

厚生労働省の[公開データ](https://www.mhlw.go.jp/stf/covid-19/open-data.html)から作成した授業用CSVを使う．各列は報告日別新規陽性者数（人）であり，全国・埼玉県・東京都を収録している．作成記録では元データの日付を報告日として保存しており，厚生労働省の[国内発生動向の資料](https://www.mhlw.go.jp/content/10906000/001043695.pdf)でも報告日別の系列として示されている．

日付を日時型として読み込む．

% cell:read
```python
cases = pd.read_csv(DATA_DIR / "covid19_new_cases_daily.csv", parse_dates=["date"])
```

先頭と末尾のデータ，列名・期間・欠損値を確認する．

% cell:inspect
```python
print(cases.head())
print(cases.tail())
print("期間:", cases["date"].min().date(), "〜", cases["date"].max().date())
print("欠損値の数:")
print(cases.isna().sum().to_string())
```

% output:inspect
```text
        date  new_cases_japan  new_cases_saitama  new_cases_tokyo
0 2020-01-16                1                  0                0
1 2020-01-17                0                  0                0
2 2020-01-18                0                  0                0
3 2020-01-19                0                  0                0
4 2020-01-20                0                  0                0
           date  new_cases_japan  new_cases_saitama  new_cases_tokyo
1204 2023-05-04             7303                236              994
1205 2023-05-05             5793                241              906
1206 2023-05-06             6257                272             1062
1207 2023-05-07            14344                774             2345
1208 2023-05-08             9489                350             1331
期間: 2020-01-16 〜 2023-05-08
欠損値の数:
date                 0
new_cases_japan      0
new_cases_saitama    0
new_cases_tokyo      0
```

収録された全期間について，全国・埼玉県・東京都の日別新規陽性者数を描き，地域ごとの推移と波の繰り返しを確認する．

% cell:data_all_plot
```python
fig, axes = plt.subplots(3, 1, figsize=(10, 8), sharex=True)
axes[0].plot(cases["date"], cases["new_cases_japan"])
axes[0].set_title("全国")
axes[1].plot(cases["date"], cases["new_cases_saitama"])
axes[1].set_title("埼玉県")
axes[2].plot(cases["date"], cases["new_cases_tokyo"])
axes[2].set_title("東京都")
for ax in axes:
    ax.set_ylabel("日別新規陽性者数 [人]")
    ax.grid(True)
axes[2].set_xlabel("報告日")
fig.suptitle("報告日別新規陽性者数の全期間の推移")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "data_all.png", dpi=150)
plt.show()
```

- **コードの補足**：`sharex=True`で3枚の図の横軸を共通にし，同じ時期の推移を比較する．

![全国・埼玉県・東京都の報告日別新規陽性者数の全期間の推移](figs/11/data_all.png)

全国の2022年7〜9月の報告数を取り出す．

% cell:data_prepare
```python
wave = cases[(cases["date"] >= "2022-07-01") & (cases["date"] <= "2022-09-30")].copy()
```

報告日の順に日別人数を描く．

% cell:data_plot
```python
fig, ax = plt.subplots(figsize=(9, 4))
ax.plot(wave["date"], wave["new_cases_japan"])
ax.set_title("全国の報告日別新規陽性者数（2022年7〜9月）")
ax.set_xlabel("報告日")
ax.set_ylabel("日別新規陽性者数 [人]")
ax.grid(True)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "data.png", dpi=150)
plt.show()
```

![報告日別新規陽性者数](figs/11/data.png)

この波を考える出発点として，以下では仮想の集団の感染を計算する．報告数には検査・報告の遅れや報告される割合も関わるため，実測値への当てはめにはその過程の仮定が必要となる．

## 区画間移動とSIRモデル

### 区画と人数の流れ

第10回では異なる種の個体数を組にした．今回は一つの集団を感染の状態で分け，同じ人がどの集まりへ移るかを考える．この分類に使うのが区画である．

- **区画**：対象集団を状態に応じて分けた，互いに重ならない部分集団．各人は各時刻にちょうど一つの区画に属すると仮定する．

感染に関する役割を，次の三つの区画で表す．これらの英語名の頭文字からSIRモデルと呼ぶ．

- **感受性者**（susceptible）：感染しておらず，接触によって感染し得る人．<span style="color:red">人数を</span> $\color{red}S(t)$ <span style="color:red">とする．</span>
- **感染性者**（infectious）：他者に感染させ得る人．<span style="color:red">人数を</span> $\color{red}I(t)$ <span style="color:red">とする．</span>
- **除去者**（removed）：総人口には含まれたまま，回復による免疫や隔離などによりモデル上の感染伝播に関与しなくなった人．<span style="color:red">人数を</span> $\color{red}R(t)$ <span style="color:red">とする．</span> 計算開始時から免疫を持ち，対象期間中に再感染しない人も $R(0)$ に含める．

ここでは感染すると直ちに感染性を持ち，区画 $I$ の人はやがて区画 $R$ へ移ると仮定する．隔離された人も，残りの期間に感染伝播へ戻らないという仮定の下で $R$ に含める．この移動を人数の収支として式にする．

### 仮定と方程式

- **集団の範囲**：対象期間の出生・死亡・転入・転出を省略し，総人数を一定とする．除去者は対象集団に含めたまま，感染伝播への関与を変える．
- **接触の仮定**：集団が一様に混ざり，感染性者1人が新しい感染を生む率を感受性者の割合に比例させる．係数は期間中一定とする．
- **除去の仮定**：単位時間あたりに除去される人数を，その時刻の感染性を持つ人数に比例させる．除去者は対象期間中に再び感受性者にならないとする．

この仮定に対応するSIRモデルは次の連立微分方程式である．

$$
\begin{aligned}
\dfrac{dS}{dt}&=-\beta\frac{SI}{N},\\
\dfrac{dI}{dt}&=\beta\frac{SI}{N}-\gamma I,\\
\dfrac{dR}{dt}&=\gamma I.
\end{aligned}
$$

- $t$ ：計算開始からの経過時間（日）．
- $S(t),I(t),R(t)$ ：感受性者・感染性者・除去者の人数（人）．大きな集団の人数を連続量で近似する．
- $N>0$ ：一定の総人数（人）．初期値は $S(0)+I(0)+R(0)=N$ を満たす．
- $\beta>0$ ：感染伝播率（1/日）．全員が感受性を持つと仮定した場合に，感染性者1人が単位時間当たりに生じさせる新規感染の期待数．
- $\gamma>0$ ：除去率（1/日）．各人が区画 $I$ から区画 $R$ へ移る連続時間での移行率． $\gamma I$ は集団全体で単位時間当たりに移行する人数（人/日）を表す．
- $\beta I/N$ ：感受性者1人当たりの感染率（1/日）．
- $\beta SI/N$ ：集団全体で単位時間当たりに新たに感染する人数（人/日）．

感染伝播率は接触の頻度と接触時の感染のしやすさをまとめた係数であり，接触1回当たりの感染確率とは区別する．

**SIRモデルの区画間移動と人数の収支**

```{mermaid}
flowchart LR
    S["<div><div>感受性者</div><div>$$S(t)$$</div></div>"] -->|"$$\dfrac{\beta SI}{N}$$"| I["<div><div>感染性を持つ人数</div><div>$$I(t)$$</div></div>"]
    I -->|"$$\gamma I$$"| R["<div><div>除去者</div><div>$$R(t)$$</div></div>"]
    classDef susceptibleRemoved fill:lightblue,stroke:steelblue,color:black;
    classDef infectious fill:bisque,stroke:darkorange,color:black;
    class S,R susceptibleRemoved;
    class I infectious;
```

矢印上の式は，単位時間あたりに移動する人数（人/日）を表す．各流れは，移動元の微分方程式では負，移動先では正の項になる．

| 人数の流れ | 移動元 | 移動先 | 各項の対応 |
| --- | --- | --- | --- |
| $\beta SI/N$ | $S$ | $I$ | $S$ の減少と $I$ の増加 |
| $\gamma I$ | $I$ | $R$ | $I$ の減少と $R$ の増加 |

第10回の接触項と同様に，二つの人数の積を使う．一様に混ざる集団では，感受性者1人が接触する相手のうち感染性を持つ人の割合は $I/N$ である．感受性者1人当たりの感染率 $\beta I/N$ に感受性者数 $S$ を掛けると，集団全体で単位時間当たりに新たに感染する人数 $\beta SI/N$ が得られる．

**流入と流出を同じ大きさで記述することが，区画モデルの立式の要点である**．標準的なSIRモデルの背景と再生産数については，[Hethcoteの解説論文](https://epubs.siam.org/doi/abs/10.1137/S0036144500371907)も参照できる．

### 右辺の実装

三つの区画の変化率を，方程式から組み立てる．第10回の右辺と同じく，初期値と戻り値の順序をそろえる．

````{note} 演習1：区画間移動の実装

1. 方程式の符号と区画の順序に従って【】を埋め，<span style="color:red">右辺の関数をNotebookに定義せよ</span>．

$S,I,R$ の順に三つの変化率を返す処理を記入する．

```python
def sir_rhs(t, state, beta, gamma, N):
    S, I, R = state
    【S・I・Rの変化率を計算して返す処理】
```
````

````{visible-answer} 演習1の解答例

同じ人数の移動を，移動元では負，移動先では正として書く．

% cell:rhs
```python
def sir_rhs(t, state, beta, gamma, N):
    S, I, R = state
    infection = beta * S * I / N
    removal = gamma * I
    return [-infection, infection - removal, removal]
```

**解説**：`infection`は $S$ から $I$ への移動なので，第1成分で引き，第2成分に足す．`removal`は $I$ から $R$ への移動なので，第2成分で引き，第3成分に足す．
````

## 数値計算と増減の条件

### 保存則と計算条件

区画間で人が移っても，集団全体の人数は保たれるはずである．三本の方程式を足すと，

$$
\dfrac{d}{dt}(S+I+R)=0
$$

となる．したがって，初期値の和を $N$ にすれば，解に沿って $S(t)+I(t)+R(t)=N$ が成立する．第6回の[保存則に基づく収支の考え方](6_reservoir_balance.md)と同じく，各区画の流入と流出を対応させて導かれる．

また， $S=0$ のとき $\dfrac{dS}{dt}=0$ ， $I=0$ のとき $\dfrac{dI}{dt}=0$ ， $R=0$ のとき $\dfrac{dR}{dt}=\gamma I\geq0$ である．非負の初期値からの解は非負の領域にとどまり，和が $N$ なので各人数は $N$ 以下に保たれる．

以下では総人数を100000[人]，初期に感染性を持つ人数を100[人]，初期除去者数を0[人]とする．係数は数値実験用の仮の値を与える．

総人数・係数・初期条件・出力時刻を設定する．

% cell:conditions
```python
N = 100000.0
beta, gamma = 0.3, 0.1
I_initial, R_initial = 100.0, 0.0
S_initial = N - I_initial - R_initial
t_eval = np.linspace(0, 160, 16001)
```

- **コードの補足**：`np.linspace(0, 160, 16001)`は，0日から160日までを0.01日間隔で分けた16001時点を作る．ピークの時刻を細かく調べるため，この間隔で解を取り出す．

### 数値解の計算

条件を変えるたびに同じ手順で計算できるよう，`solve_ivp`による計算を関数にまとめる．引数の`I_initial`と`R_initial`から初期の感受性者数も計算する．初期値はすべて非負で，和が`N`になるようにする．

初期状態を $S,I,R$ の順に並べ，数値解の三つの配列を返す．

% cell:simulate_function
```python
def simulate_sir(beta, gamma, N, I_initial, R_initial, t_eval):
    S_initial = N - I_initial - R_initial
    sol = solve_ivp(
        sir_rhs, (t_eval[0], t_eval[-1]), [S_initial, I_initial, R_initial],
        t_eval=t_eval, args=(beta, gamma, N), rtol=1e-8, atol=1e-7,
    )
    return sol.y
```

- **コードの補足**：戻り値は3行の配列で，各行が時刻順の`S, I, R`に対応する．計算刻みは`solve_ivp`が許容誤差に応じて選び，指定した`t_eval`で解を取り出す．

本文の条件で160日間の人数を計算する．

% cell:base
```python
S, I, R = simulate_sir(beta, gamma, N, I_initial, R_initial, t_eval)
```

各区画の人数が負になっていないことと，総人数が保存されていることを確認する．

% cell:base_report
```python
print(f"各区画の最小人数: S = {S.min():.2f}, I = {I.min():.2f}, R = {R.min():.2f} [人]")
print(f"総人数の最大のずれ: {np.max(np.abs(S + I + R - N)):.2e} [人]")
```

% output:base_report
```text
各区画の最小人数: S = 5945.42, I = 2.96, R = 0.00 [人]
総人数の最大のずれ: 7.28e-11 [人]
```

三つの区画の人数を同じ時間軸に描く．

% cell:base_plot
```python
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_eval, S, label="感受性者 $S(t)$")
ax.plot(t_eval, I, label="感染性を持つ人数 $I(t)$")
ax.plot(t_eval, R, label="除去者 $R(t)$")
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

初めは感染性を持つ人数が増えるが，途中で減少に転じる．同じ係数を使い続けても増減が切り替わる理由を，次の式から調べる．

### 再生産数と感染性を持つ人数の増減

区画 $I$ への流入と流出を比較するため，感染性を持つ人数の方程式を次のように整理する．

$$
\dfrac{dI}{dt}=I\left(\beta\frac{S}{N}-\gamma\right).
$$

感受性者の割合が1であれば，感染性者1人あたりの発生率は $\beta$ である．これに区画 $I$ にとどまる平均時間を掛け，生み出す感染の人数を考える．

- **平均感染性期間**：本モデルでは区画 $I$ にとどまる時間の期待値．一定の除去率 $\gamma$ の下では $1/\gamma$ 日である．隔離も除去に含めるため，生物学的に感染性が持続する期間とは必ずしも一致しない．[補足](#sir-duration)でこの関係を導く．

流行が進むと感受性者が減る．全員が感受性者の場合と，その時刻の割合を反映した場合を，基本再生産数と実効再生産数として区別する．

- **基本再生産数** $\mathcal{R}_0$ ：全員が感受性者である集団に導入された感染性者1人が，区画 $I$ から除去されるまでに生じさせる二次感染者数の期待値．本モデルでは $\mathcal{R}_0=\beta/\gamma$ である．
- **実効再生産数** $\mathcal{R}_{\mathrm{eff}}(t)$ ：本モデルでは $\mathcal{R}_{\mathrm{eff}}(t)=\dfrac{\beta}{\gamma}\dfrac{S(t)}{N}$ と定義する．時刻 $t$ の感受性者の割合がその後も変わらないと仮定したときに，感染性者1人が区画 $I$ から除去されるまでに生じさせる二次感染者数の期待値を表す．

したがって，

$$
\dfrac{dI}{dt}=\gamma I\bigl(\mathcal{R}_{\mathrm{eff}}(t)-1\bigr).
$$

$I(t)>0$ のときの増減は次の表で決まる．

| 実効再生産数 | 感染性を持つ人数の変化率 |
| --- | --- |
| $\mathcal{R}_{\mathrm{eff}}(t)>1$ | 正，感染性を持つ人数が増える |
| $\mathcal{R}_{\mathrm{eff}}(t)=1$ | 0 |
| $\mathcal{R}_{\mathrm{eff}}(t)<1$ | 負，感染性を持つ人数が減る |

本文の係数から平均感染性期間と二つの再生産数を求める．

% cell:reproduction
```python
reproduction_basic = beta / gamma
reproduction_initial = reproduction_basic * S[0] / N
print(f"平均感染性期間: {1 / gamma:.1f} [日]")
print(f"基本再生産数: {reproduction_basic:.3f}")
print(f"計算開始時の実効再生産数: {reproduction_initial:.3f}")
```

% output:reproduction
```text
平均感染性期間: 10.0 [日]
基本再生産数: 3.000
計算開始時の実効再生産数: 2.997
```

基本再生産数は人数の記号 $R(t)$ と区別するため $\mathcal{R}_0$ と書く．コードでも`reproduction_basic`と`R_initial`を区別している．

````{note} 演習2：感染伝播率の変更

1. 基本再生産数が1.5となる感染伝播率を求め，`beta_low`に保存せよ．他の条件は本文と同じにせよ．結果を`S_low,I_low,R_low`へ保存せよ．横軸を経過時間`t_eval`，縦軸を感染性を持つ人数とし，基本条件の`I`と変更後の`I_low`を重ねた<span style="color:red">比較図を出力せよ</span>．凡例で二つの条件を区別せよ．
2. 基本条件と変更後の<span style="color:red">基本再生産数を出力せよ</span>．

````

````{visible-answer} 演習2の解答例

基本再生産数の式を感染伝播率について解くと，感染伝播率は基本再生産数と除去率の積になる．その値で本文と同じ計算を行う．

% cell:ex2_calc
```{code-block} python
:linenos:
:emphasize-lines: 1
:class: code-focus

beta_low = 1.5 * gamma
S_low, I_low, R_low = simulate_sir(beta_low, gamma, N, I_initial, R_initial, t_eval)
```

感染性を持つ人数を重ねて比較する．

% cell:ex2_plot
```python
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_eval, I, label="基本条件")
ax.plot(t_eval, I_low, linestyle="--", label="変更後")
ax.set_xlabel("経過時間 [日]")
ax.set_ylabel("感染性を持つ人数 [人]")
ax.set_title("感染伝播率による流行の違い")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise2.png", dpi=150)
plt.show()
```

![感染伝播率を変えたときの感染性を持つ人数の比較](figs/11/exercise2.png)

感染伝播率を除去率で割り，基本再生産数を求める．

% cell:ex2_report
```python
print(f"基本条件の基本再生産数: {beta / gamma:.1f}")
print(f"変更後の基本再生産数: {beta_low / gamma:.1f}")
```

% output:ex2_report
```text
基本条件の基本再生産数: 3.0
変更後の基本再生産数: 1.5
```

````

## 相平面と感染性を持つ人数のピーク

### 感受性者数と感染性を持つ人数の関係

第10回と同じく，二つの人数の組を一点として，流行がどちらへ進むかを考える．横軸を感受性者数 $S$ ，縦軸を感染性を持つ人数 $I$ とする**相平面**を使う．各軸の正の向きは人数が増える向きで，単位は人である．

総人数が一定なので， $R=N-S-I$ として残りの区画も定まる．状態が取り得る範囲は，

$$
\{(S,I)\in\mathbb{R}^2\mid S\geq0,\ I\geq0,\ S+I\leq N\}
$$

という三角形の領域である．頂点は $(0,0)$ ， $(N,0)$ ， $(0,N)$ であり，斜辺 $S+I=N$ の上では $R=0$ となる．

![感受性者数Sと感染性を持つ人数Iの相平面上で，Sが0以上，Iが0以上，SとIの和がN以下となる三角形の領域](figs/11/state_region.png)

この中の軌道を，変化率の符号から読む．

- **横方向**： $S>0,I>0$ では $\dfrac{dS}{dt}<0$ なので，軌道は左へ進む．
- **縦方向**： $I>0$ では， $S$ が $\gamma N/\beta$ より大きければ上へ，小さければ下へ進む．

感染性を持つ人数が増加から減少へ転じる感受性者数を， $S_{\mathrm{crit}}=\gamma N/\beta$ と置く． $S_{\mathrm{crit}}$ の単位は人である．初めに $S(0)>S_{\mathrm{crit}}$ で $I(0)>0$ なら， $S$ の減少に伴ってこの値を通過したときに $I$ が最大になる．

**感染性を持つ人数が増加から減少へ転じる条件**は $S=S_{\mathrm{crit}}$ であり， $S$ と $I$ が等しくなる条件とは区別する．三次元のSIRの状態はこのときも移動し続け， $S$ から $I$ への流入と $I$ から $R$ への流出がつり合う．

第10回のヌルクラインを用いると， $I$ の変化率が0となる場所は $I=0$ と $S=S_{\mathrm{crit}}$ である．平衡点は三本の変化率がすべて0となる状態なので， $\gamma I=0$ より，

$$
(S,I,R)=(s,0,N-s),\qquad 0\leq s\leq N
$$

が全てである．ここで $s$ は平衡点での感受性者数を表す． $I>0$ で縦方向の変化が止まる瞬間と，系全体が停止する平衡点を対応させて考える．

しきい値と，0.01日間隔の出力で感染性を持つ人数が最大となる時刻を求める．

% cell:peak
```python
S_critical = gamma * N / beta
peak_index = np.argmax(I)
print(f"感染性を持つ人数がピークとなる感受性者数: {S_critical:.1f} [人]")
print(f"0.01日間隔の出力でのI(t)のピーク時刻: {t_eval[peak_index]:.2f} [日]")
print(f"その時刻の感染性を持つ人数: {I[peak_index]:.1f} [人]")
print(f"その時刻の感受性者数: {S[peak_index]:.1f} [人]")
```

- **コードの補足**：`np.argmax(I)`は，配列`I`の最大値がある位置を返す．0.01日間隔の出力時刻から最大値を選ぶことで，ピークを示す点をヌルクラインとの交点に近づける．

% output:peak
```text
感染性を持つ人数がピークとなる感受性者数: 33333.3 [人]
0.01日間隔の出力でのI(t)のピーク時刻: 38.36 [日]
その時刻の感染性を持つ人数: 30079.6 [人]
その時刻の感受性者数: 33319.2 [人]
```

左に感染性を持つ人数の時系列，右に $(S,I)$ 相平面の三角形の領域と軌道を描く．出力時刻での最大値に対応する点は，左右とも橙色の丸印で示す．

% cell:phase_plot
```python
fig, axes = plt.subplots(1, 2, figsize=(12, 5))
axes[0].plot(t_eval, I, label="基本条件")
axes[0].plot(t_eval[peak_index], I[peak_index], "o", color="orange", label="出力時刻での $I(t)$ の最大値")
axes[0].set_xlabel("経過時間 [日]")
axes[0].set_ylabel("感染性を持つ人数 $I(t)$ [人]")
axes[1].fill_between([0, N], [N, 0], 0, color="lightblue", label=r"取り得る領域 $S+I\leq N$")
axes[1].plot([0, N], [N, 0], color="darkorange", label=r"境界 $S+I=N$")
axes[1].plot(S, I, label="基本条件の軌道")
axes[1].plot(S[0], I[0], "o", color="black", label="開始点")
axes[1].plot(S[peak_index], I[peak_index], "o", color="orange", label="出力時刻での $I(t)$ の最大値")
axes[1].axvline(S_critical, color="gray", linestyle=":", label=r"$I(t)$ のピークの条件 $S=\gamma N/\beta$")
axes[1].set_xlabel("感受性者数 $S$ [人]")
axes[1].set_ylabel("感染性を持つ人数 $I(t)$ [人]")
axes[1].set_xlim(0, N)
axes[1].set_ylim(0, N)
axes[1].set_aspect("equal")
for ax in axes:
    ax.grid(True)
    ax.legend(loc="upper right")
fig.suptitle("時系列と $(S,I)$ 相平面で読む感染性を持つ人数のピーク")
fig.tight_layout()
fig.savefig(FIGURE_DIR / "phase.png", dpi=150)
plt.show()
```

- **コードの補足**：`fill_between`は斜辺と横軸の間を塗り，三角形の領域を示す．`set_aspect("equal")`は横軸と縦軸の1単位の長さをそろえる．

![感染性を持つ人数の時系列と，三角形の領域・境界・軌道を示した相平面．左右の橙色の丸印は同じ時刻の最大値に対応する](figs/11/phase.png)

開始点から左上へ進み，しきい値の付近を通過すると左下へ進む．**感染伝播率を一定にしても，感受性者が減ることで実効再生産数が下がり，感染性を持つ人数のピークが生じる**．観測した波の説明に使う場合は，感染伝播率の変化や再感染なども対象の条件に応じて検討する．

````{note} 演習3：初期に感染性を持つ人数とそのピーク

1. 初期に感染性を持つ人数を10000[人]とする`I_initial_more`を設定し，他の係数・総人数・初期除去者数を本文と同じにせよ．`simulate_sir`で計算した結果を`S_more, I_more, R_more`に保存せよ．本文の`np.argmax`による計算を参考に，<span style="color:red">基本条件と変更後の感染性を持つ人数のピーク時刻・最大値の比較表を出力せよ</span>．
2. 本文の $(S,I)$ 相平面の描画を参考に，<span style="color:red">二つの条件の軌道を重ねた比較図をNotebookに出力せよ</span>．しきい値の直線も示せ．
````

````{visible-answer} 演習3の解答例

**1．初期条件の変更と感染性を持つ人数のピークの比較**

初期に感染性を持つ人数を変更し，同じ関数で解を計算する．感受性者数の初期値は関数内で再計算される．

% cell:ex3_calc
```{code-block} python
:linenos:
:emphasize-lines: 1
:class: code-focus

I_initial_more = 10000.0
S_more, I_more, R_more = simulate_sir(beta, gamma, N, I_initial_more, R_initial, t_eval)
peak_index_more = np.argmax(I_more)
```

本文の感染性を持つ人数のピークと変更後のピークを，小さな表にして表示する．

% cell:ex3_report
```python
peak_table = pd.DataFrame({
    "条件": ["基本条件", "I(0)=10000人"],
    "I(t)のピーク時刻 [日]": [t_eval[peak_index], t_eval[peak_index_more]],
    "I(t)の最大値 [人]": [I[peak_index], I_more[peak_index_more]],
})
print(peak_table.round(2).to_string(index=False))
```

- **コードの補足**：`to_string(index=False)`は行番号を付けずに表を出力する．

% output:ex3_report
```text
         条件  I(t)のピーク時刻 [日]  I(t)の最大値 [人]
       基本条件           38.36      30079.60
I(0)=10000人           13.83      33558.27
```

**解説**：`I`の最大値の位置を取り出す方法は本文と同じである．初期条件を変えると，感受性者数がしきい値まで減る時刻も変わる．

**2．相平面の比較**

本文の相平面に変更後の軌道を追加し，同じしきい値との位置関係を確認する．

% cell:ex3_plot
```python
fig, ax = plt.subplots(figsize=(7, 4.5))
ax.plot(S, I, label="基本条件")
ax.plot(S_more, I_more, linestyle="--", label=r"$I(0)=10000$ 人")
ax.axvline(S_critical, color="gray", linestyle=":", label=r"$I(t)$ のピークの条件 $S=\gamma N/\beta$")
ax.set_title("初期に感染性を持つ人数と $(S,I)$ 相平面の軌道")
ax.set_xlabel("感受性者数 $S$ [人]")
ax.set_ylabel("感染性を持つ人数 $I(t)$ [人]")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise3.png", dpi=150)
plt.show()
```

![初期に感染性を持つ人数を変更した感受性者数・感染性を持つ人数の軌道の比較](figs/11/exercise3.png)
````

## 観測量と状態変数の対応

### 日別新規感染者数

**感染性を持つ人数** $I(t)$ と，**一日の間に新しく感染した人数**は異なる量である．モデルで単位時間当たりに新たに感染する人数は $c(t)=\beta S(t)I(t)/N$ （人/日）である．時刻 $t_i$ から1日間の新規感染者数を $D_i$ （人）とすると，

$$
D_i=\int_{t_i}^{t_i+1}c(u)\,du=S(t_i)-S(t_i+1)
$$

となる．添字 $i$ は日区間の番号， $u$ は積分の変数である．1日間隔で出力した数値解の隣接差から，この日別新規感染者数を求められる．

感染性を持つ人数 $I(t)$ のピークは，日別新規感染者数や観測された新規陽性者数のピークとは一般に一致しない．

**一日に新しく感染した人数は，その一日の感受性者数の減少量から求められる**．これを観測モデルで報告日別新規陽性者数へ対応付ける．例えば報告される割合と，感染から報告までの遅れを定めるには，検査・報告の記録が追加で必要になる．

日別の人数を求めるため，同じモデルの解を1日間隔で取り出す．隣り合う日の感受性者数の差を取り，日区間の中央に配置する．

% cell:incidence
```python
t_days = np.arange(161, dtype=float)
S_days, I_days, R_days = simulate_sir(beta, gamma, N, I_initial, R_initial, t_days)
daily = S_days[:-1] - S_days[1:]
t_daily = t_days[:-1] + 0.5
print(f"モデルの日別新規感染者数の最大値: {daily.max():.0f} 人")
```

- **コードの補足**：`t_days`は0日から160日までの1日間隔の出力時刻である．`S_days[:-1]`と`S_days[1:]`で日区間の始めと終わりを対応させ，160日区間の人数を求める．

% output:incidence
```text
モデルの日別新規感染者数の最大値: 4146 人
```

````{note} 演習4：状態変数と日別新規感染者数

1. 本文の描画コードを使い，上段に`t_eval,I`，下段に`t_daily,daily`を描く<span style="color:red">2段の比較図を出力せよ</span>．
2. 冒頭の報告日別新規陽性者数のデータに対応させるべきモデルの量を，<span style="color:red">状態変数との違いを含めて2文程度で説明せよ</span>．

````

````{visible-answer} 演習4の解答例

本文の時系列と相平面の図を上下2段に変更し，上段に感染性を持つ人数，下段に日別人数を描く．

% cell:ex4_plot
```python
fig, axes = plt.subplots(2, 1, figsize=(8, 6), sharex=True)
axes[0].plot(t_eval, I)
axes[0].set_ylabel("感染性を持つ人数 [人]")
axes[0].set_title("感染性を持つ人数と日別新規感染者数")
axes[1].plot(t_daily, daily)
axes[1].set_ylabel("日別新規感染者数 [人]")
axes[1].set_xlabel("経過時間 [日]")
for ax in axes:
    ax.grid(True)
fig.tight_layout()
fig.savefig(FIGURE_DIR / "exercise4.png", dpi=150)
plt.show()
```

- **コードの補足**：`sharex=True`は二つの図の横軸の範囲を共通にする指定である．

![感染性を持つ人数とモデルの日別新規感染者数の比較](figs/11/exercise4.png)

**2．対応**：モデルの日別新規感染者数を基に，検査・報告される割合や報告までの遅れを対応させる． $I(t)$ はその時刻に感染性を持つ人数であり，一日の間に新しく感染した人数との役割が異なる．

````

## まとめ

- **区画の収支**：人が移る流れを移動元と移動先で同じ大きさ・逆の符号で記述する．
- **感染性を持つ人数の増減とピーク**：感受性者数の減少により実効再生産数が1を通過すると，感染性を持つ人数は増加から減少へ転じる．
- **観測との対応**：状態変数から日別新規感染者数を求め，検査・報告される割合と遅れを考えて報告日別新規陽性者数に対応付ける．

## 課題

### 課題1の準備：初期の免疫の扱い

初めから感染伝播に関与せず，再感染しない人を $R(0)$ に含める仮定を置く． $S(0)=N-I(0)-R(0)$ なので，本文の計算関数は初期除去者数を変えるだけでこの条件を扱える．

````{warning} 課題1：パラメタと初期値によるダイナミクスの変化

**平均感染性期間と初期の免疫の有無をそれぞれ変え，感染性を持つ人数の時間変化を比較する**．感染伝播率，総人数，初期に感染性を持つ人数，計算期間は本文と同じにする．

| 条件 | 平均感染性期間 | 初期除去者数 |
| --- | --- | --- |
| 基本条件 | 10日 | 0[人] |
| 平均感染性期間の短縮 | 5日 | 0[人] |
| 初期免疫の導入 | 10日 | 80000[人] |

1. 除去率を変更した条件の結果を`S_short,I_short,R_short`，初期除去者数を変更した条件の結果を`S_immune,I_immune,R_immune`へ保存せよ．演習2の描画を参考に，<span style="color:red">3条件の感染性を持つ人数を重ねた比較図を出力せよ</span>．
2. 各条件の初期時刻での実効再生産数を求め，<span style="color:red">感染性を持つ人数の初期の増減を2〜3文程度で説明せよ</span>．実効再生産数と1の大小を根拠とせよ．

````

````{visible-answer} 課題1の解答例

**1．パラメタと初期値の変更による比較**

平均感染性期間は $1/\gamma$ なので，5日とする場合は除去率をその逆数にする．本文の係数を上書きせず，二つの条件を別々に計算する．

% cell:hw1_calc
```{code-block} python
:linenos:
:emphasize-lines: 1,4
:class: code-focus

gamma_short = 1 / 5
S_short, I_short, R_short = simulate_sir(beta, gamma_short, N, I_initial, R_initial, t_eval)

R_immune_initial = 80000.0
S_immune, I_immune, R_immune = simulate_sir(beta, gamma, N, I_initial, R_immune_initial, t_eval)
```

演習2の図に比較する系列を追加し，3条件の時間変化を重ねる．

% cell:hw1_plot
```{code-block} python
:linenos:
:emphasize-lines: 4
:class: code-focus

fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_eval, I, label="基本条件")
ax.plot(t_eval, I_short, linestyle="--", label="平均感染性期間：5日")
ax.plot(t_eval, I_immune, linestyle=":", label="初期除去者数：80000人")
ax.set_xlabel("経過時間 [日]")
ax.set_ylabel("感染性を持つ人数 $I(t)$ [人]")
ax.set_title("パラメタと初期値によるダイナミクスの変化")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework1.png", dpi=150)
plt.show()
```

![平均感染性期間の短縮・初期免疫の導入と基本条件の比較](figs/11/homework1.png)

**2．実効再生産数と初期の増減**

本文の $\mathcal{R}_{\mathrm{eff}}(0)=(\beta/\gamma)S(0)/N$ を，各条件の係数と初期感受性者数で計算する．

% cell:hw1_report
```python
reproduction_short_initial = (beta / gamma_short) * S_short[0] / N
reproduction_immune_initial = (beta / gamma) * S_immune[0] / N
print(f"基本条件の初期の実効再生産数: {reproduction_initial:.3f}")
print(f"平均感染性期間を5日とした条件: {reproduction_short_initial:.3f}")
print(f"初期除去者数を80000人とした条件: {reproduction_immune_initial:.3f}")
```

% output:hw1_report
```text
基本条件の初期の実効再生産数: 2.997
平均感染性期間を5日とした条件: 1.498
初期除去者数を80000人とした条件: 0.597
```

基本条件と平均感染性期間を5日とした条件では，初期の実効再生産数がそれぞれ2.997，約1.50で1より大きいため，感染性を持つ人数は増加する．初期除去者数を80000[人]とした条件では，初期感受性者数が19900[人]に減り，実効再生産数が0.597で1未満となるため，計算開始時から減少する．

````

### 課題2の準備：感染性待ち時間

感染してから感染性を持つまでの期間を**感染性待ち時間**（latent period）と呼ぶ．感染から発症までの**潜伏期間**（incubation period）とは区別する．この待ち時間を表すため，感染済みでまだ感染性を持たない人の区画を追加したものがSEIRモデルである．

$$
\dfrac{dS}{dt}=-\beta SI/N,\quad \dfrac{dE}{dt}=\beta SI/N-\sigma E,\quad
\dfrac{dI}{dt}=\sigma E-\gamma I,\quad \dfrac{dR}{dt}=\gamma I.
$$

- $E(t)$ ：感染済みでまだ感染性を持たない人数（人）．英語のexposedに由来する．
- $\sigma>0$ ： $E$ から $I$ へ移る率（1/日）．この一定率の仮定の下で，感染性を獲得するまでの平均感染性待ち時間は $1/\sigma$ 日となる．
- 総人数は $S+E+I+R=N$ とし，他の記号は本文と同じ量を表す．

$S$ から出る新規感染者は $E$ へ入り， $E$ から $I$ への移動に新たな流れ $\sigma E$ を用いる．

````{warning} 課題2：SEIRモデルへの拡張

1. 本文の`sir_rhs`と`simulate_sir`を参考に，`seir_rhs(t, state, beta, gamma, sigma, N)`と`simulate_seir(beta, gamma, sigma, N, E0, I_initial, R_initial, t_eval)`を用いる．状態を`[S,E,I,R]`へ増やせ．初期の $E$ を0[人]，平均感染性待ち時間を3日とする．感染伝播率 $\beta=0.3$ （1/日），除去率 $\gamma=0.1$ （1/日），総人数 $N=100000$ [人]，初期人数 $I(0)=100$ [人]， $R(0)=0$ [人]とし，0日から160日まで0.01日間隔で解を取り出せ．これらの条件で<span style="color:red">SEIRの関数を定義し数値計算せよ</span>．結果を`S_seir,E_seir,I_seir,R_seir`に保存せよ．
2. 本文の`I`と`I_seir`を重ねた<span style="color:red">比較図を出力せよ</span>．

````

````{visible-answer} 課題2の解答例

**1．SEIRモデルの実装と計算**

区画を一つ増やし，感染による流入先を $E$ へ変更する．

% cell:hw2_rhs
```{code-block} python
:linenos:
:emphasize-lines: 2,4,6
:class: code-focus

def seir_rhs(t, state, beta, gamma, sigma, N):
    S, E, I, R = state
    infection = beta * S * I / N
    progression = sigma * E
    removal = gamma * I
    return [-infection, infection - progression, progression - removal, removal]
```

本文の計算関数の初期状態に $E$ を追加し，四つの配列を返す．

% cell:hw2_function
```{code-block} python
:linenos:
:emphasize-lines: 2,4-5
:class: code-focus

def simulate_seir(beta, gamma, sigma, N, E0, I_initial, R_initial, t_eval):
    S_initial = N - E0 - I_initial - R_initial
    sol = solve_ivp(
        seir_rhs, (t_eval[0], t_eval[-1]), [S_initial, E0, I_initial, R_initial],
        t_eval=t_eval, args=(beta, gamma, sigma, N), rtol=1e-8, atol=1e-7,
    )
    return sol.y
```

平均感染性待ち時間を3日として係数を設定し，初期の $E$ を0人として計算する．

% cell:hw2_calc
```python
sigma = 1 / 3
S_seir, E_seir, I_seir, R_seir = simulate_seir(beta, gamma, sigma, N, 0.0, I_initial, R_initial, t_eval)
```

四つの区画を足し，総人数の保存を確かめる．

% cell:hw2_report
```python
print(f"総人数の最大のずれ: {np.max(np.abs(S_seir + E_seir + I_seir + R_seir - N)):.2e} [人]")
```

% output:hw2_report
```text
総人数の最大のずれ: 5.82e-11 [人]
```

**2．SIRモデルとの比較**

演習2の描画を使い，待ち時間を追加した感染性を持つ人数を比較する．

% cell:hw2_plot
```python
fig, ax = plt.subplots(figsize=(8, 4))
ax.plot(t_eval, I, label="SIRモデル")
ax.plot(t_eval, I_seir, linestyle="--", label="SEIRモデル")
ax.set_xlabel("経過時間 [日]")
ax.set_ylabel("感染性を持つ人数 [人]")
ax.set_title("感染性待ち時間の追加")
ax.grid(True)
ax.legend()
fig.tight_layout()
fig.savefig(FIGURE_DIR / "homework2.png", dpi=150)
plt.show()
```

![感染性待ち時間の導入による感染性を持つ人数の比較](figs/11/homework2.png)

追加の区画で待つため，同じ感染伝播率でも感染が次の感染へつながる時間が変わる．なお，新規感染は $S$ から $E$ への移行であり， $E$ から $I$ への移行は感染性の獲得を表す．

````

### 提出先・期限

- 提出場所：WebClass「第11回課題」．
- 提出物：`README.md`とNotebookファイル`sir_model.ipynb`．
- 提出期限：2026年12月19日(土)23:59．

(sir-duration)=
## 補足：平均感染性期間と除去率

平均感染性期間を係数から求める理由を，同じ時刻に感染性を持ち始めた集団から考える．

- $\tau$ ：感染性を持ち始めてからの経過時間（日）．
- $J_0>0$ ：その時刻に感染性を持ち始めた人数（人）．
- $J(\tau)$ ：この集団のうち， $\tau$ 日後にも区画 $I$ に残る人数（人）．新たな感染者をこの集団には加えない．
- $q(\tau)=J(\tau)/J_0$ ：区画 $I$ に残る割合．

**主張**

一定の除去率 $\gamma>0$ により $\dfrac{dJ}{d\tau}=-\gamma J$ に従うとき，平均感染性期間は $1/\gamma$ 日である．

**証明・ステップ1**：区画 $I$ に残る割合

第2回の減衰モデルより，

$$
J(\tau)=J_0e^{-\gamma\tau},\qquad q(\tau)=e^{-\gamma\tau}.
$$

**証明・ステップ2：人数と時間の積の合計**

各人が区画 $I$ にとどまる時間を合計することは，各時刻に区画 $I$ に残る人数を時間について積分することに対応する．したがって，一人あたりの平均時間は，

$$
\frac{1}{J_0}\int_0^\infty J(\tau)\,d\tau
=\int_0^\infty e^{-\gamma\tau}\,d\tau
=\left[-\frac{1}{\gamma}e^{-\gamma\tau}\right]_0^\infty
=\frac{1}{\gamma}.
$$

**初期条件と極限の確認**

$q(0)=1$ であり， $\gamma>0$ より $q(\tau)\to0$ となる．本文の $\gamma=0.1$ （1/日）では平均は10日で，開始から10日後にも区画 $I$ に残る割合は $e^{-1}$ である．

## 自主学習用の発展課題

### SEIRモデルの流行初期の増加率

感染性待ち時間を変えると，次の感染につながるまでの時間も変わる．流行初期の感受性者数がほとんど減っていない期間を考え， $S(t)$ を初期感受性者数 $S_0=S(0)$ で近似する．課題2の方程式は次の連立系になる．

$$
\dfrac{dE}{dt}=\beta\frac{S_0}{N}I-\sigma E,\qquad
\dfrac{dI}{dt}=\sigma E-\gamma I.
$$

この連立系が持つ指数関数形の解を調べるため， $E(t)=Ae^{\lambda t}$ ， $I(t)=Be^{\lambda t}$ と置く．

- $A,B>0$ ：指数関数形の解における二つの区画の初期人数（人）．
- $\lambda$ ：指数関数形の解の増加率（1/日）．正なら増加，負なら減少を表す．

````{note} 発展課題1：感染性待ち時間と初期増加率

1. 指数関数形の解を上の連立系へ代入し， $A,B$ を消去せよ． $\lambda$ の二次方程式を解き，<span style="color:red">大きい方の根</span> $\color{red}\lambda_+$ <span style="color:red">を係数で表せ</span>．
2. 感染伝播率・除去率・総人数・初期感受性者数を本文と同じにし，平均感染性待ち時間を1日・3日・7日とせよ．導いた式を使い，<span style="color:red">平均感染性待ち時間と増加率の比較表を出力せよ</span>．

````

````{visible-answer} 発展課題1の解答例

**1．増加率の導出**

**主張**

$\beta S_0/N>\gamma>0$ ， $\sigma>0$ のとき，上の連立系は正の初期人数から指数関数的に増加する解を持ち，その増加率は，

$$
\lambda_+=\frac{-(\sigma+\gamma)
+\sqrt{(\sigma-\gamma)^2+4\sigma\beta S_0/N}}{2}>0
$$

である．

**証明・ステップ1：指数関数形の代入**

$E(t)=Ae^{\lambda t}$ ， $I(t)=Be^{\lambda t}$ を代入し，共通因子 $e^{\lambda t}>0$ を除くと，

$$
(\lambda+\sigma)A=\beta\frac{S_0}{N}B,\qquad
(\lambda+\gamma)B=\sigma A
$$

となる．

**証明・ステップ2：初期人数の消去**

第2式を用いて $A$ を消去し， $B>0$ で割ると，

$$
(\lambda+\sigma)(\lambda+\gamma)=\sigma\beta S_0/N,
$$

すなわち，

$$
\lambda^2+(\sigma+\gamma)\lambda
+\sigma(\gamma-\beta S_0/N)=0
$$

を得る．解の公式より，大きい方の根は主張の式になる．定数項が負なので二つの根の符号は異なり， $\lambda_+>0$ である．

**初期条件と適用範囲の確認**

$B>0$ に対し， $A=(\lambda_++\gamma)B/\sigma>0$ とすれば，主張の指数関数形の解を得る．この式は $S(t)$ を一定とした流行初期の近似に対応する．課題2の $E(0)=0$ では，開始直後は $\dfrac{dI}{dt}=-\gamma I<0$ となり，感染済みの人が区画 $E$ に蓄積してから $I$ への流入が増える．

**2．平均感染性待ち時間と増加率の比較**

待ち時間の逆数から $\sigma$ を計算し，解の公式を配列に適用する．本文の`np.sqrt`と表形式の出力を使う．

% cell:advanced1_calc
```python
waiting_days = np.array([1.0, 3.0, 7.0])
sigma_compare = 1 / waiting_days
growth_rates = (-(sigma_compare + gamma)
                + np.sqrt((sigma_compare - gamma) ** 2
                          + 4 * sigma_compare * beta * S_initial / N)) / 2
growth_comparison = pd.DataFrame({
    "平均感染性待ち時間 [日]": waiting_days,
    "初期増加率 [1/日]": growth_rates,
})
print(growth_comparison.round(4).to_string(index=False))
```

% output:advanced1_calc
```text
 平均感染性待ち時間 [日]  初期増加率 [1/日]
           1.0       0.1587
           3.0       0.1202
           7.0       0.0866
```

同じ感染伝播率・除去率でも，平均感染性待ち時間が長いほど増加率が小さくなる．この近似で増加する解を持つ条件は $\beta S_0/(\gamma N)>1$ であり，感染性待ち時間は増加の速さに影響する．

````

### 保存量による感染性を持つ人数の最大値の導出

第10回と同じく，解に沿って一定となる量を使うと，感染性を持つ人数の最大値を式から求められる．ここでは基本のSIRモデルに戻る．

$S>0$ の領域で，次の関数を考える． $S_{\mathrm{crit}}=\gamma N/\beta$ は本文で求めた感受性者数のしきい値である．

$$
H(S,I)=S+I-S_{\mathrm{crit}}\log(S/N).
$$

対数は自然対数である． $S/N$ は無次元で， $H$ の単位は人となる． $S_0=S(0)$ ， $I_0=I(0)$ と書く．

````{note} 発展課題2：保存量と感染性を持つ人数の最大値

1. 連鎖律とSIRモデルの方程式を用い， $\color{red}\dfrac{d}{dt}H(S(t),I(t))=0$ <span style="color:red">を証明せよ</span>．
2. $S_0>S_{\mathrm{crit}}$ ， $I_0>0$ とする．保存量と $I(t)$ のピークの条件 $S=S_{\mathrm{crit}}$ を使い，<span style="color:red">感染性を持つ人数の最大値を初期条件と係数で表す式を導け</span>．
3. 本文の条件で，導いた式による感染性を持つ人数の最大値と0.01日間隔の出力での最大値を求め，<span style="color:red">両者の比較表を出力せよ</span>．
````

````{visible-answer} 発展課題2の解答例

**1．保存量**

**主張**

基本のSIRモデルの $S(t)>0$ を満たす解について， $H(S(t),I(t))$ は一定である．

**証明・ステップ1：連鎖律**

$S_{\mathrm{crit}}$ と $N$ は定数なので，

$$
\dfrac{dH}{dt}=\left(1-\frac{S_{\mathrm{crit}}}{S}\right)\dfrac{dS}{dt}+\dfrac{dI}{dt}.
$$

**証明・ステップ2：方程式の代入**

$$
\begin{aligned}
\dfrac{dH}{dt}
&=\left(1-\frac{S_{\mathrm{crit}}}{S}\right)\left(-\beta\frac{SI}{N}\right)
+\beta\frac{SI}{N}-\gamma I\\
&=\left(\frac{\beta S_{\mathrm{crit}}}{N}-\gamma\right)I=0.
\end{aligned}
$$

最後の等号には $S_{\mathrm{crit}}=\gamma N/\beta$ を使った．

**2．感染性を持つ人数の最大値**

**主張**

$S_0>S_{\mathrm{crit}}$ ， $I_0>0$ のとき，感染性を持つ人数の最大値 $I_{\mathrm{peak}}$ は，

$$
I_{\mathrm{peak}}=I_0+S_0-S_{\mathrm{crit}}
-S_{\mathrm{crit}}\log\left(\frac{S_0}{S_{\mathrm{crit}}}\right)
$$

である．

**証明・ステップ1：保存される値の比較**

初期時刻と感染性を持つ人数のピーク時刻で $H$ が同じなので，

$$
S_0+I_0-S_{\mathrm{crit}}\log(S_0/N)
=S_{\mathrm{crit}}+I_{\mathrm{peak}}
-S_{\mathrm{crit}}\log(S_{\mathrm{crit}}/N).
$$

**証明・ステップ2：整理**

$I_{\mathrm{peak}}$ について解き，対数の差を一つにまとめると主張の式を得る．

**初期条件の確認**

$S_0=S_{\mathrm{crit}}$ なら，この式は $I_{\mathrm{peak}}=I_0$ となる． $S_0<S_{\mathrm{crit}}$ では初めから $I$ が減少するので，最大値は $I_0$ として扱う．

**3．数値解との比較**

導いた式をそのまま計算し，本文の出力時刻での最大値と比較する．

% cell:advanced2_calc
```python
I_peak_formula = I_initial + S[0] - S_critical - S_critical * np.log(S[0] / S_critical)
peak_comparison = pd.DataFrame({
    "求め方": ["保存量からの式", "0.01日間隔で出力した数値解"],
    "I(t)の最大値 [人]": [I_peak_formula, I[peak_index]],
})
print(peak_comparison.round(3).to_string(index=False))
print(f"人数の差: {I_peak_formula - I[peak_index]:.3f} [人]")
```

% output:advanced2_calc
```text
            求め方  I(t)の最大値 [人]
        保存量からの式     30079.607
0.01日間隔で出力した数値解     30079.604
人数の差: 0.003 [人]
```

**解説**：式は連続時間での $I(t)$ の最大値を与える．数値解からの値は0.01日間隔の出力時刻で得た $I(t)$ の最大値なので，出力時刻の間にある真のピークとの差も含む．
````

### 感染流行の周期的な繰り返し

````{note} 発展課題3：流行サイクルを表すモデルの考察・調査

次の設問に答えよ．

1. 複数年にわたって感染流行が周期的に繰り返される現象を考える．講義で扱ったSIRモデルまたはSEIRモデルを出発点とし，周期的な流行を再現するためにはモデルをどのように変更すればよいか，<span style="color:red">考察・調査した内容を説明せよ</span>．追加・変更する仮定と，その変更が流行の繰り返しに結び付く理由を示せ．

自分で考察しても，文献やWeb上の資料を調査してもよい．調査した場合は参照した資料の書誌情報またはURLを添えよ．

````

````{visible-answer} 発展課題3の解答例

**変更の方針**

基本のSIRモデルでは，感染に伴って感受性者が減少し，除去者は感受性者に戻らない．繰り返す流行を表すため，感受性者が再び増える仕組みと感染伝播率の季節変化を導入する．

**免疫の低下による感受性者の補充**

回復後の免疫が時間の経過とともに失われ，再び感染し得る状態になると仮定する．ここでは除去を回復として扱い， $R(t)$ を免疫を持つ回復者の人数とする．隔離の効果は省略する．区画 $R$ から $S$ への移行を加えたものを**SIRSモデル**と呼ぶ．

$$
\begin{aligned}
\dfrac{dS}{dt}&=-\beta\dfrac{SI}{N}+\omega R,\\
\dfrac{dI}{dt}&=\beta\dfrac{SI}{N}-\gamma I,\\
\dfrac{dR}{dt}&=\gamma I-\omega R.
\end{aligned}
$$

- $\omega>0$ ：免疫を失って感受性者へ戻る移行率（1/日）．この一定率の仮定では平均免疫持続期間は $1/\omega$ 日である．
- $\omega R$ ：単位時間当たりに感受性者へ戻る人数（人/日）．

流行後に感受性者が再び増えると，感染が再拡大する条件が整う．ただし，**係数一定の基本的なSIRSモデルでは，振動が生じても次第に減衰する**．持続的な周期変動を表すため，本例では次の季節変化も加える．[SIRSモデルの解析例](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1001079)

**感染伝播率の季節変化**

第9回の周期外力と同様に，気象条件や接触行動の季節変化を感染伝播率の時間変化として表す．上の方程式の $\beta$ を，例えば次の $\beta(t)$ へ置き換える．

$$
\beta(t)=\beta_0\left[1+\varepsilon\cos\left(\frac{2\pi t}{T}\right)\right].
$$

- $\beta_0>0$ ：感染伝播率の平均値（1/日）．
- $0\leq\varepsilon<1$ ：平均値に対する変動の振幅．
- $T>0$ ：感染伝播率が変化する周期（日）．年周期を仮定する場合は $T=365$ とする．

感受性者の補充と感染伝播率の変化により，実効再生産数

$$
\mathcal{R}_{\mathrm{eff}}(t)=\frac{\beta(t)}{\gamma}\frac{S(t)}{N}
$$

が1を上回る期間と下回る期間が繰り返される条件では，感染性を持つ人数の増加と減少が反復する．このような季節変化を持つSIRSモデルでは，パラメタの条件に応じて持続的な流行サイクルを再現できる．[周期的な解の解析例](https://journals.plos.org/ploscompbiol/article?id=10.1371/journal.pcbi.1001079)

この案を検証する際は，基本のSIRモデル，係数一定のSIRSモデル，季節変化を加えたSIRSモデルを複数年にわたって比較し，**波が減衰するか，持続するか**を確認する．感染性待ち時間も扱う場合は，課題2のSEIRモデルへ区画 $R$ から $S$ への移行と感染伝播率の季節変化を加え，SEIRSモデルへ拡張できる．

````
