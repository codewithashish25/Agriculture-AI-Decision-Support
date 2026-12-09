"""
Market price prediction.

Handles both model generations:
  v2 — trained by train_v2.py, uses Year/DayOfYear plus market price-level
       features. Detected by the presence of price_levels.json.
  v1 — the original Month/Day-only model. Still works, just less accurate.
"""
import json
from datetime import date
from functools import lru_cache

import joblib
import pandas as pd

from app.config import (
    model_file_ready,
    PRICE_MODEL_PATH,
    PRICE_STATE_ENCODER_PATH,
    PRICE_DISTRICT_ENCODER_PATH,
    PRICE_MARKET_ENCODER_PATH,
    PRICE_COMMODITY_ENCODER_PATH,
    PRICE_LEVELS_PATH,
    PRICE_HIERARCHY_PATH,
)

V1_FEATURES = ["State_enc", "District_enc", "Market_enc", "Commodity_enc", "Month", "Day"]
V2_FEATURES = [
    "State_enc", "District_enc", "Market_enc", "Commodity_enc",
    "Year", "Month", "Day", "DayOfYear",
    "Commodity_level", "Market_commodity_level",
]


class UnknownValueError(ValueError):
    pass


def is_available() -> bool:
    return all(model_file_ready(p) for p in [
        PRICE_MODEL_PATH, PRICE_STATE_ENCODER_PATH, PRICE_DISTRICT_ENCODER_PATH,
        PRICE_MARKET_ENCODER_PATH, PRICE_COMMODITY_ENCODER_PATH,
    ])


@lru_cache(maxsize=1)
def _load():
    levels = None
    if PRICE_LEVELS_PATH.exists():
        with open(PRICE_LEVELS_PATH) as f:
            levels = json.load(f)
    hierarchy = None
    if PRICE_HIERARCHY_PATH.exists():
        with open(PRICE_HIERARCHY_PATH) as f:
            hierarchy = json.load(f)
    return {
        "model": joblib.load(PRICE_MODEL_PATH),
        "state": joblib.load(PRICE_STATE_ENCODER_PATH),
        "district": joblib.load(PRICE_DISTRICT_ENCODER_PATH),
        "market": joblib.load(PRICE_MARKET_ENCODER_PATH),
        "commodity": joblib.load(PRICE_COMMODITY_ENCODER_PATH),
        "levels": levels,
        "hierarchy": hierarchy,
    }


def model_version() -> str:
    return "v2" if _load()["levels"] else "v1"


def _safe_encode(encoder, value, label):
    try:
        return int(encoder.transform([value])[0])
    except ValueError:
        raise UnknownValueError(f"'{value}' wasn't in the training data for {label}.")


def get_options() -> dict:
    """Dropdown data.

    When the hierarchy file is present the interface can cascade
    state -> district -> market, which stops a Telangana mandi being paired
    with an Andaman district. Without it, the flat encoder lists are all
    there is to offer.
    """
    enc = _load()
    hierarchy = enc["hierarchy"]

    out = {
        "states": sorted(map(str, enc["state"].classes_)),
        "districts": sorted(map(str, enc["district"].classes_)),
        "markets": sorted(map(str, enc["market"].classes_)),
        "commodities": sorted(map(str, enc["commodity"].classes_)),
        "uses_year": enc["levels"] is not None,
        "state_district_market": None,
        "market_commodities": None,
    }
    if hierarchy:
        out["states"] = sorted(hierarchy["states"].keys())
        out["state_district_market"] = hierarchy["states"]
        out["market_commodities"] = hierarchy.get("market_commodities")
    return out


def predict_price(state, district, market, commodity, month, day, year=None) -> dict:
    enc = _load()
    levels = enc["levels"]

    codes = {
        "State_enc": _safe_encode(enc["state"], state, "State"),
        "District_enc": _safe_encode(enc["district"], district, "District"),
        "Market_enc": _safe_encode(enc["market"], market, "Market"),
        "Commodity_enc": _safe_encode(enc["commodity"], commodity, "Commodity"),
    }

    if levels is None:
        row = {**codes, "Month": month, "Day": day}
        frame = pd.DataFrame([[row[c] for c in V1_FEATURES]], columns=V1_FEATURES)
    else:
        # v2 uses the year as a feature. Without one the model would be fed a
        # missing value, so default to the current year.
        year = date.today().year if year is None else year
        fallback = float(levels["global_median"])
        commodity_level = float(levels["commodity"].get(commodity, fallback))
        market_commodity_level = float(
            levels["market_commodity"].get(f"{market}||{commodity}", commodity_level)
        )
        # day-of-year from month/day, using a non-leap reference year
        doy = (pd.Timestamp(year=2023, month=month, day=min(day, 28)).day_of_year
               + (day - min(day, 28)))
        row = {
            **codes,
            "Year": year,
            "Month": month,
            "Day": day,
            "DayOfYear": doy,
            "Commodity_level": commodity_level,
            "Market_commodity_level": market_commodity_level,
        }
        frame = pd.DataFrame([[row[c] for c in V2_FEATURES]], columns=V2_FEATURES)

    price = round(float(enc["model"].predict(frame)[0]), 2)

    # A reference point that makes the prediction interpretable: what this
    # market typically charges for this commodity.
    typical = None
    if levels is not None:
        typical = round(
            float(levels["market_commodity"].get(
                f"{market}||{commodity}",
                levels["commodity"].get(commodity, levels["global_median"]),
            )), 2,
        )

    return {"modal_price": price, "typical_price": typical, "unit": "INR per quintal"}
