"""
Builds training/data/market_prices.csv from raw Agmarknet daily price files.

Replaces the two original scripts (combine_market_data.py and
filter_market_data.py), which were lost with the old training folder. It
does the same job in one pass: read every raw CSV in chunks (the full
2018-2026 download is about 37 million rows, far more than fits in memory),
keep 2023 onwards and the commodities the model covers, and write one
cleaned file.

Agmarknet exports name their columns differently depending on where they
came from (data.gov.in uses "Modal_x0020_Price", others "Modal Price" or
"modal_price"), so column names are matched loosely and printed, and the
script stops with a clear message if a needed column is missing.

Run from training/:

    python prepare_market_data.py --raw data\\raw_prices

Every .csv under --raw is read, including sub-folders.
"""

import argparse
import glob
import os
import re

import pandas as pd

CHUNK = 500_000

# The 13 commodities the current model was trained on (from the deployed
# price_hierarchy.json). Matched case-insensitively.
DEFAULT_COMMODITIES = [
    "Banana", "Coconut", "Cotton", "Garlic", "Groundnut", "Maize", "Onion",
    "Potato", "Rice", "Soyabean", "Sugarcane", "Tomato", "Wheat",
]

# loose name (lowercase, letters and digits only) -> canonical column
ALIASES = {
    "state": "State", "statename": "State",
    "district": "District", "districtname": "District",
    "market": "Market", "marketname": "Market", "marketcenter": "Market", "apmc": "Market",
    "commodity": "Commodity", "commodityname": "Commodity",
    "arrivaldate": "Arrival_Date", "date": "Arrival_Date", "reportdate": "Arrival_Date",
    "pricedate": "Arrival_Date", "reporteddate": "Arrival_Date",
    "modalprice": "Modal_Price", "modalx0020price": "Modal_Price",
    "modalpricersquintal": "Modal_Price",
}
NEEDED = ["State", "District", "Market", "Commodity", "Arrival_Date", "Modal_Price"]


def canonical_columns(columns):
    mapping = {}
    for col in columns:
        key = re.sub(r"[^a-z0-9]", "", str(col).lower())
        if key in ALIASES and ALIASES[key] not in mapping.values():
            mapping[col] = ALIASES[key]
    return mapping


def parse_dates(raw: pd.Series) -> pd.Series:
    """ISO dates (2024-07-01) strictly first, then Indian day-first dates
    (01/07/2024). Parsing both with dayfirst=True would turn 2024-07-01
    into 7 January, silently corrupting the time split."""
    text = raw.str.strip().str[:10]
    dates = pd.to_datetime(text, format="%Y-%m-%d", errors="coerce")
    rest = dates.isna()
    if rest.any():
        dates[rest] = pd.to_datetime(text[rest], format="mixed", dayfirst=True, errors="coerce")
    return dates


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--raw", required=True, help="folder holding the raw Agmarknet CSVs")
    ap.add_argument("--out", default=os.path.join("data", "market_prices.csv"))
    ap.add_argument("--from-year", type=int, default=2023)
    ap.add_argument("--commodities", nargs="*", default=DEFAULT_COMMODITIES)
    args = ap.parse_args()

    files = sorted(glob.glob(os.path.join(args.raw, "**", "*.csv"), recursive=True))
    if not files:
        raise SystemExit(f"No .csv files found under {args.raw}")

    wanted = {c.strip().lower() for c in args.commodities}
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    if os.path.exists(args.out):
        os.remove(args.out)

    total_in, total_out, first = 0, 0, True
    for path in files:
        head = pd.read_csv(path, nrows=0)
        mapping = canonical_columns(head.columns)
        missing = [c for c in NEEDED if c not in mapping.values()]
        if missing:
            print(f"SKIP {os.path.basename(path)}: no column for {missing}. "
                  f"Columns are: {list(head.columns)}")
            continue
        print(f"Reading {os.path.basename(path)}")

        for chunk in pd.read_csv(path, usecols=list(mapping), chunksize=CHUNK,
                                 dtype=str, low_memory=False):
            total_in += len(chunk)
            chunk = chunk.rename(columns=mapping)[NEEDED]
            for col in ("State", "District", "Market", "Commodity"):
                chunk[col] = chunk[col].str.strip()

            chunk = chunk[chunk["Commodity"].str.lower().isin(wanted)]
            chunk = chunk.assign(Arrival_Date=parse_dates(chunk["Arrival_Date"]))
            chunk = chunk[chunk["Arrival_Date"].dt.year >= args.from_year]
            chunk["Modal_Price"] = pd.to_numeric(chunk["Modal_Price"], errors="coerce")
            chunk = chunk.dropna()
            chunk = chunk[chunk["Modal_Price"] > 0]
            if chunk.empty:
                continue

            chunk["Arrival_Date"] = chunk["Arrival_Date"].dt.strftime("%Y-%m-%d")
            chunk.to_csv(args.out, mode="a", header=first, index=False)
            first = False
            total_out += len(chunk)
        print(f"  {total_in:,} rows read so far, {total_out:,} kept")

    if total_out == 0:
        raise SystemExit("No rows kept. Check --from-year and the commodity names in the raw files.")
    print(f"\nKept {total_out:,} of {total_in:,} rows -> {args.out}")


if __name__ == "__main__":
    main()
