"""
Shared helpers for the Yield Prediction module (all-India).

Reads either dataset layout without any manual editing:

  NEW  (India Agriculture Crop Production, 1997-2020)
       State, District, Crop, Year, Season, Area, Area Units,
       Production, Production Units, Yield
  OLD  (Crop Production in India, 1997-2015)
       State_Name, District_Name, Crop_Year, Season, Crop, Area, Production

Whichever it finds, it hands back the same canonical columns, so train.py
and predict.py never need to know which file is on disk.

Two things in the new file need care:

1. Year arrives as "2001-02" rather than a number. The first half is the
   sowing year, so that is what gets used.

2. There is a Production Units column, and it is not always Tonnes —
   cotton is recorded in Bales, coconut in Nuts. Yield computed across
   mixed units would be meaningless, so anything not measured in
   Tonnes per Hectare is dropped and the count is reported.
"""

import os
import glob
import pandas as pd

CATEGORICAL_COLUMNS = ["State_Name", "District_Name", "Season", "Crop"]
NUMERIC_COLUMNS = ["Crop_Year", "Area"]
FEATURE_COLUMNS = CATEGORICAL_COLUMNS + NUMERIC_COLUMNS
LABEL_COLUMN = "Yield"

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data")
SAMPLE_DATA_PATH = os.path.join(DATA_DIR, "yield_sample.csv")

# Checked in order; the first that exists wins.
CANDIDATE_FILES = [
    "India Agriculture Crop Production.csv",
    "india_agriculture_crop_production.csv",
    "crop_production_2021.csv",
    "crop_production.csv",
]

MODEL_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "models", "yield_prediction")
MODEL_PATH = os.path.join(MODEL_DIR, "yield_model.pkl")
STATE_ENCODER_PATH = os.path.join(MODEL_DIR, "state_encoder.pkl")
DISTRICT_ENCODER_PATH = os.path.join(MODEL_DIR, "district_encoder.pkl")
SEASON_ENCODER_PATH = os.path.join(MODEL_DIR, "season_encoder.pkl")
CROP_ENCODER_PATH = os.path.join(MODEL_DIR, "crop_encoder.pkl")

NEW_SCHEMA_RENAMES = {
    "State": "State_Name",
    "District": "District_Name",
    "Year": "Crop_Year",
}


def _find_data_file() -> str | None:
    for name in CANDIDATE_FILES:
        path = os.path.join(DATA_DIR, name)
        if os.path.exists(path):
            return path
    # last resort: any CSV in data/ that carries the columns we need
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "*.csv"))):
        try:
            head = pd.read_csv(path, nrows=1)
        except Exception:
            continue
        cols = {c.strip() for c in head.columns}
        if {"State", "District", "Crop", "Year"} <= cols or {"State_Name", "Crop_Year"} <= cols:
            return path
    return None


def _parse_year(series: pd.Series) -> pd.Series:
    """'2001-02' -> 2001. Plain integers pass through untouched."""
    text = series.astype(str).str.strip()
    first = text.str.split("-").str[0]
    return pd.to_numeric(first, errors="coerce")


def load_dataset() -> pd.DataFrame:
    path = _find_data_file()
    if path is None:
        print(
            "No crop production CSV found in data/.\n"
            f"Falling back to the sample file: {SAMPLE_DATA_PATH}"
        )
        path = SAMPLE_DATA_PATH

    print(f"Loading: {os.path.basename(path)}")
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]

    is_new_schema = "State" in df.columns and "State_Name" not in df.columns
    if is_new_schema:
        print("Detected the 1997-2020 layout.")
        df = df.rename(columns=NEW_SCHEMA_RENAMES)
    else:
        print("Detected the original 1997-2015 layout.")

    start_rows = len(df)

    # --- unit consistency -------------------------------------------------
    # Only Tonnes per Hectare rows can share one yield model. Cotton in
    # Bales and coconut in Nuts are on entirely different scales.
    if "Production Units" in df.columns:
        units = df["Production Units"].astype(str).str.strip().str.lower()
        keep = units.eq("tonnes")
        dropped = int((~keep).sum())
        if dropped:
            other = sorted(df.loc[~keep, "Production Units"].astype(str).str.strip().unique())
            print(
                f"Dropping {dropped:,} rows not measured in tonnes "
                f"(units present: {', '.join(other[:6])})"
            )
        df = df[keep]
    if "Area Units" in df.columns:
        area_units = df["Area Units"].astype(str).str.strip().str.lower()
        df = df[area_units.eq("hectare")]

    # --- years ------------------------------------------------------------
    df["Crop_Year"] = _parse_year(df["Crop_Year"])
    df = df.dropna(subset=["Crop_Year"])
    df["Crop_Year"] = df["Crop_Year"].astype(int)

    # --- text tidy-up -----------------------------------------------------
    # The raw files carry values like "Kharif     " with trailing spaces,
    # which would otherwise be treated as a separate category.
    for col in CATEGORICAL_COLUMNS:
        if col in df.columns:
            df[col] = df[col].astype(str).str.strip()

    # --- numbers ----------------------------------------------------------
    for col in ("Area", "Production"):
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=["Area", "Production", "State_Name"])
    df = df[(df["Area"] > 0) & (df["Production"] >= 0)].copy()

    # Recompute rather than trust the file's own Yield column, so both
    # dataset layouts are handled identically.
    df["Yield"] = df["Production"] / df["Area"]

    # Drop the extreme tails — real data-entry errors produce impossible
    # yields, and a handful of them distort the whole model.
    lower = df["Yield"].quantile(0.005)
    upper = df["Yield"].quantile(0.995)
    df = df[(df["Yield"] >= lower) & (df["Yield"] <= upper)]

    df = df.dropna(subset=FEATURE_COLUMNS + [LABEL_COLUMN])

    if len(df) == 0:
        raise ValueError("No rows left after cleaning — check the raw CSV format.")

    print(
        f"{len(df):,} rows kept of {start_rows:,}   "
        f"years {df['Crop_Year'].min()}-{df['Crop_Year'].max()}   "
        f"{df['District_Name'].nunique()} districts   {df['Crop'].nunique()} crops"
    )
    return df


def ensure_model_dir():
    os.makedirs(MODEL_DIR, exist_ok=True)
