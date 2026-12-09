# Backend (FastAPI)

The API that serves the four models. Setup, models and the full endpoint list
are in the [main README](../README.md).

## Quick start (Windows, from `backend/`)

    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt
    uvicorn app.main:app --reload --port 8000

Open http://localhost:8000/docs and try `POST /predict/crop` with:

    {"N":90,"P":42,"K":43,"temperature":20.87,"humidity":82,"ph":6.5,"rainfall":202.93}

Expected: `"crop": "rice"`.

## Tests

    pip install -r requirements-dev.txt
    pytest -q

Tests that need a model are skipped if that model file isn't downloaded.
