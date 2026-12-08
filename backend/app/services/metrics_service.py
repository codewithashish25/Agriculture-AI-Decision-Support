"""
Serves the metrics.json files written by each training run.

The interface never hard-codes an accuracy figure. Every number shown to a
user came out of a training script and can be traced back to the protocol
that produced it — which is the only way a claimed score means anything.
"""
import json

from app.config import METRICS_PATHS


def all_metrics() -> dict:
    out = {}
    for key, path in METRICS_PATHS.items():
        if path.exists():
            try:
                with open(path) as f:
                    out[key] = json.load(f)
            except (json.JSONDecodeError, OSError):
                out[key] = None
        else:
            out[key] = None
    return out
