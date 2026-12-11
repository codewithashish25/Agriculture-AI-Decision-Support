"""Tests for the data loaders rewritten in Dec 2026 (tiny made-up data)."""

import importlib.util
import os

import pandas as pd
import pytest

HERE = os.path.dirname(__file__)
ROOT = os.path.join(HERE, "..")


def load(name, relpath):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, relpath))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


prep = load("prepare_market_data", "prepare_market_data.py")
yield_utils = load("yield_utils", os.path.join("src", "yield_prediction", "utils.py"))
price_utils = load("price_utils", os.path.join("src", "market_price", "utils.py"))


def test_iso_dates_are_not_read_day_first():
    s = pd.Series(["2026-04-12", "12/04/2026", "2024-07-01 00:00:00", "31/12/2025", "junk"])
    out = prep.parse_dates(s).dt.strftime("%Y-%m-%d").tolist()
    assert out[:4] == ["2026-04-12", "2026-04-12", "2024-07-01", "2025-12-31"]
    assert pd.isna(prep.parse_dates(s)[4])


def test_column_names_are_matched_loosely():
    cols = ["State Name", "District Name", "Market Name", "Commodity",
            "Arrival_Date", "Modal_x0020_Price", "Min_x0020_Price"]
    mapping = prep.canonical_columns(cols)
    assert set(mapping.values()) == set(prep.NEEDED)
    assert mapping["Modal_x0020_Price"] == "Modal_Price"


def test_prepare_filters_years_and_commodities(tmp_path, monkeypatch):
    raw = tmp_path / "raw"
    raw.mkdir()
    pd.DataFrame({
        "State": ["Karnataka"] * 4,
        "District": ["Mysore"] * 4,
        "Market": ["Mysore"] * 4,
        "Commodity": ["Onion", "Brinjal", "onion", "Onion"],
        "Arrival_Date": ["01/03/2024", "01/03/2024", "2025-01-05", "01/03/2022"],
        "Modal_x0020_Price": [1800, 900, 2000, 1500],
    }).to_csv(raw / "a.csv", index=False)
    out = tmp_path / "out.csv"
    monkeypatch.setattr("sys.argv", ["x", "--raw", str(raw), "--out", str(out)])
    prep.main()
    df = pd.read_csv(out)
    assert df["Arrival_Date"].tolist() == ["2024-03-01", "2025-01-05"]  # 2022 and Brinjal dropped
    assert list(df.columns) == prep.NEEDED


def test_price_loader_adds_month_and_day(tmp_path, monkeypatch):
    path = tmp_path / "market_prices.csv"
    pd.DataFrame({
        "State": ["Karnataka", "Karnataka"], "District": ["Mysore", "Mysore"],
        "Market": ["Mysore", "Mysore"], "Commodity": ["Onion", "Onion"],
        "Arrival_Date": ["2024-07-01", "2024-07-02"], "Modal_Price": [1800, 0],
    }).to_csv(path, index=False)
    monkeypatch.setattr(price_utils, "DATA_PATH", str(path))
    df = price_utils.load_dataset()
    assert len(df) == 1  # zero price dropped
    assert (df["Month"].iloc[0], df["Day"].iloc[0]) == (7, 1)


def test_yield_loader_new_layout(tmp_path, monkeypatch):
    rows = []
    for y in range(1997, 2021):
        rows.append({"State": "Punjab", "District": "LUDHIANA ", "Crop": "Rice",
                     "Year": f"{y}-{str(y + 1)[2:]}", "Season": "Kharif     ",
                     "Area": 100.0, "Area Units": "Hectare", "Production": 300.0,
                     "Production Units": "Tonnes", "Yield": 3.0})
        rows.append({**rows[-1], "Crop": "Cotton(lint)", "Production Units": "Bales"})
    pd.DataFrame(rows).to_csv(tmp_path / "India Agriculture Crop Production.csv", index=False)
    monkeypatch.setattr(yield_utils, "DATA_DIR", str(tmp_path))
    df = yield_utils.load_dataset()
    assert set(df["Crop"]) == {"Rice"}                      # Bales rows dropped
    assert df["Crop_Year"].min() == 1997 and df["Crop_Year"].max() == 2020
    assert set(df["Season"]) == {"Kharif"} and set(df["District_Name"]) == {"LUDHIANA"}
    assert df["Yield"].iloc[0] == pytest.approx(3.0)
