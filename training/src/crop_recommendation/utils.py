"""
Shared helpers for the Crop Recommendation module.

Rewritten in Dec 2026: the original utils.py was lost with the old training
folder. It provides exactly what train.py imports and keeps the same model
file names and feature order the backend expects
(backend/app/services/crop_service.py).

Dataset: Kaggle "Crop Recommendation Dataset" — 2,200 rows, 22 crops,
columns N, P, K, temperature, humidity, ph, rainfall, label.
Save it as training/data/Crop_recommendation.csv.
"""

import os

import pandas as pd

FEATURE_COLUMNS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
LABEL_COLUMN = "label"

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data")
CANDIDATE_FILES = ["Crop_recommendation.csv", "crop_recommendation.csv"]

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "models", "crop_recommendation")
MODEL_PATH = os.path.join(MODEL_DIR, "crop_model.pkl")
ENCODER_PATH = os.path.join(MODEL_DIR, "label_encoder.pkl")


def load_dataset() -> pd.DataFrame:
    for name in CANDIDATE_FILES:
        path = os.path.join(DATA_DIR, name)
        if os.path.exists(path):
            break
    else:
        raise FileNotFoundError(
            f"Put the crop recommendation CSV in {os.path.abspath(DATA_DIR)} "
            f"as {CANDIDATE_FILES[0]}"
        )

    print(f"Loading: {os.path.basename(path)}")
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]

    missing = [c for c in FEATURE_COLUMNS + [LABEL_COLUMN] if c not in df.columns]
    if missing:
        raise ValueError(f"Columns missing from {path}: {missing}. Found: {list(df.columns)}")

    df[LABEL_COLUMN] = df[LABEL_COLUMN].astype(str).str.strip()
    df = df.dropna(subset=FEATURE_COLUMNS + [LABEL_COLUMN])
    return df


def ensure_model_dir():
    os.makedirs(MODEL_DIR, exist_ok=True)
