from pydantic import BaseModel


class DiseaseCandidate(BaseModel):
    disease: str        # raw class name, e.g. "Tomato___Late_blight"
    label: str          # readable, e.g. "Tomato — Late blight"
    confidence: float


class DiseasePredictionResponse(BaseModel):
    disease: str
    crop: str
    condition: str
    confidence: float
    margin: float                       # gap to the runner-up class
    top_predictions: list[DiseaseCandidate]
    vegetation_score: float             # 0-1, share of pixels resembling plant matter
    looks_like_plant: bool
    reliable: bool                      # plant-like AND confidently separated
    warning: str | None
    gradcam_image: str | None
