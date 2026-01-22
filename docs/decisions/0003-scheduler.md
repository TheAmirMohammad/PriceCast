# ADR-0003: Scheduler is a CLI loop in its own container

Status: accepted

## Context
Need daily ingest/monitor and weekly retrain. Airflow or Prefect is far heavier than three jobs.

## Decision
`pricecast schedule` loops: ingest, retrain if last run older than 7 days, record forecasts, score matured forecasts. Failures are logged per series and never stop the loop.

## Consequences
State of the weekly timer is in memory, so a restart retrains once early. Add a real orchestrator when there are dependencies between jobs.
