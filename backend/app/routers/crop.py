from fastapi import APIRouter, HTTPException

from app.schemas.crop import CropPredictionRequest, CropPredictionResponse
from app.services import crop_service

router = APIRouter(prefix="/predict", tags=["crop"])


@router.post("/crop", response_model=CropPredictionResponse)
def predict_crop(req: CropPredictionRequest):
    if not crop_service.is_available():
        raise HTTPException(status_code=503, detail="Crop model isn't available on this server (see README: Models)")
    return crop_service.predict_crop(**req.model_dump())
