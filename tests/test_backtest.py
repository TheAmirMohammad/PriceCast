import numpy as np

from pricecast.backtest import evaluate_models, summarize, walk_forward
from pricecast.models.forecasters import Boost, Naive, SeasonalNaive


def test_forecaster_never_sees_future(y):
    seen = []

    class Spy(Naive):
        def fit(self, hist):
            seen.append(hist)
            return self

        def predict(self, horizons, hist):
            assert hist is seen[-1]
            return super().predict(horizons, hist)

    res = walk_forward(y, Spy, [1, 5], "2016-06-01", 60)
    for hist, origin in zip(seen, sorted(res["origin"].unique())):
        assert hist.index[-1] == origin  # history ends exactly at the forecast origin
    assert (res["target_date"] > res["origin"]).all()
    assert res["target_date"].max() <= y.index[-1]


def test_naive_actual_matches_series(y):
    res = walk_forward(y, Naive, [5], "2016-06-01", 60)
    for _, r in res.iterrows():
        assert r["actual"] == y.loc[r["target_date"]]
        assert r["pred"] == y.loc[r["origin"]]


def test_summary_and_boost_trains(y):
    f = {"naive": Naive, "seasonal_naive": SeasonalNaive, "hgb": lambda: Boost([1, 5])}
    s = summarize(evaluate_models(y, f, [1, 5], "2016-06-01", 90))
    assert s["naive"][1]["rel_mae"] == 1.0
    assert all(np.isfinite(m["mae"]) for per in s.values() for m in per.values())
    lo, hi = s["hgb"][5]["resid_q"]
    assert lo < hi
