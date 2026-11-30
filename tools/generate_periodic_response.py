"""第9回課題2の人工観測データを再生成する．実測値は含まない．"""

from pathlib import Path

import numpy as np
import pandas as pd


def main():
    time = np.linspace(0.0, 3.0, 37)
    baseline, amplitude, period = 200.0, 20.0, 1.0
    lam, initial = 6.0, 200.0
    omega = 2 * np.pi / period
    a = amplitude * lam**2 / (lam**2 + omega**2)
    b = -amplitude * lam * omega / (lam**2 + omega**2)
    response = (
        baseline
        + a * np.sin(omega * time)
        + b * np.cos(omega * time)
        + (initial - baseline - b) * np.exp(-lam * time)
    )
    rng = np.random.default_rng(20261130)
    observed = response + rng.normal(0.0, 0.6, len(time))
    output = Path(__file__).resolve().parents[1] / "data/periodic_response_practice.csv"
    pd.DataFrame({"elapsed_years": time, "response": observed}).to_csv(
        output, index=False, float_format="%.8f"
    )
    print(output.name, len(time), "行")


if __name__ == "__main__":
    main()
