# ADR-0007: Promotion rule

Status: accepted

## Context
Retraining must not silently replace a model with a worse or merely lucky one.

## Decision
A challenger replaces the champion only if (a) it beats naive at every horizon and (b) its mean relative MAE is at least 2 percent lower than the champion's, both on the same backtest window. The first champion needs (a) and the best mean, otherwise naive is champion. Every outcome and reason is logged.

## Consequences
Naive can be champion; for WTI it is. Strictness means promotions are rare. Rule lives in pricecast/promote.py with tests.
