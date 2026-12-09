from fastapi import APIRouter, HTTPException

from app.schemas.yield_ import YieldPredictionRequest, YieldPredictionResponse, YieldOptionsResponse
from app.services import yield_service

router = APIRouter(tags=["yield"])


@router.get("/options/yield", response_model=YieldOptionsResponse)
def yield_options():
    if not yield_service.is_available():
        raise HTTPException(status_code=503, detail="Yield model isn't available on this server (see README: Models)")
    return yield_service.get_options()


@router.post("/predict/yield", response_model=YieldPredictionResponse)
def predict_yield(req: YieldPredictionRequest):
    if not yield_service.is_available():
        raise HTTPException(status_code=503, detail="Yield model isn't available on this server (see README: Models)")
    try:
        return yield_service.predict_yield(**req.model_dump())
    except yield_service.UnknownValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
