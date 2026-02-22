import pickle
from datetime import UTC, date, datetime

from sqlalchemy import insert, select, update
from sqlalchemy.engine import Engine

from pricecast.db import models


def save(engine: Engine, series_id: str, kind: str, model, trained_through: date, metrics: dict) -> int:
    with engine.begin() as c:
        res = c.execute(insert(models).values(
            series_id=series_id, kind=kind, trained_through=trained_through, status="challenger",
            metrics=metrics, artifact=pickle.dumps(model), created_at=datetime.now(UTC),
        ))
        return int(res.inserted_primary_key[0])  # type: ignore[index]


def champion(engine: Engine, series_id: str):
    with engine.connect() as c:
        return c.execute(
            select(models).where(models.c.series_id == series_id, models.c.status == "champion")
        ).mappings().first()


def load_model(row):
    return pickle.loads(row["artifact"])


def retire_older_and_set_champion(engine: Engine, series_id: str, new_ids: list[int], champ_id: int) -> None:
    with engine.begin() as c:
        c.execute(update(models).where(
            models.c.series_id == series_id, models.c.id < min(new_ids), models.c.status != "retired"
        ).values(status="retired"))
        c.execute(update(models).where(models.c.id == champ_id).values(status="champion"))
