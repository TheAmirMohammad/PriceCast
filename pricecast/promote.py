"""Champion/challenger rule. One documented rule, one function, one test file."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Decision:
    promote: bool
    reason: str


def mean_rel(metrics: dict) -> float:
    vals = [m["rel_mae"] for m in metrics.values()]
    return sum(vals) / len(vals)


def decide(champion: dict, challenger: dict, margin: float) -> Decision:
    """Promote iff the challenger (a) beats naive at EVERY horizon and (b) has a mean relative
    MAE at least `margin` lower than the champion's, both measured on the same backtest window.
    """
    losing = [h for h, m in challenger.items() if m["rel_mae"] >= 1]
    if losing:
        return Decision(False, f"does not beat naive at horizons {sorted(losing)}")
    c, ch = mean_rel(champion), mean_rel(challenger)
    if ch <= (1 - margin) * c:
        return Decision(True, f"mean rel MAE {ch:.3f} <= {(1 - margin) * c:.3f} (champion {c:.3f})")
    return Decision(False, f"mean rel MAE {ch:.3f} not {margin:.0%} better than champion {c:.3f}")


def pick_initial(summary: dict) -> str:
    """No champion yet: best mean rel MAE among models that beat naive at EVERY horizon (the same
    bar a challenger must clear). If none does, naive is champion: the honest result."""
    ok = {k: v for k, v in summary.items() if k != "naive" and all(m["rel_mae"] < 1 for m in v.values())}
    return min(ok, key=lambda k: mean_rel(ok[k])) if ok else "naive"
