# ADR-0005: Empirical prediction intervals from walk-forward residuals

Status: accepted

## Context
Every forecast must carry an interval; parametric intervals assume Gaussian errors that daily commodity returns do not have.

## Decision
Interval = point * exp(q10), point * exp(q90) where q are quantiles of log(actual/pred) from the champion's walk-forward backtest at that horizon. Nominal 80 percent.

## Consequences
Coverage is only as good as the stationarity of past errors; monitoring tracks realised coverage. Not conformal-adaptive.
