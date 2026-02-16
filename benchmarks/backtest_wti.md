# Backtest report: wti

Walk-forward, expanding window, origins 2018-01-01 to 2026-11-09. `rel MAE` = model MAE / naive MAE at the same horizon (below 1.00 beats naive).

| model | h=1 MAE | h=1 rel MAE | h=5 MAE | h=5 rel MAE | h=20 MAE | h=20 rel MAE |
|---|---|---|---|---|---|---|
| ets | 1.5112 | 1.035 | 2.7745 | 1.013 | 5.7154 | 1.009 |
| hgb | 1.4807 | 1.014 | 2.7543 | 1.005 | 5.8419 | 1.031 |
| naive | 1.4602 | 1.000 | 2.7400 | 1.000 | 5.6650 | 1.000 |
| seasonal_naive | 17.4947 | 11.981 | 18.0215 | 6.577 | 18.4319 | 3.254 |

## Where models lose to naive

- `ets` at h=1: rel MAE 1.035
- `ets` at h=5: rel MAE 1.013
- `ets` at h=20: rel MAE 1.009
- `hgb` at h=1: rel MAE 1.014
- `hgb` at h=5: rel MAE 1.005
- `hgb` at h=20: rel MAE 1.031
- `seasonal_naive` at h=1: rel MAE 11.981
- `seasonal_naive` at h=5: rel MAE 6.577
- `seasonal_naive` at h=20: rel MAE 3.254
