# PriceCast

Daily commodity price forecasting service: ingest public prices with provenance, backtest several
models honestly against a naive baseline, serve forecasts with intervals, retrain on a schedule
with a champion/challenger rule, and watch live error against its historical band.

> **Not trading advice.** Forecasts are statistical outputs on public data. Every forecast response
> carries this disclaimer and a prediction interval.

## Result first (measured, real data)

Walk-forward, expanding window, origins 2018-01-01 to 2026-11-09, horizons 1/5/20 business days.
Numbers are `MAE / naive MAE` (below 1.00 beats naive). Full tables, including every loss:
`benchmarks/backtest_*.md`.

| series | ets (h1/5/20) | hgb (h1/5/20) | seasonal naive (h1/5/20) | champion |
|---|---|---|---|---|
| WTI | 1.035 / 1.013 / 1.009 | 1.014 / 1.005 / 1.031 | 11.98 / 6.58 / 3.25 | **naive** |
| Brent | 1.006 / 1.003 / 0.995 | 0.982 / 1.001 / 0.995 | 11.78 / 6.63 / 3.21 | **naive** |
| Henry Hub | 1.000 / 1.000 / 1.000 | 0.892 / 0.898 / 0.924 | 5.54 / 2.84 / 2.08 | **hgb** |

Honest reading: on oil, nothing beats a random-walk baseline. Only gradient boosting on natural
gas gains (about 8 to 11 percent lower MAE). The system's job is to say so, and it does: naive is
allowed to be champion.

## Architecture

```mermaid
flowchart LR
  FRED[FRED/EIA CSV] --> ingest --> clean[quality: clean + report] --> PG[(PostgreSQL)]
  PG --> train[train: walk-forward backtest] --> reg[(model registry table)]
  reg --> promote{promotion rule}
  promote --> api[FastAPI]
  api --> PG
  sched[scheduler] --> ingest & train & monitor
  monitor --> PG
  api -->|/metrics| prom[Prometheus] --> graf[Grafana]
```

## Run

```bash
docker compose up --build        # db, bootstrap, api :8000, scheduler, prometheus :9090, grafana :3000
curl 'localhost:8000/forecast/henry_hub?horizon=5'
```

Local without Docker (SQLite):

```bash
uv sync
export PRICECAST_DATABASE_URL=sqlite:///pricecast.db
uv run pricecast ingest && uv run pricecast train   # ~3 min, writes benchmarks/
uv run pricecast serve
uv run pytest -q
```

API: `GET /series`, `GET /forecast/{series}?horizon=`, `GET /models/{series}`,
`POST /retrain/{series}` (header `X-Admin-Token`), `GET /monitoring/{series}`, `/healthz`,
`/metrics`. Spec in `openapi.json`.

## How it avoids the classic traps

- **Look-ahead leakage:** features use only data up to the origin; `assert_point_in_time` and tests
  (`tests/test_features.py`) fail on a `shift(-1)` feature and on full-sample scaling. A spy
  forecaster test proves the backtest never hands a model data past the origin.
- **Bad data:** negative WTI price (2020-04-20), holidays, duplicates, jumps. Policy in ADR-0006,
  report stored per series.
- **Promotion:** challenger must beat naive at every horizon and beat the champion's mean relative
  MAE by 2 percent on the same window (ADR-0007, `pricecast/promote.py`).
- **Intervals always returned:** empirical residual quantiles from the backtest (ADR-0005).

Decisions: `docs/decisions/`. Data provenance: `data/SOURCES.md`.

## Limitations

- `docker compose up` was **not run** in this environment (no Docker); the Python path, tests and
  backtests were. Grafana dashboard JSON is unrendered.
- The monitoring replay (`scripts_replay.py`) scores forecasts made by a model trained through the
  latest date, so it flatters accuracy; it demonstrates the mechanics, not live drift. No drift
  alert has been observed.
- Registry stores pickled models: trusted, internal artifacts only (ADR-0002).
- Forward-filled holidays score as zero error for naive: a small flattering effect on baseline.
- Three series, daily spot only; seasonal naive uses a 252-day lag and is poor by design.
- Intervals assume past error distribution persists; realised coverage is tracked, not adapted.
- Scheduler timer lives in memory (ADR-0003).

## What next

Conformal adaptive intervals, exogenous features (storage, rig counts), more series, a real
orchestrator, and running compose in CI.

MIT licensed.
