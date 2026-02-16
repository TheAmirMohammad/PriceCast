# Backtest report: brent

Walk-forward, expanding window, origins 2018-01-01 to 2026-11-09. `rel MAE` = model MAE / naive MAE at the same horizon (below 1.00 beats naive).

| model | h=1 MAE | h=1 rel MAE | h=5 MAE | h=5 rel MAE | h=20 MAE | h=20 rel MAE |
|---|---|---|---|---|---|---|
| ets | 1.6362 | 1.006 | 3.0105 | 1.003 | 6.3582 | 0.995 |
| hgb | 1.5967 | 0.982 | 3.0046 | 1.001 | 6.3582 | 0.995 |
| naive | 1.6263 | 1.000 | 3.0022 | 1.000 | 6.3888 | 1.000 |
| seasonal_naive | 19.1628 | 11.783 | 19.9000 | 6.629 | 20.4877 | 3.207 |

## Where models lose to naive

- `ets` at h=1: rel MAE 1.006
- `ets` at h=5: rel MAE 1.003
- `hgb` at h=5: rel MAE 1.001
- `seasonal_naive` at h=1: rel MAE 11.783
- `seasonal_naive` at h=5: rel MAE 6.629
- `seasonal_naive` at h=20: rel MAE 3.207
