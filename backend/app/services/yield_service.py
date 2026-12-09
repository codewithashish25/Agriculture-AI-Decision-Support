"""
Yield prediction.

Handles both model generations:
  v2 — trained by train_v2.py, adds historical yield-level features.
       Detected by the presence of yield_levels.json.
  v1 — the original six-feature model.
"""
import json
from functools import lru_cache

import joblib
import pandas as pd

from app.config import (
    model_file_ready,
    YIELD_MODEL_PATH,
    YIELD_STATE_ENCODER_PATH,
    YIELD_DISTRICT_ENCODER_PATH,
    YIELD_SEASON_ENCODER_PATH,
    YIELD_CROP_ENCODER_PATH,
    YIELD_STATE_DISTRICT_MAP_PATH,
    YIELD_LEVELS_PATH,
    YIELD_TRAINING_MAX_YEAR,
)

V1_FEATURES = ["State_enc", "District_enc", "Season_enc", "Crop_enc", "Crop_Year", "Area"]
V2_FEATURES = V1_FEATURES + ["Crop_level", "District_crop_level"]


class UnknownValueError(ValueError):
    pass


def is_available() -> bool:
    return all(model_file_ready(p) for p in [
        YIELD_MODEL_PATH, YIELD_STATE_ENCODER_PATH, YIELD_DISTRICT_ENCODER_PATH,
        YIELD_SEASON_ENCODER_PATH, YIELD_CROP_ENCODER_PATH, YIELD_STATE_DISTRICT_MAP_PATH,
    ])


@lru_cache(maxsize=1)
def _load():
    with open(YIELD_STATE_DISTRICT_MAP_PATH) as f:
        state_district_map = json.load(f)
    levels = None
    if YIELD_LEVELS_PATH.exists():
        with open(YIELD_LEVELS_PATH) as f:
            levels = json.load(f)
    return {
        "model": joblib.load(YIELD_MODEL_PATH),
        "state": joblib.load(YIELD_STATE_ENCODER_PATH),
        "district": joblib.load(YIELD_DISTRICT_ENCODER_PATH),
        "season": joblib.load(YIELD_SEASON_ENCODER_PATH),
        "crop": joblib.load(YIELD_CROP_ENCODER_PATH),
        "map": state_district_map,
        "levels": levels,
    }


def model_version() -> str:
    """v2 once the model has been retrained with the level features."""
    return "v2" if _load()["levels"] else "v1"


def _safe_encode(encoder, value, label):
    try:
        return int(encoder.transform([value])[0])
    except ValueError:
        raise UnknownValueError(f"'{value}' wasn't in the training data for {label}.")


def reference_year() -> int:
    """The most recent year in the training data. The model still takes a
    year as a feature, but the interface no longer asks for one — a tree
    cannot extrapolate past the years it saw, so requesting 2030 returned
    the identical figure as 2015 and implied a forecast that was never
    being made. Every estimate is now explicitly 'under conditions through
    <reference_year>'."""
    levels = _load()["levels"]
    if levels and "reference_year" in levels:
        return int(levels["reference_year"])
    return YIELD_TRAINING_MAX_YEAR


def get_options() -> dict:
    enc = _load()
    return {
        "states": sorted(enc["map"].keys()),
        "state_district_map": enc["map"],
        "seasons": sorted(map(str, enc["season"].classes_)),
        "crops": sorted(map(str, enc["crop"].classes_)),
        "reference_year": reference_year(),
    }


def predict_yield(state, district, season, crop, area, year=None) -> dict:
    enc = _load()
    ref = reference_year()
    year = ref if year is None else year
    levels = enc["levels"]

    row = {
        "State_enc": _safe_encode(enc["state"], state, "State"),
        "District_enc": _safe_encode(enc["district"], district, "District"),
        "Season_enc": _safe_encode(enc["season"], season, "Season"),
        "Crop_enc": _safe_encode(enc["crop"], crop, "Crop"),
        "Crop_Year": year,
        "Area": area,
    }

    if levels is None:
        cols = V1_FEATURES
    else:
        fallback = float(levels["global_median"])
        crop_level = float(levels["crop"].get(crop, fallback))
        row["Crop_level"] = crop_level
        row["District_crop_level"] = float(
            levels["district_crop"].get(f"{district}||{crop}", crop_level)
        )
        cols = V2_FEATURES

    frame = pd.DataFrame([[row[c] for c in cols]], columns=cols)
    y = float(enc["model"].predict(frame)[0])

    typical = None
    if levels is not None:
        typical = round(row["District_crop_level"], 2)

    # Round the yield first, then scale. Computing production from the
    # unrounded value makes the displayed arithmetic fail to check out —
    # 4.25 t/ha over 500 ha showing as 2,124.01 rather than 2,125.
    y_rounded = round(y, 2)

    return {
        "yield_tonnes_per_hectare": y_rounded,
        "estimated_production_tonnes": round(y_rounded * area, 2),
        "typical_yield": typical,
        "reference_year": ref,
    }
