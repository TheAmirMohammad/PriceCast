from pricecast.promote import decide, pick_initial


def m(*rel):
    return {h: {"rel_mae": r} for h, r in zip((1, 5, 20), rel)}


def test_promotes_when_clearly_better():
    assert decide(m(0.95, 0.96, 0.97), m(0.90, 0.90, 0.90), 0.02).promote


def test_rejects_marginal_gain():
    assert not decide(m(0.95, 0.95, 0.95), m(0.94, 0.94, 0.94), 0.02).promote


def test_rejects_if_loses_to_naive_anywhere():
    d = decide(m(1.0, 1.0, 1.0), m(0.5, 0.5, 1.01), 0.02)
    assert not d.promote and "20" in d.reason


def test_initial_pick_allows_naive():
    assert pick_initial({"naive": m(1, 1, 1), "ets": m(1.1, 1.0, 1.2)}) == "naive"


def test_initial_pick_requires_beating_naive_everywhere():
    s = {"naive": m(1, 1, 1), "hgb": m(0.5, 0.5, 1.001), "ets": m(0.99, 0.99, 0.99)}
    assert pick_initial(s) == "ets"
    assert pick_initial({"naive": m(1, 1, 1), "hgb": m(0.5, 0.5, 1.001)}) == "naive"
