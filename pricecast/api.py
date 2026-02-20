import hmac

import structlog
from fastapi import BackgroundTasks, Depends, FastAPI, Header, HTTPException, Query
from prometheus_client import CollectorRegistry, Counter, generate_latest
from prometheus_client.core import GaugeMetricFamily
from sqlalchemy import select
from sqlalchemy.engine import Engine
from starlette.responses import Response

from pricecast import registry, service
from pricecast.config import Settings
from pricecast.db import make_engine, series_meta
from pricecast.ingest import load_series
from pricecast.train import train_series

log = structlog.get_logger()


class _Collector:
    """Computed on scrape so the gauges always reflect the database."""

    def __init__(self, engine: Engine, settings: Settings):
        self.engine, self.settings = engine, settings

    def collect(self):
        drift = GaugeMetricFamily("pricecast_drift_flag", "1 if recent error left its band", labels=["series", "horizon"])
        err = GaugeMetricFamily("pricecast_recent_abs_log_error", "Mean recent abs log error", labels=["series", "horizon"])
        try:
            with self.engine.connect() as c:
                ids = [r[0] for r in c.execute(select(series_meta.c.series_id))]
            for s in ids:
                for m in service.monitoring_status(self.engine, s, self.settings):
                    lab = [s, str(m["horizon"])]
                    drift.add_metric(lab, 1.0 if m["flag"] == "drift" else 0.0)
                    if "recent_mean" in m:
                        err.add_metric(lab, m["recent_mean"])
        except Exception:
            log.exception("collector_failed")
        yield drift
        yield err


def create_app(settings: Settings | None = None, engine: Engine | None = None) -> FastAPI:
    settings = settings or Settings()
    engine = engine or make_engine(settings.database_url)
    app = FastAPI(title="PriceCast", version="0.1.0",
                  description="Forecasts only. Not financial or trading advice.")
    reg = CollectorRegistry()
    requests = Counter("pricecast_forecast_requests_total", "Forecast requests", ["series"], registry=reg)
    reg.register(_Collector(engine, settings))

    def admin(x_admin_token: str = Header(default="")) -> None:
        if not hmac.compare_digest(x_admin_token, settings.admin_token):
            raise HTTPException(401, "admin token required")

    def known(series_id: str) -> None:
        with engine.connect() as c:
            if not c.execute(select(series_meta.c.series_id).where(series_meta.c.series_id == series_id)).first():
                raise HTTPException(404, f"unknown series {series_id}")

    @app.get("/healthz")
    def healthz():
        return {"status": "ok"}

    @app.get("/metrics")
    def metrics():
        return Response(generate_latest(reg), media_type="text/plain; version=0.0.4")

    @app.get("/series")
    def list_series():
        with engine.connect() as c:
            rows = c.execute(select(series_meta)).mappings().all()
        return [{"series": r["series_id"], "name": r["name"], "unit": r["unit"],
                 "source_url": r["source_url"], "retrieved_on": str(r["retrieved_on"]),
                 "first": r["quality"]["first"], "last": r["quality"]["last"],
                 "n_obs": r["quality"]["n_clean"], "quality": r["quality"]} for r in rows]

    @app.get("/forecast/{series_id}")
    def forecast(series_id: str, horizon: int = Query(5)):
        known(series_id)
        if horizon not in settings.horizons:
            raise HTTPException(422, f"horizon must be one of {settings.horizons}")
        row = registry.champion(engine, series_id)
        if row is None:
            raise HTTPException(409, "no trained model yet")
        requests.labels(series_id).inc()
        out = service.forecast_from(row, load_series(engine, series_id), [horizon])[horizon]
        out["interval"] = "80% empirical interval from walk-forward residuals; not a guarantee"
        out["disclaimer"] = "Not financial or trading advice."
        return out

    @app.get("/models/{series_id}")
    def model_info(series_id: str):
        known(series_id)
        row = registry.champion(engine, series_id)
        if row is None:
            raise HTTPException(409, "no trained model yet")
        return {"model_id": row["id"], "kind": row["kind"], "trained_through": str(row["trained_through"]),
                "backtest": row["metrics"]["backtest"]}

    @app.post("/retrain/{series_id}", dependencies=[Depends(admin)], status_code=202)
    def retrain(series_id: str, tasks: BackgroundTasks):
        known(series_id)
        tasks.add_task(train_series, engine, series_id, settings)
        return {"status": "accepted"}

    @app.get("/monitoring/{series_id}")
    def monitoring(series_id: str):
        known(series_id)
        return {"series": series_id, "horizons": service.monitoring_status(engine, series_id, settings)}

    return app


def app_factory() -> FastAPI:  # uvicorn --factory pricecast.api:app_factory
    return create_app()
