from pydantic import BaseModel, Field


class PricePredictionRequest(BaseModel):
    state: str
    district: str
    market: str
    commodity: str
    month: int = Field(..., ge=1, le=12)
    day: int = Field(..., ge=1, le=31)
    year: int | None = Field(None, ge=2020, le=2035, description="Ignored by v1 models")


class PricePredictionResponse(BaseModel):
    modal_price: float
    typical_price: float | None = None  # what this market usually charges
    unit: str = "INR per quintal"


class PriceOptionsResponse(BaseModel):
    states: list[str]
    districts: list[str]
    markets: list[str]
    commodities: list[str]
    uses_year: bool = False
    # Present once build_price_hierarchy.py has run: state -> district -> markets,
    # and which commodities each market actually trades.
    state_district_market: dict[str, dict[str, list[str]]] | None = None
    market_commodities: dict[str, list[str]] | None = None
