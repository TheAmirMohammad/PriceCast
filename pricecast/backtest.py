"""Walk-forward (expanding window) backtest. A forecaster only ever sees y[: origin + 1]."""
from collections.abc import Callable, Mapping, Sequence

import numpy as np
import pandas as pd


def walk_forward(
    y: pd.Series, factory: Callable, horizons: Sequence[int], start: str, step: int,
    min_train: int = 300,
) -> pd.DataFrame:
    n = len(y)
    first = max(int(y.index.searchsorted(pd.Timestamp(start))), min_train)  # type: ignore[arg-type]
    rows = []
    for i in range(first, n - min(horizons), step):
        train = y.iloc[: i + 1]  # the ONLY data the model receives
        preds = factory().fit(train).predict(list(horizons), train)
        for h in horizons:
            if i + h < n:  # outcome must already exist; no partial credit for the future
                rows.append((y.index[i], h, y.index[i + h], float(y.iloc[i + h]), preds[h]))
    return pd.DataFrame(rows, columns=["origin", "horizon", "target_date", "actual", "pred"])


def evaluate_models(
    y: pd.Series, factories: Mapping[str, Callable], horizons: Sequence[int], start: str, step: int
) -> pd.DataFrame:
    parts = []
    for kind, f in factories.items():
        df = walk_forward(y, f, horizons, start, step)
        df.insert(0, "model", kind)
        parts.append(df)
    return pd.concat(parts, ignore_index=True)


def summarize(results: pd.DataFrame, q: tuple[float, float] = (0.10, 0.90)) -> dict:
    """Per model: MAE/RMSE/MAPE, MAE relative to naive, interval quantiles, error band."""
    r = results.copy()
    r["err"] = r["pred"] - r["actual"]
    r["abs_err"] = r["err"].abs()
    r["log_err"] = np.log(r["actual"] / r["pred"])
    naive_mae = r[r["model"] == "naive"].groupby("horizon")["abs_err"].mean()
    out: dict = {}
    for kind, g in r.groupby("model"):
        per_h = {}
        for h, gh in g.groupby("horizon"):
            mae = float(gh["abs_err"].mean())
            per_h[int(str(h))] = {
                "n": len(gh),
                "mae": mae,
                "rmse": float(np.sqrt((gh["err"] ** 2).mean())),
                "mape": float((gh["abs_err"] / gh["actual"]).mean()),
                "rel_mae": mae / float(naive_mae[h]),
                "resid_q": [float(gh["log_err"].quantile(q[0])), float(gh["log_err"].quantile(q[1]))],
                "abs_log_err_mean": float(gh["log_err"].abs().mean()),
                "abs_log_err_std": float(gh["log_err"].abs().std()),
            }
        out[str(kind)] = per_h
    return out


def render_report(series_id: str, summary: dict, results: pd.DataFrame) -> str:
    horizons = sorted(next(iter(summary.values())))
    span = f"{results['origin'].min().date()} to {results['origin'].max().date()}"
    lines = [
        f"# Backtest report: {series_id}", "",
        (f"Walk-forward, expanding window, origins {span}. "
         "`rel MAE` = model MAE / naive MAE at the same horizon (below 1.00 beats naive)."), "",
        "| model | " + " | ".join(f"h={h} MAE | h={h} rel MAE" for h in horizons) + " |",
        "|---|" + "---|---|" * len(horizons),
    ]
    for kind, per_h in summary.items():
        cells = " | ".join(f"{per_h[h]['mae']:.4f} | {per_h[h]['rel_mae']:.3f}" for h in horizons)
        lines.append(f"| {kind} | {cells} |")
    lines += ["", "## Where models lose to naive", ""]
    losses = [
        f"- `{k}` at h={h}: rel MAE {m['rel_mae']:.3f}"
        for k, per_h in summary.items() if k != "naive"
        for h, m in per_h.items() if m["rel_mae"] >= 1
    ]
    lines += losses or ["- none: every model beat naive at every horizon"]
    return "\n".join(lines) + "\n"
