"""
Shared evaluation helpers for all four modules.

The point of this file is that every module reports its accuracy the same
way, under a protocol that is stated out loud rather than assumed. Each
train_v2 script writes a metrics.json next to its model, and the API serves
those files so the interface shows the same numbers the training run
produced — no figures typed in by hand anywhere.
"""

import json
import os
from datetime import datetime, timezone

import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score


def regression_scores(y_true, y_pred) -> dict:
    """R2, RMSE and MAE together. R2 alone hides how big the errors are in
    real units, which is what actually matters to a farmer."""
    return {
        "r2": round(float(r2_score(y_true, y_pred)), 4),
        "rmse": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 2),
        "mae": round(float(mean_absolute_error(y_true, y_pred)), 2),
    }


def write_metrics(model_dir: str, payload: dict) -> str:
    """Save metrics.json alongside the model files."""
    payload["trained_at"] = datetime.now(timezone.utc).isoformat(timespec="seconds")
    path = os.path.join(model_dir, "metrics.json")
    with open(path, "w") as f:
        json.dump(payload, f, indent=2)
    print(f"\nSaved metrics to: {path}")
    return path


def target_encode(df, keys, value_col, min_count=1):
    """
    Median of `value_col` per group, computed on TRAINING ROWS ONLY.

    This is the one feature-engineering step that needs care. A market's
    typical price level is enormously predictive, but if you compute that
    median over the whole dataset and then test on part of it, the test
    rows helped build their own feature — the score comes out flattering
    and means nothing. Computing it on the training slice only keeps the
    test set genuinely unseen.
    """
    grouped = df.groupby(keys)[value_col]
    stats = grouped.agg(["median", "count"])
    stats = stats[stats["count"] >= min_count]["median"]
    return stats.to_dict()


def lookup_encoded(row_keys, table: dict, fallback: float) -> float:
    """Look a group up in a target-encoding table, falling back when the
    combination never appeared in training (a new market, say)."""
    return float(table.get(row_keys, fallback))


def print_header(title: str) -> None:
    print("\n" + "=" * 68)
    print(title)
    print("=" * 68)
