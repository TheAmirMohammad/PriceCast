from sqlalchemy import (
    JSON,
    Column,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    MetaData,
    String,
    Table,
    UniqueConstraint,
    create_engine,
)
from sqlalchemy.engine import Engine

metadata = MetaData()

series_meta = Table(
    "series_meta", metadata,
    Column("series_id", String, primary_key=True),
    Column("name", String, nullable=False),
    Column("unit", String, nullable=False),
    Column("source_url", String, nullable=False),
    Column("retrieved_on", Date, nullable=False),
    Column("quality", JSON, nullable=False),
)
observations = Table(  # raw values exactly as published; cleaning happens on read
    "observations", metadata,
    Column("series_id", String, ForeignKey("series_meta.series_id"), primary_key=True),
    Column("date", Date, primary_key=True),
    Column("value", Float, nullable=False),
)
models = Table(
    "models", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("series_id", String, nullable=False, index=True),
    Column("kind", String, nullable=False),
    Column("trained_through", Date, nullable=False),
    Column("status", String, nullable=False),  # champion | challenger | retired
    Column("metrics", JSON, nullable=False),
    Column("artifact", LargeBinary, nullable=False),  # pickle: trusted, internal use only
    Column("created_at", DateTime, nullable=False),
)
forecasts = Table(
    "forecasts", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("series_id", String, nullable=False, index=True),
    Column("model_id", Integer, ForeignKey("models.id"), nullable=False),
    Column("origin_date", Date, nullable=False),
    Column("horizon", Integer, nullable=False),
    Column("target_date", Date, nullable=False),
    Column("point", Float, nullable=False),
    Column("lo", Float, nullable=False),
    Column("hi", Float, nullable=False),
    Column("created_at", DateTime, nullable=False),
    UniqueConstraint("series_id", "model_id", "origin_date", "horizon"),
)
forecast_errors = Table(
    "forecast_errors", metadata,
    Column("forecast_id", Integer, ForeignKey("forecasts.id"), primary_key=True),
    Column("series_id", String, nullable=False, index=True),
    Column("horizon", Integer, nullable=False),
    Column("target_date", Date, nullable=False),
    Column("actual", Float, nullable=False),
    Column("abs_log_error", Float, nullable=False),
    Column("covered", Integer, nullable=False),  # 1 if actual fell inside [lo, hi]
)


def make_engine(url: str) -> Engine:
    if url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+psycopg://", 1)
    return create_engine(url, future=True)


def init_db(engine: Engine) -> None:
    metadata.create_all(engine)
