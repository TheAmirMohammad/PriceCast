from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="PRICECAST_", env_file=".env", extra="ignore")

    database_url: str = "sqlite:///pricecast.db"
    admin_token: str = "change-me"
    data_dir: str = "data/raw"
    horizons: list[int] = [1, 5, 20]  # business days ahead
    backtest_start: str = "2018-01-01"  # first forecast origin of the walk-forward window
    backtest_step: int = 21  # business days between origins
    promotion_margin: float = 0.02  # challenger must beat champion's mean rel. MAE by 2 %
    interval_quantiles: tuple[float, float] = (0.10, 0.90)  # 80 % prediction interval
    monitor_window: int = 20  # realised forecasts per horizon used for drift checks
