"""Data-quality checks and the one place raw prices become a model-ready series."""
import numpy as np
import pandas as pd

JUMP_LOG = 0.4  # |daily log return| above this is flagged (kept, not removed)


def clean(raw: pd.Series) -> tuple[pd.Series, dict]:
    """Raw published values -> continuous business-day series of positive prices.

    Policy (see docs/decisions/ADR-0006): drop NaN, duplicates, weekend stamps and
    non-positive prices (WTI printed -36.98 on 2020-04-20; log models cannot use it);
    reindex to Mon-Fri and forward-fill holidays/removed days. Jumps are flagged only.
    """
    s = raw.copy()
    s.index = pd.DatetimeIndex(pd.to_datetime(s.index)).normalize()
    n_raw = len(s)
    s = s.dropna()
    dups = int(s.index.duplicated(keep="last").sum())
    s = s[~s.index.duplicated(keep="last")].sort_index()
    weekend = int((pd.DatetimeIndex(s.index).day_of_week >= 5).sum())
    s = s[pd.DatetimeIndex(s.index).day_of_week < 5]
    bad = s[s <= 0]
    s = s[s > 0]
    full = pd.bdate_range(s.index[0], s.index[-1])
    filled = int(len(full) - len(s))
    out = s.reindex(full).ffill()
    out.index.name = "date"
    missing = pd.Series(~full.isin(s.index), index=full)
    runs = missing.ne(missing.shift()).cumsum()[missing]
    longest_gap = int(runs.value_counts().max()) if len(runs) else 0
    jumps = np.log(out).diff().abs()
    report = {
        "n_raw": n_raw,
        "n_clean": len(out),
        "duplicates_dropped": dups,
        "weekend_dropped": weekend,
        "nonpositive_dropped": {str(pd.Timestamp(str(d)).date()): float(v) for d, v in bad.items()},
        "business_days_filled": filled,
        "longest_gap_days": longest_gap,
        "jumps_flagged": [str(d.date()) for d in jumps[jumps > JUMP_LOG].index],
        "first": str(out.index[0].date()),
        "last": str(out.index[-1].date()),
    }
    return out, report
