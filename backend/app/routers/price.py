from fastapi import APIRouter, HTTPException

from app.schemas.price import PriceOptionsResponse, PricePredictionRequest, PricePredictionResponse
from app.services import price_service

router = APIRouter(tags=["price"])


@router.get("/options/price", response_model=PriceOptionsResponse)
def price_options():
    if not price_service.is_available():
        raise HTTPException(status_code=503, detail="Price model isn't available on this server (see README: Models)")
    return price_service.get_options()


@router.post("/predict/price", response_model=PricePredictionResponse)
def predict_price(req: PricePredictionRequest):
    if not price_service.is_available():
        raise HTTPException(status_code=503, detail="Price model isn't available on this server (see README: Models)")
    try:
        return price_service.predict_price(**req.model_dump())
    except price_service.UnknownValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
