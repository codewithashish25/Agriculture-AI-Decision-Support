"""
Yield prediction — rebuilt training script.

Place at:  src/yield_prediction/train_v2.py
Run with:  python src/yield_prediction/train_v2.py

What changes from the original train.py:

1. TWO HONEST TESTS INSTEAD OF ONE FLATTERING ONE.
   The original split 241,000 rows at random. The same district grows the
   same crop in the same season year after year, so nearly every test row
   has a near-twin in training — the model can recall rather than
   generalise. Two harder questions are asked here instead:
     (a) a future year it has never seen  (train <= 2011, test 2012 onwards)
     (b) a district it has never seen     (grouped split by district)
   Both are reported. The random-split score is kept only for comparison.

2. HISTORICAL YIELD LEVEL AS A FEATURE. What a crop typically yields in a
   district is the strongest available signal. Computed on training rows
   only, so the held-out years never help build their own feature.
"""

import json
import os
import sys

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import GroupShuffleSplit, train_test_split
from sklearn.preprocessing import LabelEncoder
from xgboost import XGBRegressor

sys.path.insert(0, os.path.dirname(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

try:
    from .utils import load_dataset, ensure_model_dir, MODEL_DIR, LABEL_COLUMN
except ImportError:
    from utils import load_dataset, ensure_model_dir, MODEL_DIR, LABEL_COLUMN

from eval_common import print_header, regression_scores, target_encode, write_metrics

YEAR_CUTOFF = 2011

FEATURE_COLS = [
    "State_enc",
    "District_enc",
    "Season_enc",
    "Crop_enc",
    "Crop_Year",
    "Area",
    "Crop_level",
    "District_crop_level",
]


def build_model(kind: str):
    if kind == "rf":
        return RandomForestRegressor(
            n_estimators=200, max_depth=28, min_samples_leaf=2, n_jobs=-1, random_state=42
        )
    return XGBRegressor(
        n_estimators=700,
        max_depth=9,
        learning_rate=0.05,
        subsample=0.85,
        colsample_bytree=0.85,
        min_child_weight=3,
        n_jobs=-1,
        random_state=42,
        tree_method="hist",
    )


def add_levels(frame, crop_level, district_crop_level, fallback):
    frame = frame.copy()
    frame["Crop_level"] = frame["Crop"].map(crop_level).fillna(fallback)
    pair = list(zip(frame["District_Name"], frame["Crop"]))
    frame["District_crop_level"] = [district_crop_level.get(p, np.nan) for p in pair]
    frame["District_crop_level"] = frame["District_crop_level"].fillna(frame["Crop_level"])
    return frame


def evaluate(train_df, test_df, label, kinds=("rf", "xgb")):
    """Fit on train_df, score on test_df. Level features come from train_df
    only, so each protocol gets its own clean encoding."""
    fallback = float(train_df[LABEL_COLUMN].median())
    crop_level = target_encode(train_df, ["Crop"], LABEL_COLUMN)
    district_crop_level = target_encode(
        train_df, ["District_Name", "Crop"], LABEL_COLUMN, min_count=3
    )

    tr = add_levels(train_df, crop_level, district_crop_level, fallback)
    te = add_levels(test_df, crop_level, district_crop_level, fallback)

    best = None
    for kind in kinds:
        model = build_model(kind)
        model.fit(tr[FEATURE_COLS], tr[LABEL_COLUMN])
        scores = regression_scores(te[LABEL_COLUMN], model.predict(te[FEATURE_COLS]))
        name = "Random Forest" if kind == "rf" else "XGBoost"
        print(f"  {label:26s} {name:14s} {scores}")
        if best is None or scores["r2"] > best[2]["r2"]:
            best = (name, model, scores, (crop_level, district_crop_level, fallback))
    return best


def main():
    ensure_model_dir()
    df = load_dataset()

    print_header("DATA")
    print(f"Rows: {len(df):,}")
    print(f"Years: {int(df['Crop_Year'].min())} to {int(df['Crop_Year'].max())}")
    print(f"States: {df['State_Name'].nunique()}   Districts: {df['District_Name'].nunique()}")

    encoders = {}
    for col, name in [
        ("State_Name", "state"),
        ("District_Name", "district"),
        ("Season", "season"),
        ("Crop", "crop"),
    ]:
        enc = LabelEncoder()
        key = {"State_Name": "State", "District_Name": "District"}.get(col, col)
        df[f"{key}_enc"] = enc.fit_transform(df[col])
        encoders[name] = enc

    print_header("EVALUATION — three protocols, hardest first")

    # (a) unseen future years
    temporal_train = df[df["Crop_Year"] <= YEAR_CUTOFF]
    temporal_test = df[df["Crop_Year"] > YEAR_CUTOFF]
    print(f"\nTemporal: train <= {YEAR_CUTOFF} ({len(temporal_train):,}), "
          f"test > {YEAR_CUTOFF} ({len(temporal_test):,})")
    temporal_best = evaluate(temporal_train, temporal_test, "future years")

    # (b) unseen districts
    gss = GroupShuffleSplit(n_splits=1, test_size=0.2, random_state=42)
    gi, ti = next(gss.split(df, groups=df["District_Name"]))
    print(f"\nGrouped: {df.iloc[ti]['District_Name'].nunique()} districts held out entirely")
    grouped_best = evaluate(df.iloc[gi], df.iloc[ti], "unseen districts")

    # (c) the original random split, for comparison
    rtr, rte = train_test_split(df, test_size=0.2, random_state=42)
    print("\nRandom split (the original protocol):")
    random_best = evaluate(rtr, rte, "random rows", kinds=("xgb",))

    # --- ship the model trained on everything, using the temporal winner ---
    print_header("FINAL MODEL")
    kind = "rf" if temporal_best[0] == "Random Forest" else "xgb"
    fallback = float(df[LABEL_COLUMN].median())
    crop_level = target_encode(df, ["Crop"], LABEL_COLUMN)
    district_crop_level = target_encode(df, ["District_Name", "Crop"], LABEL_COLUMN, min_count=3)
    full = add_levels(df, crop_level, district_crop_level, fallback)

    final = build_model(kind)
    final.fit(full[FEATURE_COLS], full[LABEL_COLUMN])
    print(f"Refit {temporal_best[0]} on all {len(df):,} rows for deployment.")

    joblib.dump(final, os.path.join(MODEL_DIR, "yield_model.pkl"))
    for name, enc in encoders.items():
        joblib.dump(enc, os.path.join(MODEL_DIR, f"{name}_encoder.pkl"))

    state_district_map = (
        df.groupby("State_Name")["District_Name"].apply(lambda x: sorted(x.unique().tolist())).to_dict()
    )
    with open(os.path.join(MODEL_DIR, "state_district_map.json"), "w") as f:
        json.dump(state_district_map, f)
    with open(os.path.join(MODEL_DIR, "yield_levels.json"), "w") as f:
        json.dump(
            {
                # The interface reports estimates as "under conditions through
                # this year" rather than asking the user to pick one.
                "reference_year": int(df["Crop_Year"].max()),
                "global_median": fallback,
                "crop": {str(k): v for k, v in crop_level.items()},
                "district_crop": {f"{k[0]}||{k[1]}": v for k, v in district_crop_level.items()},
            },
            f,
        )

    importances = sorted(
        zip(FEATURE_COLS, final.feature_importances_), key=lambda t: t[1], reverse=True
    )
    print("\nFeature importance:")
    for name, score in importances:
        print(f"  {name:24s} {score:.3f}")

    write_metrics(
        MODEL_DIR,
        {
            "module": "yield_prediction",
            "model": temporal_best[0],
            "rows": int(len(df)),
            "unit": "tonnes per hectare",
            "protocol": {
                "name": "Temporal holdout",
                "detail": f"Trained on {int(df['Crop_Year'].min())}-{YEAR_CUTOFF}, tested on {YEAR_CUTOFF + 1}-{int(df['Crop_Year'].max())} — years the model had never seen.",
                "why": "The same district grows the same crop every year, so a random split lets the model recall rather than generalise.",
            },
            "metrics": temporal_best[2],
            "secondary": {
                "name": "Unseen districts",
                "detail": "20% of districts held out entirely, to test transfer to a new location.",
                "metrics": grouped_best[2],
            },
            "comparison": {
                "random_split_r2": random_best[2]["r2"],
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
