"""Point-in-time features: row t may use data up to and including day t, nothing later."""
from collections.abc import Callable

import numpy as np
import pandas as pd

LAGS = (1, 2, 3, 5, 10, 20)


def make_features(y: pd.Series) -> pd.DataFrame:
    lr = np.log(y).diff()
    f = pd.DataFrame(index=y.index)
    for k in LAGS:
        f[f"ret_lag{k}"] = lr.shift(k - 1)  # lag1 = today's return, known at close
    for w in (5, 20, 60):
        f[f"ret_mean{w}"] = lr.rolling(w).mean()
        f[f"ret_std{w}"] = lr.rolling(w).std()
    f["mom20"] = np.log(y / y.rolling(20).mean())
    f["mom60"] = np.log(y / y.rolling(60).mean())
    idx = pd.DatetimeIndex(y.index)
    f["dow"] = idx.day_of_week
    f["month"] = idx.month
    return f


def make_target(y: pd.Series, h: int) -> pd.Series:
    """Log return from t to t+h. Uses the future by design: never a feature."""
    return pd.Series(np.log(y.shift(-h) / y), index=y.index)


def assert_point_in_time(
    fn: Callable[[pd.Series], pd.DataFrame], y: pd.Series, n_checks: int = 25, seed: int = 0
) -> None:
    """Features at t from the truncated series must equal features at t from the full series.

    If a feature peeks forward (e.g. shift(-1), centred rolling, full-sample scaling),
    truncating the future changes the value and this raises AssertionError.
    """
    full = fn(y)
    rng = np.random.default_rng(seed)
    for t in rng.integers(len(y) // 2, len(y), size=n_checks):
        part = fn(y.iloc[: t + 1]).iloc[-1].to_numpy(dtype=float)
        whole = full.iloc[t].to_numpy(dtype=float)
        if not np.allclose(part, whole, equal_nan=True):
            raise AssertionError(f"look-ahead leakage detected at {y.index[t].date()}")
