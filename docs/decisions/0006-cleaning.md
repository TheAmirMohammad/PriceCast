# ADR-0006: Data cleaning policy

Status: accepted

## Context
WTI printed -36.98 USD on 2020-04-20. Sources publish NaN markers, holidays and duplicate dates.

## Decision
Drop NaN, duplicate dates (keep last), weekend stamps and non-positive prices; reindex to Monday to Friday and forward-fill. Flag, do not remove, daily jumps above 0.4 in log terms. Raw values are stored untouched; cleaning happens on read and the report is stored per series.

## Consequences
The negative-price day is replaced by the previous price, so the model never sees the crash. A real trading system would need a different treatment. Forward-filled days score as zero error for naive, a known small flattering effect.
