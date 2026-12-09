"""Central paths so every service resolves model files the same way."""
from pathlib import Path

LFS_POINTER_PREFIX = b"version https://git-lfs"


def model_file_ready(path: Path) -> bool:
    """True if the file exists and is a real model, not a Git LFS pointer.

    A clone made without Git LFS (or with large files skipped) contains small
    text stubs in place of the models. They "exist", but loading one crashes,
    so treat them the same as a missing file.
    """
    if not path.exists():
        return False
    with open(path, "rb") as f:
        return not f.read(len(LFS_POINTER_PREFIX)).startswith(LFS_POINTER_PREFIX)

APP_DIR = Path(__file__).resolve().parent
MODELS_DIR = APP_DIR / "models"

# Mirror the original repo's models/<module>/ layout
CROP_MODEL_PATH = MODELS_DIR / "crop_recommendation" / "crop_model.pkl"
CROP_ENCODER_PATH = MODELS_DIR / "crop_recommendation" / "label_encoder.pkl"

DISEASE_MODEL_PATH = MODELS_DIR / "disease" / "disease_model.h5"
DISEASE_CLASS_NAMES_PATH = MODELS_DIR / "disease" / "class_names.json"

PRICE_MODEL_DIR = MODELS_DIR / "market_price"
PRICE_MODEL_PATH = PRICE_MODEL_DIR / "price_model.pkl"
PRICE_STATE_ENCODER_PATH = PRICE_MODEL_DIR / "state_encoder.pkl"
PRICE_DISTRICT_ENCODER_PATH = PRICE_MODEL_DIR / "district_encoder.pkl"
PRICE_MARKET_ENCODER_PATH = PRICE_MODEL_DIR / "market_encoder.pkl"
PRICE_COMMODITY_ENCODER_PATH = PRICE_MODEL_DIR / "commodity_encoder.pkl"

YIELD_MODEL_DIR = MODELS_DIR / "yield_prediction"
YIELD_MODEL_PATH = YIELD_MODEL_DIR / "yield_model.pkl"
YIELD_STATE_ENCODER_PATH = YIELD_MODEL_DIR / "state_encoder.pkl"
YIELD_DISTRICT_ENCODER_PATH = YIELD_MODEL_DIR / "district_encoder.pkl"
YIELD_SEASON_ENCODER_PATH = YIELD_MODEL_DIR / "season_encoder.pkl"
YIELD_CROP_ENCODER_PATH = YIELD_MODEL_DIR / "crop_encoder.pkl"
YIELD_STATE_DISTRICT_MAP_PATH = YIELD_MODEL_DIR / "state_district_map.json"

YIELD_TRAINING_MAX_YEAR = 2015  # dataset ends here; app warns beyond it

# v2 artefacts — presence of these switches the services to the v2 feature set
YIELD_HISTORY_PATH = YIELD_MODEL_DIR / "yield_history.json"
YIELD_METRICS_PATH = YIELD_MODEL_DIR / "metrics.json"
PRICE_HISTORY_PATH = PRICE_MODEL_DIR / "price_history.json"
PRICE_METRICS_PATH = PRICE_MODEL_DIR / "metrics.json"
CROP_METRICS_PATH = MODELS_DIR / "crop_recommendation" / "metrics.json"
DISEASE_METRICS_PATH = MODELS_DIR / "disease" / "metrics.json"

# v2 model artefacts — present only after retraining with train_v2.py
PRICE_LEVELS_PATH = PRICE_MODEL_DIR / "price_levels.json"
YIELD_LEVELS_PATH = YIELD_MODEL_DIR / "yield_levels.json"

# metrics.json written by each train_v2.py run
METRICS_PATHS = {
    "crop": MODELS_DIR / "crop_recommendation" / "metrics.json",
    "disease": MODELS_DIR / "disease" / "metrics.json",
    "yield": YIELD_MODEL_DIR / "metrics.json",
    "price": PRICE_MODEL_DIR / "metrics.json",
}

# State -> District -> Market map, written by build_price_hierarchy.py.
# Present only after that script has been run.
PRICE_HIERARCHY_PATH = PRICE_MODEL_DIR / "price_hierarchy.json"
