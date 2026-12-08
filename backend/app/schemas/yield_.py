from pydantic import BaseModel, Field


class YieldPredictionRequest(BaseModel):
    state: str
    district: str
    season: str
    crop: str
    area: float = Field(..., gt=0, le=1_000_000, description="Cultivated area in hectares")
    # The interface no longer asks for a year: a tree cannot extrapolate past
    # the years it trained on, so asking for one implied a forecast that was
    # never being made. Kept optional for direct API use; it defaults to the
    # most recent year in the training data.
    year: int | None = Field(None, ge=1997, le=2035)


class YieldPredictionResponse(BaseModel):
    yield_tonnes_per_hectare: float
    estimated_production_tonnes: float
    typical_yield: float | None = None  # historical median for this district + crop
    reference_year: int                 # last year present in the training data


class YieldOptionsResponse(BaseModel):
    states: list[str]
    state_district_map: dict[str, list[str]]
    seasons: list[str]
    crops: list[str]
    reference_year: int
