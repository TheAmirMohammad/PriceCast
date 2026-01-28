from datetime import date
from pathlib import Path

import httpx
import pandas as pd
from sqlalchemy import delete, insert, select
from sqlalchemy.engine import Engine

from pricecast.db import observations, series_meta
from pricecast.quality import clean
from pricecast.sources import CATALOG, Source


def read_fred_csv(path_or_text) -> pd.Series:
    df = pd.read_csv(path_or_text)
    s = pd.Series(pd.to_numeric(df.iloc[:, 1], errors="coerce").to_numpy(), index=pd.to_datetime(df.iloc[:, 0]))
    return s  # "." markers become NaN and are dropped by quality.clean


def fetch(src: Source, data_dir: str) -> pd.Series:
    r = httpx.get(src.url, timeout=60, follow_redirects=True)
    r.raise_for_status()
    Path(data_dir).mkdir(parents=True, exist_ok=True)
    (Path(data_dir) / f"{src.fred_id}.csv").write_text(r.text)  # refresh the committed snapshot
    return read_fred_csv(Path(data_dir) / f"{src.fred_id}.csv")


def ingest_series(
    engine: Engine, series_id: str, raw: pd.Series, name: str, unit: str, source_url: str,
    retrieved_on: date,
) -> dict:
    """Idempotent upsert of raw published values plus provenance and a quality report."""
    raw = raw.dropna()
    rows = {pd.Timestamp(str(d)).date(): float(v) for d, v in raw.items()}
    _, quality = clean(raw)
    with engine.begin() as c:
        existing = dict(c.execute(
            select(observations.c.date, observations.c.value).where(observations.c.series_id == series_id)
        ).all())
        new = [{"series_id": series_id, "date": d, "value": v} for d, v in rows.items() if d not in existing]
        revised = [d for d, v in rows.items() if d in existing and existing[d] != v]
        for d in revised:  # sources revise history; keep the latest and report how often it happens
            c.execute(observations.update().where(
                (observations.c.series_id == series_id) & (observations.c.date == d)
            ).values(value=rows[d]))
        c.execute(delete(series_meta).where(series_meta.c.series_id == series_id))
        c.execute(insert(series_meta).values(
            series_id=series_id, name=name, unit=unit, source_url=source_url,
            retrieved_on=retrieved_on, quality=quality,
        ))
        if new:
            c.execute(insert(observations), new)
    return {"series": series_id, "inserted": len(new), "revised": len(revised), "quality": quality}


def ingest_catalog(engine: Engine, key: str, data_dir: str, online: bool = False) -> dict:
    src = CATALOG[key]
    raw = fetch(src, data_dir) if online else read_fred_csv(Path(data_dir) / f"{src.fred_id}.csv")
    return ingest_series(engine, key, raw, src.name, src.unit, src.url, date.today())


def load_series(engine: Engine, series_id: str) -> pd.Series:
    """Cleaned business-day price series for modelling."""
    with engine.connect() as c:
        rows = c.execute(
            select(observations.c.date, observations.c.value)
            .where(observations.c.series_id == series_id).order_by(observations.c.date)
        ).all()
    if not rows:
        raise KeyError(series_id)
    raw = pd.Series([v for _, v in rows], index=pd.to_datetime([d for d, _ in rows]))
    y, _ = clean(raw)
    y.name = series_id
    return y
