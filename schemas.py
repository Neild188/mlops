from pydantic import BaseModel, Field
from typing import Optional, Tuple


class PropertyInput(BaseModel):
    city: str = Field(..., example="Paris")
    zip_code: str = Field(..., example="75011")
    surface_m2: float = Field(..., gt=0, example=65.0)
    rooms: int = Field(..., ge=1, example=3)
    floor: Optional[int] = Field(None, example=4)
    has_elevator: bool = Field(False)
    has_parking: bool = Field(False)
    property_type: str = Field("apartment", example="apartment")  # apartment | house
    asking_price: Optional[float] = Field(None, example=450000)

    model_config = {
        "json_schema_extra": {
            "example": {
                "city": "Paris",
                "zip_code": "75011",
                "surface_m2": 65.0,
                "rooms": 3,
                "floor": 4,
                "has_elevator": True,
                "has_parking": False,
                "property_type": "apartment",
                "asking_price": 520000,
            }
        }
    }


class EvaluationResponse(BaseModel):
    estimated_price: float
    confidence_interval: Tuple[float, float]
    price_per_sqm: float


class AnomalyResponse(BaseModel):
    is_anomaly: bool
    deviation_pct: float  # positive = overpriced, negative = underpriced
    estimated_market_price: float
    explanation: str


class SearchInput(BaseModel):
    city: str
    budget_max: float
    surface_min: float = 0
    rooms_min: int = 1
    property_type: str = "apartment"


class PropertyResult(BaseModel):
    id: str
    city: str
    zip_code: str
    surface_m2: float
    rooms: int
    price: float
    price_per_sqm: float
    property_type: str
    url: Optional[str] = None


class SearchResponse(BaseModel):
    total: int
    results: list[PropertyResult]