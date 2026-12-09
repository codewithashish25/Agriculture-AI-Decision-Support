"""
Crop recommendation.

Returns the top matches rather than a single answer. A farmer choosing what
to sow benefits more from three viable options with their relative
confidence than from one name with no sense of how close the runner-up was.
"""
from functools import lru_cache

import joblib
import numpy as np
import pandas as pd

from app.config import model_file_ready, CROP_MODEL_PATH, CROP_ENCODER_PATH

FEATURE_COLUMNS = ["N", "P", "K", "temperature", "humidity", "ph", "rainfall"]
TOP_N = 3


def is_available() -> bool:
    return model_file_ready(CROP_MODEL_PATH) and model_file_ready(CROP_ENCODER_PATH)


@lru_cache(maxsize=1)
def _load():
    return joblib.load(CROP_MODEL_PATH), joblib.load(CROP_ENCODER_PATH)


def predict_crop(N, P, K, temperature, humidity, ph, rainfall) -> dict:
    model, encoder = _load()
    frame = pd.DataFrame(
        [[N, P, K, temperature, humidity, ph, rainfall]], columns=FEATURE_COLUMNS
    )

    # The forest was fitted on a plain array, so pass values, not named columns
    features = frame.to_numpy()
    prediction = int(model.predict(features)[0])
    crop_name = str(encoder.inverse_transform([prediction])[0])

    alternatives = []
    confidence = None
    if hasattr(model, "predict_proba"):
        proba = model.predict_proba(features)[0]
        confidence = round(float(proba[prediction]) * 100, 2)
        order = np.argsort(proba)[::-1][:TOP_N]
        alternatives = [
            {
                "crop": str(encoder.inverse_transform([int(i)])[0]),
                "confidence": round(float(proba[int(i)]) * 100, 2),
            }
            for i in order
            if proba[int(i)] > 0.001
        ]

    return {"crop": crop_name, "confidence": confidence, "alternatives": alternatives}
