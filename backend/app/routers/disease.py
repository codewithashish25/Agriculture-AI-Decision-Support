from fastapi import APIRouter, File, HTTPException, UploadFile

from app.schemas.disease import DiseasePredictionResponse
from app.services import disease_service

router = APIRouter(prefix="/predict", tags=["disease"])

ALLOWED = {"image/jpeg", "image/png", "image/webp"}


@router.post("/disease", response_model=DiseasePredictionResponse)
async def predict_disease(file: UploadFile = File(...), gradcam: bool = True):
    if not disease_service.is_available():
        raise HTTPException(status_code=503, detail="Disease model isn't available on this server (see README: Models)")
    if file.content_type not in ALLOWED:
        raise HTTPException(status_code=415, detail="Upload a JPEG, PNG or WebP image")
    data = await file.read()
    if len(data) > 10 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Image larger than 10 MB")
    try:
        return disease_service.predict_disease(data, with_gradcam=gradcam)
    except Exception as e:  # corrupt image, TF error, etc.
        raise HTTPException(status_code=400, detail=f"Could not process image: {e}")
