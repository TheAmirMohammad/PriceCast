# ADR-0001: Plain PostgreSQL, no TimescaleDB

Status: accepted

## Context
Three daily series, about 25k rows in total.

## Decision
Use PostgreSQL with ordinary tables. Tests run the same SQLAlchemy Core code on SQLite.

## Consequences
No hypertables or continuous aggregates. Revisit if tick data or thousands of series arrive.
