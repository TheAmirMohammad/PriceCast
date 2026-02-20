"""Serving + monitoring on top of the registry."""
from datetime import UTC, datetime

import numpy as np
import pandas as pd
from sqlalchemy import insert, select
from sqlalchemy.engine import Engine

from pricecast import registry
from pricecast.config import Settings
from pricecast.db import forecast_errors, forecasts
from pricecast.ingest import load_series


def forecast_from(row, y: pd.Series, horizons: list[int]) -> dict[int, dict]:
    model = registry.load_model(row)
    pts = model.predict(horizons, y)
    out = {}
    for h in horizons:
        lo_q, hi_q = row["metrics"]["backtest"][str(h)]["resid_q"]  # residuals are log(actual/pred)
        out[h] = {
            "horizon": h,
            "origin_date": str(y.index[-1].date()),
            "target_date": str((y.index[-1] + pd.offsets.BDay(h)).date()),
            "point": pts[h], "lo": pts[h] * float(np.exp(lo_q)), "hi": pts[h] * float(np.exp(hi_q)),
            "model_kind": row["kind"], "model_id": row["id"],
            "trained_through": str(row["trained_through"]),
        }
    return out


def record_forecasts(engine: Engine, series_id: str, settings: Settings, as_of: str | None = None) -> int:
    row = registry.champion(engine, series_id)
    if row is None:
        raise LookupError(f"no champion for {series_id}; run train first")
    y = load_series(engine, series_id)
    if as_of:
        y = y.loc[:as_of]
    n = 0
    with engine.begin() as c:
        for h, f in forecast_from(row, y, settings.horizons).items():
            origin = y.index[-1].date()
            exists = c.execute(select(forecasts.c.id).where(
                forecasts.c.series_id == series_id, forecasts.c.model_id == row["id"],
                forecasts.c.origin_date == origin, forecasts.c.horizon == h)).first()
            if exists:
                continue  # idempotent: one forecast per (model, origin, horizon)
            c.execute(insert(forecasts).values(
                series_id=series_id, model_id=row["id"], origin_date=origin, horizon=h,
                target_date=pd.Timestamp(f["target_date"]).date(), point=f["point"], lo=f["lo"],
                hi=f["hi"], created_at=datetime.now(UTC)))
            n += 1
    return n


def evaluate_forecasts(engine: Engine, series_id: str) -> int:
    """Score stored forecasts whose target date has arrived."""
    y = load_series(engine, series_id)
    n = 0
    with engine.begin() as c:
        scored = select(forecast_errors.c.forecast_id)
        todo = c.execute(select(forecasts).where(
            forecasts.c.series_id == series_id, forecasts.c.id.not_in(scored),
            forecasts.c.target_date <= y.index[-1].date())).mappings().all()
        for f in todo:
            actual = float(y.loc[pd.Timestamp(f["target_date"])])
            c.execute(insert(forecast_errors).values(
                forecast_id=f["id"], series_id=series_id, horizon=f["horizon"],
                target_date=f["target_date"], actual=actual,
                abs_log_error=abs(float(np.log(actual / f["point"]))),
                covered=int(f["lo"] <= actual <= f["hi"])))
            n += 1
    return n


def monitoring_status(engine: Engine, series_id: str, settings: Settings) -> list[dict]:
    """Recent realised error vs the champion's backtest error band, per horizon.

    Flag when the mean of the last `monitor_window` abs log errors exceeds
    hist_mean + 2 * hist_std / sqrt(window): i.e. error is outside its historical band.
    """
    row = registry.champion(engine, series_id)
    if row is None:
        return []
    out = []
    with engine.connect() as c:
        for h in settings.horizons:
            band = row["metrics"]["backtest"][str(h)]
            errs = c.execute(
                select(forecast_errors.c.abs_log_error, forecast_errors.c.covered)
                .where(forecast_errors.c.series_id == series_id, forecast_errors.c.horizon == h)
                .order_by(forecast_errors.c.target_date.desc()).limit(settings.monitor_window)
            ).all()
            item: dict = {"horizon": h, "n_realised": len(errs), "flag": "insufficient_data",
                          "hist_mean": band["abs_log_err_mean"], "hist_std": band["abs_log_err_std"]}
            if len(errs) >= 5:
                recent = float(np.mean([e[0] for e in errs]))
                limit = band["abs_log_err_mean"] + 2 * band["abs_log_err_std"] / np.sqrt(len(errs))
                item |= {"recent_mean": recent, "limit": float(limit),
                         "coverage": float(np.mean([e[1] for e in errs])),
                         "flag": "drift" if recent > limit else "ok"}
            out.append(item)
    return out
