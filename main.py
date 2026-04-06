from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from schemas import PropertyInput, EvaluationResponse, AnomalyResponse, SearchInput, SearchResponse
from model import estimate_price, estimate_price_with_interval, detect_anomaly, search_properties


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield


app = FastAPI(
    title="PropTech API",
    description="API d'aide à la décision pour les acheteurs immobiliers",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS is set to allow all origins so that the local HTML UI (ui/index.html
# opened directly from the filesystem) can call the API during development.
# This is intentionally permissive and NOT suitable for a production deployment
# where the API is exposed publicly. In production, replace allow_origins=["*"]
# with the exact domain(s) of the front-end.
# ⚠️ This configuration has not been reviewed by a security expert.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/evaluate", response_model=EvaluationResponse)
def evaluate(property: PropertyInput):
    try:
        return estimate_price_with_interval(property)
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