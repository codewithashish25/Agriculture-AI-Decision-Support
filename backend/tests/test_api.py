"""API tests.

Tests that need a trained model are skipped when that model file isn't
present (for example on GitHub Actions, where the Git LFS models are not
downloaded). Everything else always runs.

Run from backend/:   pytest -q
"""

import pytest
from fastapi.testclient import TestClient

from app.config import model_file_ready
from app.main import app
from app.services import crop_service, price_service
from app.services.disease_service import _parse_class_name

needs_crop = pytest.mark.skipif(not crop_service.is_available(), reason="crop model not downloaded")
needs_price = pytest.mark.skipif(not price_service.is_available(), reason="price model not downloaded")

GOOD_CROP_INPUT = {
    "N": 90, "P": 42, "K": 43, "temperature": 20.87,
    "humidity": 82, "ph": 6.5, "rainfall": 202.93,
}


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


# ------------------------------------------------------------ always run

def test_health(client):
    assert client.get("/health").json() == {"ok": True}


def test_status_never_crashes(client):
    # The home page calls /status first. Even with models missing it must
    # answer 200 with true/false for each module, never a 500.
    r = client.get("/status")
    assert r.status_code == 200
    body = r.json()
    for module in ("crop", "disease", "yield", "price"):
        assert isinstance(body[module], bool)


def test_metrics_lists_every_module(client):
    assert set(client.get("/metrics").json()) == {"crop", "disease", "yield", "price"}


def test_crop_rejects_invalid_input(client):
    # missing fields and a negative value are rejected before any model runs
    assert client.post("/predict/crop", json={"N": -5}).status_code == 422


def test_lfs_pointer_is_not_treated_as_a_model(tmp_path):
    pointer = tmp_path / "model.pkl"
    pointer.write_text("version https://git-lfs.github.com/spec/v1\noid sha256:abc\nsize 123\n")
    assert model_file_ready(pointer) is False
    assert model_file_ready(tmp_path / "missing.pkl") is False

    real = tmp_path / "real.pkl"
    real.write_bytes(b"\x80\x04 a real pickle")
    assert model_file_ready(real) is True


def test_disease_class_names_are_readable():
    assert _parse_class_name("Tomato___Late_blight") == ("Tomato", "Late blight")
    assert _parse_class_name("Corn_(maize)___Common_rust_") == ("Corn (maize)", "Common rust")


# --------------------------------------------- need the downloaded models

@needs_crop
def test_crop_recommends_rice_for_rice_conditions(client):
    r = client.post("/predict/crop", json=GOOD_CROP_INPUT)
    assert r.status_code == 200
    body = r.json()
    assert body["crop"] == "rice"
    assert 0 < body["confidence"] <= 100
    assert body["alternatives"][0]["crop"] == "rice"


def _a_real_market(client):
    """Pick a valid state/district/market/commodity from the options endpoint."""
    o = client.get("/options/price").json()
    state = o["states"][0]
    districts = o["state_district_market"][state]
    district = next(iter(districts))
    market = districts[district][0]
    commodity = o["market_commodities"][market][0]
    return {"state": state, "district": district, "market": market, "commodity": commodity}


@needs_price
def test_price_prediction(client):
    body = {**_a_real_market(client), "month": 3, "day": 15, "year": 2026}
    r = client.post("/predict/price", json=body)
    assert r.status_code == 200
    assert r.json()["modal_price"] > 0


@needs_price
def test_price_without_year_uses_current_year(client):
    place = _a_real_market(client)
    without = client.post("/predict/price", json={**place, "month": 3, "day": 15})
    assert without.status_code == 200
    assert without.json()["modal_price"] > 0


@needs_price
def test_price_unknown_state_gives_clear_error(client):
    body = {**_a_real_market(client), "state": "Atlantis", "month": 3, "day": 15, "year": 2026}
    r = client.post("/predict/price", json=body)
    assert r.status_code == 422
    assert "Atlantis" in r.json()["detail"]
