from fastapi import FastAPI, HTTPException
from contextlib import asynccontextmanager
from fastapi.middleware.cors import CORSMiddleware


from schemas import (
    PropertyInput,
    EvaluationResponse,
    AnomalyResponse,
    SearchInput,
    SearchResponse,
)
from model import estimate_price, detect_anomaly, search_properties

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="PropTech API",
    description="API d'aide à la décision pour les acheteurs immobiliers",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"message": "API PropTech running"}

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/evaluate", response_model=EvaluationResponse)
def evaluate(property: PropertyInput):
    try:
        estimated_price = estimate_price(property)
        confidence_interval = (
            round(estimated_price * 0.92),
            round(estimated_price * 1.08),
        )
        return EvaluationResponse(
            estimated_price=round(estimated_price),
            confidence_interval=confidence_interval,
            price_per_sqm=round(estimated_price / property.surface_m2),
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/anomalies", response_model=AnomalyResponse)
def anomalies(property: PropertyInput):
    try:
        estimated_price = estimate_price(property)
        is_anomaly, deviation_pct, explanation = detect_anomaly(
            estimated_price, property.asking_price
        )
        return AnomalyResponse(
            is_anomaly=is_anomaly,
            deviation_pct=round(deviation_pct, 1),
            estimated_market_price=round(estimated_price),
            explanation=explanation,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/search", response_model=SearchResponse)
def search(
    city: str,
    budget_max: float,
    surface_min: float = 0,
    rooms_min: int = 1,
    property_type: str = "apartment",
):
    try:
        criteria = SearchInput(
            city=city,
            budget_max=budget_max,
            surface_min=surface_min,
            rooms_min=rooms_min,
            property_type=property_type,
        )
        results = search_properties(criteria)
        return SearchResponse(total=len(results), results=results)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))