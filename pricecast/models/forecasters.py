"""Forecasters share one contract: fit(history) then predict(horizons, history).

`predict` takes the history up to the forecast origin so a stored model can forecast from a
newer origin than it was trained on (the fitted parameters stay, the inputs move forward).
Every forecaster returns point forecasts in price units for business-day horizons.
"""
import warnings
from collections.abc import Sequence

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor
from statsmodels.tsa.holtwinters import ExponentialSmoothing

from pricecast.features import make_features, make_target


class Naive:
    kind = "naive"

    def fit(self, y: pd.Series) -> "Naive":
        return self

    def predict(self, horizons: Sequence[int], y: pd.Series) -> dict[int, float]:
        return {h: float(y.iloc[-1]) for h in horizons}


class SeasonalNaive:
    """Value from the same point one year (252 business days) before the target date."""

    kind = "seasonal_naive"

    def __init__(self, period: int = 252):
        self.period = period

    def fit(self, y: pd.Series) -> "SeasonalNaive":
        return self

    def predict(self, horizons: Sequence[int], y: pd.Series) -> dict[int, float]:
        n = len(y)
        out = {}
        for h in horizons:
            pos = n - 1 + h - self.period * int(np.ceil(h / self.period))
            out[h] = float(y.iloc[pos]) if pos >= 0 else float(y.iloc[-1])
        return out


class ETS:
    """Damped-trend exponential smoothing on log price (last 2000 days to bound fit time)."""

    kind = "ets"

    def __init__(self) -> None:
        self._fit_len = -1
        self._res = None

    def _fit(self, y: pd.Series) -> None:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            ly = np.log(y.iloc[-2000:].to_numpy())
            self._res = ExponentialSmoothing(
                ly, trend="add", damped_trend=True, initialization_method="estimated"
            ).fit()
        self._fit_len = len(y)

    def fit(self, y: pd.Series) -> "ETS":
        self._fit(y)
        return self

    def predict(self, horizons: Sequence[int], y: pd.Series) -> dict[int, float]:
        if len(y) != self._fit_len:  # newer origin than training: refit on the new history
            self._fit(y)
        fc = np.exp(self._res.forecast(max(horizons)))  # type: ignore[union-attr,attr-defined]
        return {h: float(fc[h - 1]) for h in horizons}


class Boost:
    """One gradient-boosting model per horizon predicting the h-day log return."""

    kind = "hgb"

    def __init__(self, horizons: Sequence[int], seed: int = 0):
        self.horizons = list(horizons)
        self.seed = seed
        self.models: dict[int, HistGradientBoostingRegressor] = {}

    def fit(self, y: pd.Series) -> "Boost":
        x = make_features(y)
        for h in self.horizons:
            t = make_target(y, h)
            ok = t.notna()  # rows whose outcome t+h lies inside the training history
            self.models[h] = HistGradientBoostingRegressor(
                max_iter=100, learning_rate=0.05, max_depth=3, random_state=self.seed
            ).fit(x[ok], t[ok])
        return self

    def predict(self, horizons: Sequence[int], y: pd.Series) -> dict[int, float]:
        last = make_features(y).iloc[[-1]]
        return {h: float(y.iloc[-1] * np.exp(self.models[h].predict(last)[0])) for h in horizons}


def default_factories(horizons: Sequence[int]) -> dict:
    return {
        "naive": Naive,
        "seasonal_naive": SeasonalNaive,
        "ets": ETS,
        "hgb": lambda: Boost(horizons),
    }
