# ADR-0002: Model registry as a PostgreSQL table

Status: accepted

## Context
Need versioned models, backtest metrics and a champion pointer. MLflow adds a server and a second store for one table's worth of data.

## Decision
Table `models` holds kind, trained_through, status (champion/challenger/retired), metrics JSON and a pickled artifact. Exactly one champion per series.

## Consequences
Pickles are trusted, internal-only artifacts (written and read by this service). No artifact lineage UI. Swap to MLflow if models get large or multi-team.
