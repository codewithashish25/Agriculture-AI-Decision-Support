"""
Market price prediction — rebuilt training script.

Place at:  src/market_price/train_v2.py
Run with:  python src/market_price/train_v2.py

Three things change from the original train.py:

1. YEAR IS NOW A FEATURE. The original used Month and Day but not Year,
   while the data spans 2023-2026. The model literally could not tell a
   2023 price from a 2026 one and averaged across four years of drift.
   This was costing real accuracy.

2. TEMPORAL SPLIT INSTEAD OF RANDOM. Prices are a time series. A random
   split lets the model train on 12 June and test on 11 June in the same
   market, which is close to showing it the answer. Here the most recent
   90 days are held out, so the test measures what we actually claim:
   predicting a price the model has not lived through. The random-split
   score is still computed, purely so the two can be compared.

3. LOCAL PRICE LEVEL AS A FEATURE. A market's typical price for a
   commodity carries most of the signal. Those medians are computed on
   the training slice only, never the held-out days.
"""

import json
import os
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBRegressor

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

try:
    from .utils import load_dataset, ensure_model_dir, MODEL_DIR, LABEL_COLUMN
except ImportError:
    from utils import load_dataset, ensure_model_dir, MODEL_DIR, LABEL_COLUMN

from eval_common import (
    print_header,
    regression_scores,
    target_encode,
    write_metrics,
)

HOLDOUT_DAYS = 90

FEATURE_COLS = [
    "State_enc",
    "District_enc",
    "Market_enc",
    "Commodity_enc",
    "Year",
    "Month",
    "Day",
    "DayOfYear",
    "Commodity_level",
    "Market_commodity_level",
]


def main():
    ensure_model_dir()
    df = load_dataset()

    # load_dataset already parses Arrival_Date and adds Month/Day.
    df["Year"] = df["Arrival_Date"].dt.year
    df["DayOfYear"] = df["Arrival_Date"].dt.dayofyear

    print_header("DATA")
    print(f"Rows: {len(df):,}")
    print(f"Date range: {df['Arrival_Date'].min().date()} to {df['Arrival_Date'].max().date()}")
    print(f"Commodities: {df['Commodity'].nunique()}   Markets: {df['Market'].nunique()}")

    # --- encoders fit on the full set so the app can offer every real name ---
    encoders = {}
    for col, name in [
        ("State", "state"),
        ("District", "district"),
        ("Market", "market"),
        ("Commodity", "commodity"),
    ]:
        enc = LabelEncoder()
        df[f"{col}_enc"] = enc.fit_transform(df[col])
        encoders[name] = enc

    # --- temporal split: hold out the most recent HOLDOUT_DAYS ---
    cutoff = df["Arrival_Date"].max() - pd.Timedelta(days=HOLDOUT_DAYS)
    train_df = df[df["Arrival_Date"] <= cutoff].copy()
    test_df = df[df["Arrival_Date"] > cutoff].copy()

    print_header("SPLIT")
    print(f"Cutoff date: {cutoff.date()}")
    print(f"Train: {len(train_df):,} rows (up to {cutoff.date()})")
    print(f"Test:  {len(test_df):,} rows (the {HOLDOUT_DAYS} days after)")

    if len(test_df) < 1000:
        raise ValueError(
            "The holdout window caught almost no rows — check the date parsing "
            "in utils.load_dataset() before trusting anything below."
        )

    # --- price-level features, computed on TRAIN ONLY ---
    global_median = float(train_df[LABEL_COLUMN].median())
    commodity_level = target_encode(train_df, ["Commodity"], LABEL_COLUMN)
    market_commodity_level = target_encode(
        train_df, ["Market", "Commodity"], LABEL_COLUMN, min_count=5
    )

    def add_levels(frame: pd.DataFrame) -> pd.DataFrame:
        frame["Commodity_level"] = (
            frame["Commodity"].map(commodity_level).fillna(global_median)
        )
        pair = list(zip(frame["Market"], frame["Commodity"]))
        frame["Market_commodity_level"] = [
            market_commodity_level.get(p, np.nan) for p in pair
        ]
        # unseen market+commodity pairs fall back to the commodity's own level
        frame["Market_commodity_level"] = frame["Market_commodity_level"].fillna(
            frame["Commodity_level"]
        )
        return frame

    train_df = add_levels(train_df)
    test_df = add_levels(test_df)

    X_train, y_train = train_df[FEATURE_COLS], train_df[LABEL_COLUMN]
    X_test, y_test = test_df[FEATURE_COLS], test_df[LABEL_COLUMN]

    # --- train both, pick the better one on the honest split ---
    print_header("TRAINING")
    results = {}

    print("Random Forest...")
    rf = RandomForestRegressor(
        n_estimators=150, max_depth=24, min_samples_leaf=3, n_jobs=-1, random_state=42
    )
    rf.fit(X_train, y_train)
    results["Random Forest"] = (rf, regression_scores(y_test, rf.predict(X_test)))
    print(f"  {results['Random Forest'][1]}")

    print("XGBoost...")
    xgb = XGBRegressor(
        n_estimators=600,
        max_depth=10,
        learning_rate=0.06,
        subsample=0.8,
        colsample_bytree=0.8,
        min_child_weight=5,
        n_jobs=-1,
        random_state=42,
        tree_method="hist",
    )
    xgb.fit(X_train, y_train)
    results["XGBoost"] = (xgb, regression_scores(y_test, xgb.predict(X_test)))
    print(f"  {results['XGBoost'][1]}")

    best_name = max(results, key=lambda k: results[k][1]["r2"])
    best_model, best_scores = results[best_name]

    # --- the old protocol, for comparison only ---
    Xr_tr, Xr_te, yr_tr, yr_te = train_test_split(
        df.assign(**{"Commodity_level": global_median, "Market_commodity_level": global_median})[FEATURE_COLS],
        df[LABEL_COLUMN],
        test_size=0.2,
        random_state=42,
    )
    naive = XGBRegressor(
        n_estimators=200, max_depth=8, learning_rate=0.1, n_jobs=-1,
        random_state=42, tree_method="hist",
    )
    naive.fit(Xr_tr, yr_tr)
    random_split_r2 = regression_scores(yr_te, naive.predict(Xr_te))["r2"]

    print_header("RESULT")
    print(f"Best model: {best_name}")
    print(f"Temporal holdout (honest):  R2 {best_scores['r2']}  RMSE Rs.{best_scores['rmse']}")
    print(f"Random split (old method):  R2 {random_split_r2}")
    print(
        "\nIf the random-split number is much higher, that gap is the point:\n"
        "it is what a time series flatters itself into claiming when the\n"
        "split ignores time."
    )

    importances = sorted(
        zip(FEATURE_COLS, best_model.feature_importances_),
        key=lambda t: t[1],
        reverse=True,
    )
    print("\nFeature importance:")
    for name, score in importances:
        print(f"  {name:26s} {score:.3f}")

    # --- save ---
    joblib.dump(best_model, os.path.join(MODEL_DIR, "price_model.pkl"))
    for name, enc in encoders.items():
        joblib.dump(enc, os.path.join(MODEL_DIR, f"{name}_encoder.pkl"))
    with open(os.path.join(MODEL_DIR, "price_levels.json"), "w") as f:
        json.dump(
            {
                "global_median": global_median,
                "commodity": {str(k): v for k, v in commodity_level.items()},
                "market_commodity": {
                    f"{k[0]}||{k[1]}": v for k, v in market_commodity_level.items()
                },
            },
            f,
        )

    write_metrics(
        MODEL_DIR,
        {
            "module": "market_price",
            "model": best_name,
            "rows": int(len(df)),
            "unit": "INR per quintal",
            "protocol": {
                "name": "Temporal holdout",
                "detail": f"Trained on everything up to {cutoff.date()}, tested on the following {HOLDOUT_DAYS} days.",
                "why": "Prices are a time series, so the test set has to lie in the future of the training set.",
            },
            "metrics": best_scores,
            "comparison": {
                "random_split_r2": random_split_r2,
                "note": "Same data under a random split — the protocol the first version used.",
            },
            "features": FEATURE_COLS,
            "feature_importance": [
                {"feature": n, "importance": round(float(s), 4)} for n, s in importances
            ],
        },
    )


if __name__ == "__main__":
    main()
