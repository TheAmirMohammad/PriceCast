"""Seeded synthetic prices so tests and CI never touch the network."""
import numpy as np
import pandas as pd


def synthetic_series(n: int = 900, seed: int = 0, start: str = "2015-01-05") -> pd.Series:
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range(start, periods=n)
    season = 0.02 * np.sin(2 * np.pi * np.arange(n) / 252)
    vol = np.where(np.arange(n) % 400 < 300, 0.012, 0.025)  # calm / turbulent regimes
    ret = rng.normal(0.0001, vol) + np.diff(season, prepend=0.0)
    return pd.Series(50 * np.exp(np.cumsum(ret)), index=idx, name="synthetic")
