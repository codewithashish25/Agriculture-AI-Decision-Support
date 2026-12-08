# Backend — FastAPI

## Setup (Windows, from `backend/`)
    python -m venv .venv
    .venv\Scripts\activate
    pip install -r requirements.txt

## Copy your trained models
    models\crop_recommendation\crop_model.pkl   -> app\models\crop_recommendation\crop_model.pkl
    models\crop_recommendation\label_encoder.pkl -> app\models\crop_recommendation\label_encoder.pkl

    models\disease\disease_model.h5   -> app\models\disease\disease_model.h5
    models\disease\class_names.json   -> app\models\disease\class_names.json

    models\market_price\*.pkl              -> app\models\market_price\

    models\yield_prediction\*.pkl + state_district_map.json -> app\models\yield_prediction\

## Run
    uvicorn app.main:app --reload --port 8000

Open http://localhost:8000/docs and try POST /predict/crop with:
    {"N":90,"P":42,"K":43,"temperature":20.87,"humidity":82,"ph":6.5,"rainfall":202.93}
Expected: {"crop": "rice", "confidence": ...}
