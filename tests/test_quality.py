import pandas as pd

from pricecast.quality import clean


def test_clean_handles_dirty_data():
    idx = pd.to_datetime(["2020-04-16", "2020-04-17", "2020-04-18", "2020-04-20", "2020-04-20", "2020-04-22"])
    raw = pd.Series([20.0, 18.0, 17.0, -36.98, -36.98, 13.0], index=idx)
    s, rep = clean(raw)
    assert (s > 0).all() and s.index.day_of_week.max() < 5
    assert list(s.index) == list(pd.bdate_range("2020-04-16", "2020-04-22"))
    assert rep["nonpositive_dropped"] == {"2020-04-20": -36.98}
    assert rep["weekend_dropped"] == 1 and rep["duplicates_dropped"] == 1
    assert s["2020-04-21"] == 18.0  # forward-filled over the removed negative price


def test_jump_flagged_not_removed():
    raw = pd.Series([10.0, 10.0, 30.0, 30.0], index=pd.bdate_range("2021-01-04", periods=4))
    s, rep = clean(raw)
    assert rep["jumps_flagged"] == ["2021-01-06"] and s.iloc[2] == 30.0
