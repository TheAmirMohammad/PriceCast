import structlog
from sqlalchemy.engine import Engine

from pricecast import registry
from pricecast.backtest import evaluate_models, render_report, summarize
from pricecast.config import Settings
from pricecast.ingest import load_series
from pricecast.models.forecasters import default_factories
from pricecast.promote import decide, pick_initial

log = structlog.get_logger()


def train_series(
    engine: Engine, series_id: str, settings: Settings, as_of: str | None = None, factories=None,
) -> dict:
    """Backtest every candidate on one window, store them all, then apply the promotion rule.

    `as_of` truncates history so a past date can be replayed without leakage.
    """
    y = load_series(engine, series_id)
    if as_of:
        y = y.loc[:as_of]
    factories = factories or default_factories(settings.horizons)
    results = evaluate_models(y, factories, settings.horizons, settings.backtest_start, settings.backtest_step)
    summary = summarize(results, settings.interval_quantiles)

    old = registry.champion(engine, series_id)
    new_ids = {}
    for kind, f in factories.items():
        model = f().fit(y)
        new_ids[kind] = registry.save(
            engine, series_id, kind, model, y.index[-1].date(), {"backtest": summary[kind]}
        )

    if old is None:
        chosen, reason = pick_initial(summary), "initial champion: best mean rel MAE"
    else:
        champ_kind = old["kind"]
        challengers = {k: v for k, v in summary.items() if k != champ_kind}
        best = min(challengers, key=lambda k: sum(m["rel_mae"] for m in challengers[k].values()))
        d = decide(summary[champ_kind], summary[best], settings.promotion_margin)
        chosen, reason = (best, d.reason) if d.promote else (champ_kind, f"kept {champ_kind}: {d.reason}")
    registry.retire_older_and_set_champion(engine, series_id, list(new_ids.values()), new_ids[chosen])
    log.info("trained", series=series_id, champion=chosen, reason=reason)
    return {
        "series": series_id, "champion": chosen, "reason": reason, "summary": summary,
        "report": render_report(series_id, summary, results), "results": results,
    }
