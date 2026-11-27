import numpy as np

from ml.forecast import LAGS, compare, features, simulate_town


def test_features_only_use_past_minutes():
    rows = simulate_town(seed=5, days=1)[:200]
    x, y, base = features(rows)

    assert len(x) == len(rows) - LAGS
    # The baseline for row t is the load at t-1, never the load at t itself.
    loads = np.array([r["load_kw"] for r in rows])
    assert np.allclose(base, loads[LAGS - 1:-1])
    assert np.allclose(y, loads[LAGS:])


def test_learned_model_beats_persistence_on_an_unseen_town():
    result = compare(train_seeds=[1, 2], test_seed=99, days=1)
    assert result["model_mae_kw"] < result["persistence_mae_kw"]