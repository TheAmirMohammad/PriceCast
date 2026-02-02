import pytest
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool

from pricecast.config import Settings
from pricecast.db import init_db
from pricecast.synthetic import synthetic_series


@pytest.fixture
def engine():
    e = create_engine("sqlite://", poolclass=StaticPool, connect_args={"check_same_thread": False})
    init_db(e)
    return e


@pytest.fixture
def settings():
    return Settings(database_url="sqlite://", admin_token="t", horizons=[1, 5], backtest_start="2016-06-01",
                    backtest_step=60, monitor_window=10)


@pytest.fixture
def y():
    return synthetic_series(900, seed=1)
