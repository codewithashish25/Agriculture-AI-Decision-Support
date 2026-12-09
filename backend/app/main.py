import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import crop, disease, meta, price, yield_
from app.services import crop_service, price_service, yield_service

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
log = logging.getLogger("agri")


def warm_models():
    """Load the tabular models at startup rather than on first request.

    The yield forest is large, so without this the first person to click
    Estimate waits several seconds and assumes the app is broken. The
    disease CNN is deliberately left cold — TensorFlow's import alone is
    slow, and most sessions never touch that page.
    """
    for name, service in [
        ("crop", crop_service),
        ("yield", yield_service),
        ("price", price_service),
    ]:
        if service.is_available():
            try:
                service._load()
                log.info("%s model loaded", name)
            except Exception as e:
                log.warning("%s model failed to load: %s", name, e)
        else:
            log.warning("%s model files not found — that page will return 503", name)


@asynccontextmanager
async def lifespan(app: FastAPI):
    warm_models()
    yield


app = FastAPI(
    lifespan=lifespan,
    title="Agricultural Decision Support API",
    version="2.0.0",
    description=(
        "Four models behind one interface: crop recommendation, leaf disease "
        "detection, district yield prediction and mandi price prediction. "
        "GET /metrics returns the evaluation results each model was measured "
        "with, including the validation protocol used."
    ),
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(meta.router)
app.include_router(crop.router)
app.include_router(disease.router)
app.include_router(price.router)
app.include_router(yield_.router)


