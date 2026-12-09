from fastapi import APIRouter

from app.services import crop_service, disease_service, metrics_service, price_service, yield_service

router = APIRouter(tags=["meta"])


def _version(service):
    """Model generation (v1/v2), or None if the model is missing or won't load."""
    if not service.is_available():
        return None
    try:
        return service.model_version()
    except Exception:
        return None


@router.get("/status")
def status():
    """Which models are loaded, and which generation each one is.

    The home page calls this first, so it must never fail: a missing or
    broken model shows up as false here instead of crashing the request.
    """
    versions = {"yield": _version(yield_service), "price": _version(price_service)}
    return {
        "crop": crop_service.is_available(),
        "disease": disease_service.is_available(),
        "yield": versions["yield"] is not None,
        "price": versions["price"] is not None,
        "versions": versions,
    }


@router.get("/metrics")
def metrics():
    """Evaluation results written by the training scripts. Null for any
    module that hasn't been retrained with the v2 scripts yet."""
    return metrics_service.all_metrics()


@router.get("/health")
def health():
    return {"ok": True}
