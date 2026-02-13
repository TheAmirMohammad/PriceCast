"""Replay monitoring: forecast from many past origins, score them, print drift status.

Usage: PRICECAST_DATABASE_URL=sqlite:///pricecast.db python scripts_replay.py wti 2025-06-02
"""
import sys

import pandas as pd

from pricecast import service
from pricecast.config import Settings
from pricecast.db import make_engine
from pricecast.ingest import load_series

series, start = sys.argv[1], sys.argv[2]
cfg = Settings()
engine = make_engine(cfg.database_url)
y = load_series(engine, series)
for origin in y.loc[start:].index[::5]:  # weekly origins
    service.record_forecasts(engine, series, cfg, as_of=str(origin.date()))
print("scored", service.evaluate_forecasts(engine, series))
for row in service.monitoring_status(engine, series, cfg):
    print(pd.Series(row).to_dict())
