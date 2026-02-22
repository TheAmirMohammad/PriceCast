from datetime import date

import pytest
from fastapi.testclient import TestClient

from pricecast import service
from pricecast.api import create_app
from pricecast.ingest import ingest_series
from pricecast.models.forecasters import Boost, Naive, SeasonalNaive
from pricecast.train import train_series


@pytest.fixture
def seeded(engine, settings, y):
    ingest_series(engine, "syn", y, "Synthetic", "USD", "synthetic://seed1", date(2026, 1, 1))
    f = {"naive": Naive, "seasonal_naive": SeasonalNaive, "hgb": lambda: Boost(settings.horizons)}
    return train_series(engine, "syn", settings, factories=f)


def test_ingest_is_idempotent(engine, y):
    a = ingest_series(engine, "syn", y, "S", "USD", "u", date(2026, 1, 1))
    b = ingest_series(engine, "syn", y, "S", "USD", "u", date(2026, 1, 1))
    assert a["inserted"] == len(y) and b["inserted"] == 0 and b["revised"] == 0


def test_api_flow(engine, settings, seeded):
    c = TestClient(create_app(settings, engine))
    assert c.get("/healthz").json() == {"status": "ok"}
    assert c.get("/series").json()[0]["series"] == "syn"
    f = c.get("/forecast/syn?horizon=5").json()
    assert f["lo"] < f["point"] < f["hi"] and "advice" in f["disclaimer"] and f["model_kind"]
    assert c.get("/forecast/syn?horizon=7").status_code == 422
    assert c.get("/forecast/nope").status_code == 404
    assert "backtest" in c.get("/models/syn").json()
    assert c.post("/retrain/syn").status_code == 401
    assert c.post("/retrain/syn", headers={"x-admin-token": "t"}).status_code == 202
    assert "pricecast_forecast_requests_total" in c.get("/metrics").text


def test_one_champion_and_monitoring(engine, settings, seeded):
    from sqlalchemy import func, select

    from pricecast.db import models
    with engine.connect() as c:
        n = c.execute(select(func.count()).where(models.c.status == "champion")).scalar()
    assert n == 1
    # replay: forecast from an earlier origin, then score once the targets exist
    assert service.record_forecasts(engine, "syn", settings, as_of="2018-06-01") == 2
    assert service.record_forecasts(engine, "syn", settings, as_of="2018-06-01") == 0  # idempotent
    assert service.evaluate_forecasts(engine, "syn") == 2
    st = service.monitoring_status(engine, "syn", settings)
    assert {s["horizon"] for s in st} == {1, 5} and st[0]["flag"] == "insufficient_data"
