"""Phase 3: learn to forecast the town's power load one minute ahead.

The model only sees the town's own readings (the same rows the dashboard uses).
It is compared against a persistence baseline: "next minute = this minute".
If the model cannot beat that baseline, we say so.

Run:  python -m ml.forecast
"""
from __future__ import annotations

import math
from typing import Sequence

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.metrics import mean_absolute_error

from backend.store import Store
from town.engine import TownEngine

LAGS = 5  # how many past minutes the model looks at


def simulate_town(seed: int, days: int = 1) -> list[dict]:
    """Run a fresh town and return its per-minute readings, oldest first."""
    store = Store(":memory:")
    engine = TownEngine(store, seed=seed)
    for _ in range(days * 1440):
        engine.step()
    return store.sector_rows("town")


def features(rows: Sequence[dict]) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Turn readings into (X, y, baseline).

    Row t uses only minutes before t, so there is no leakage from the future.
    baseline is the persistence prediction (load at t-1) for the same rows.
    """
    load = np.array([r["load_kw"] for r in rows], dtype=float)
    footfall = np.array([r["footfall"] for r in rows], dtype=float)
    congestion = np.array([r["congestion"] for r in rows], dtype=float)
    aqi = np.array([r["aqi"] for r in rows], dtype=float)
    minutes = np.array([r["minute"] for r in rows], dtype=float)

    x_rows, y, base = [], [], []
    for t in range(LAGS, len(rows)):
        hour = (minutes[t] % 1440) / 60
        x_rows.append([
            math.sin(2 * math.pi * hour / 24),
            math.cos(2 * math.pi * hour / 24),
            load[t - 1],
            load[t - 2],
            load[t - LAGS:t].mean(),
            footfall[t - 1],
            congestion[t - 1],
            aqi[t - 1],
        ])
        y.append(load[t])
        base.append(load[t - 1])
    return np.array(x_rows), np.array(y), np.array(base)


def build(seeds: Sequence[int], days: int = 1) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Stack features from several separate town runs (never mix lags across runs)."""
    parts = [features(simulate_town(seed, days)) for seed in seeds]
    return (np.vstack([p[0] for p in parts]),
            np.concatenate([p[1] for p in parts]),
            np.concatenate([p[2] for p in parts]))


def compare(train_seeds: Sequence[int], test_seed: int, days: int = 1) -> dict[str, float]:
    """Train on some towns, test on a town the model has never seen."""
    x_train, y_train, _ = build(train_seeds, days)
    x_test, y_test, base_test = features(simulate_town(test_seed, days))

    model = HistGradientBoostingRegressor(max_iter=200, learning_rate=0.1, random_state=0)
    model.fit(x_train, y_train)

    return {
        "persistence_mae_kw": mean_absolute_error(y_test, base_test),
        "model_mae_kw": mean_absolute_error(y_test, model.predict(x_test)),
        "test_minutes": float(len(y_test)),
    }


def main() -> None:
    result = compare(train_seeds=[1, 2, 3, 4, 5], test_seed=99, days=2)
    print(f"Test town: {int(result['test_minutes'])} minutes (never seen in training)")
    print(f"Persistence (next = now) MAE: {result['persistence_mae_kw']:.2f} kW")
    print(f"Learned model MAE:           {result['model_mae_kw']:.2f} kW")
    better = result["model_mae_kw"] < result["persistence_mae_kw"]
    verdict = "beats" if better else "does NOT beat"
    gain = 100 * (1 - result["model_mae_kw"] / result["persistence_mae_kw"])
    print(f"Model {verdict} persistence by {gain:.1f}%")


if __name__ == "__main__":
    main()