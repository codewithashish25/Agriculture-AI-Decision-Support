r"""
Builds the State -> District -> Market map the price page needs for
cascading dropdowns.

The label encoders know every state, district and market name, but not
which belongs to which — so the interface could only offer one flat list
of 5,642 markets and let you pair a Telangana mandi with an Andaman
district. This reads the real combinations straight out of the filtered
dataset.

No retraining. It only reads four columns, in chunks, so a 4-million-row
file never lands in memory all at once.

Run from the project root (where app.py lives):

    python build_price_hierarchy.py

Or point it at the files directly:

    python build_price_hierarchy.py --data data\market_prices.csv ^
        --out models\market_price\price_hierarchy.json
"""

import argparse
import json
import os
from collections import defaultdict

import pandas as pd

CHUNK = 500_000
COLUMNS = ["State", "District", "Market", "Commodity"]
RENAMES = {"Market Name": "Market", "APMC": "Market"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=os.path.join("data", "market_prices.csv"))
    ap.add_argument("--out", default=os.path.join("models", "market_price", "price_hierarchy.json"))
    args = ap.parse_args()

    if not os.path.exists(args.data):
        raise SystemExit(
            f"Couldn't find {args.data}.\n"
            "Point --data at the filtered market price CSV you trained on."
        )

    # state -> district -> set(markets)
    hierarchy = defaultdict(lambda: defaultdict(set))
    # market -> set(commodities) actually traded there
    market_commodities = defaultdict(set)

    rows = 0
    print(f"Reading {args.data} in chunks of {CHUNK:,}...")
    for chunk in pd.read_csv(args.data, chunksize=CHUNK, low_memory=False):
        chunk.columns = [c.strip() for c in chunk.columns]
        chunk = chunk.rename(columns=RENAMES)
        missing = [c for c in COLUMNS if c not in chunk.columns]
        if missing:
            raise SystemExit(
                f"Columns missing from the CSV: {missing}\nFound: {list(chunk.columns)}"
            )

        part = chunk[COLUMNS].dropna()
        for col in COLUMNS:
            part[col] = part[col].astype(str).str.strip()

        # Unique combinations only — 4M rows collapse to a few thousand.
        for state, district, market, commodity in (
            part.drop_duplicates().itertuples(index=False, name=None)
        ):
            hierarchy[state][district].add(market)
            market_commodities[market].add(commodity)

        rows += len(chunk)
        print(f"  {rows:,} rows")

    out = {
        "states": {
            state: {d: sorted(m) for d, m in sorted(districts.items())}
            for state, districts in sorted(hierarchy.items())
        },
        "market_commodities": {m: sorted(c) for m, c in sorted(market_commodities.items())},
    }

    n_states = len(out["states"])
    n_districts = sum(len(d) for d in out["states"].values())
    n_markets = len(out["market_commodities"])

    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    with open(args.out, "w") as f:
        json.dump(out, f)

    size_kb = os.path.getsize(args.out) / 1024
    print(
        f"\n{n_states} states, {n_districts:,} districts, {n_markets:,} markets"
        f"\nWrote {args.out} ({size_kb:.0f} KB)"
    )
    print("Copy it into backend\\app\\models\\market_price\\ and restart the API.")


if __name__ == "__main__":
    main()
