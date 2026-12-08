from fastapi import APIRouter

from app.services import crop_service, disease_service, metrics_service, price_service, yield_service

router = APIRouter(tags=["meta"])


@router.get("/status")
def status():
    """Which models are loaded, and which generation each one is."""
    return {
        "crop": crop_service.is_available(),
        "disease": disease_service.is_available(),
        "yield": yield_service.is_available(),
        "price": price_service.is_available(),
        "versions": {
            "yield": yield_service.model_version() if yield_service.is_available() else None,
            "price": price_service.model_version() if price_service.is_available() else None,
        },
    }


@router.get("/metrics")
def metrics():
    """Evaluation results written by the training scripts. Null for any
    module that hasn't been retrained with the v2 scripts yet."""
    return metrics_service.all_metrics()


@router.get("/health")
def health():
    return {"ok": True}
