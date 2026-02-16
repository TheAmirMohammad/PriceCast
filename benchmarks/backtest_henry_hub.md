# Backtest report: henry_hub

Walk-forward, expanding window, origins 2018-01-01 to 2026-11-09. `rel MAE` = model MAE / naive MAE at the same horizon (below 1.00 beats naive).

| model | h=1 MAE | h=1 rel MAE | h=5 MAE | h=5 rel MAE | h=20 MAE | h=20 rel MAE |
|---|---|---|---|---|---|---|
| ets | 0.2484 | 1.000 | 0.5272 | 1.000 | 0.7559 | 1.000 |
| hgb | 0.2214 | 0.892 | 0.4737 | 0.898 | 0.6984 | 0.924 |
| naive | 0.2484 | 1.000 | 0.5273 | 1.000 | 0.7559 | 1.000 |
| seasonal_naive | 1.3759 | 5.539 | 1.4974 | 2.840 | 1.5690 | 2.076 |

## Where models lose to naive

- `ets` at h=1: rel MAE 1.000
- `seasonal_naive` at h=1: rel MAE 5.539
- `seasonal_naive` at h=5: rel MAE 2.840
- `seasonal_naive` at h=20: rel MAE 2.076
