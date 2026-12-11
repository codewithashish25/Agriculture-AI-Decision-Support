"""
Shared helpers for the Market Price module.

Rewritten in Dec 2026: the original utils.py was lost with the old training
folder. It provides exactly what train.py imports. train.py expects
load_dataset() to return State, District, Market, Commodity, a parsed
Arrival_Date, Month and Day, plus the label column.

Input: training/data/market_prices.csv, written by prepare_market_data.py
(which filters the raw Agmarknet files to 2023 onwards and the traded
commodities, in chunks).
"""

import os

import pandas as pd

CATEGORICAL_COLUMNS = ["State", "District", "Market", "Commodity"]
LABEL_COLUMN = "Modal_Price"  # INR per quintal

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data")
DATA_PATH = os.path.join(DATA_DIR, "market_prices.csv")

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "models", "market_price")


def load_dataset() -> pd.DataFrame:
    if not os.path.exists(DATA_PATH):
        raise FileNotFoundError(
            f"{os.path.abspath(DATA_PATH)} not found. Run prepare_market_data.py first."
        )

    print(f"Loading: {os.path.basename(DATA_PATH)}")
    df = pd.read_csv(
        DATA_PATH,
        usecols=CATEGORICAL_COLUMNS + ["Arrival_Date", LABEL_COLUMN],
        dtype={c: "string" for c in CATEGORICAL_COLUMNS},
    )
    for col in CATEGORICAL_COLUMNS:
        df[col] = df[col].str.strip()

    # prepare_market_data.py writes ISO dates (YYYY-MM-DD).
    df["Arrival_Date"] = pd.to_datetime(df["Arrival_Date"], format="%Y-%m-%d", errors="coerce")
    df[LABEL_COLUMN] = pd.to_numeric(df[LABEL_COLUMN], errors="coerce")
    df = df.dropna(subset=CATEGORICAL_COLUMNS + ["Arrival_Date", LABEL_COLUMN])
    df = df[df[LABEL_COLUMN] > 0].copy()

    df["Month"] = df["Arrival_Date"].dt.month
    df["Day"] = df["Arrival_Date"].dt.day

    print(f"{len(df):,} rows   {df['Arrival_Date'].min().date()} to {df['Arrival_Date'].max().date()}")
    return df


def ensure_model_dir():
    os.makedirs(MODEL_DIR, exist_ok=True)
