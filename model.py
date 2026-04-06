import os
from pathlib import Path
import joblib
import pandas as pd
from schemas import PropertyInput, SearchInput, PropertyResult

MODEL_PATH = Path(os.getenv("MODEL_PATH", "model.joblib"))

ANOMALY_THRESHOLD_PCT = 15.0

TYPE_MAP = {
    "apartment": "Appartement",
    "house": "Maison",
}

def _load_model():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"Model not found: {MODEL_PATH}\n"
        )
    return joblib.load(MODEL_PATH)


_model = _load_model()

def _to_dvf_type(property_type: str) -> str:
    return TYPE_MAP.get(property_type.lower(), "Appartement")


def estimate_price(property: PropertyInput) -> float:
    row = pd.DataFrame([{
        "surface_reelle_bati": property.surface_m2,
        "nombre_pieces_principales": property.rooms,
        "code_departement": str(property.zip_code[:2]).zfill(2),
        "type_local": _to_dvf_type(property.property_type),
    }])
    return float(_model.predict(row)[0])


def estimate_price_with_interval(property: PropertyInput) -> dict:
    price = estimate_price(property)
    return {
        "estimated_price": round(price),
        "confidence_interval": (round(price * 0.92), round(price * 1.08)),
        "price_per_sqm": round(price / property.surface_m2),
    }


def detect_anomaly(
    estimated_price: float, asking_price: float | None
) -> tuple[bool, float, str]:
    if asking_price is None:
        return False, 0.0, "No asking price provided."

    deviation_pct = ((asking_price - estimated_price) / estimated_price) * 100

    if deviation_pct > ANOMALY_THRESHOLD_PCT:
        return (
            True,
            deviation_pct,
            f"Le bien est affiché {deviation_pct:.1f}% au-dessus du prix marché estimé. Négociation recommandée.",
        )
    if deviation_pct < -ANOMALY_THRESHOLD_PCT:
        return (
            True,
            deviation_pct,
            f"Le bien est affiché {abs(deviation_pct):.1f}% en-dessous du prix marché. Vérifier l'état du bien.",
        )
    return False, deviation_pct, "Le prix demandé est cohérent avec le marché."


def search_properties(criteria: SearchInput) -> list[PropertyResult]:
    listings = [
        {"id": "1", "surface_m2": 55.0, "rooms": 2, "zip_code": "75011"},
        {"id": "2", "surface_m2": 72.0, "rooms": 3, "zip_code": "75012"},
        {"id": "3", "surface_m2": 90.0, "rooms": 4, "zip_code": "75013"},
        {"id": "4", "surface_m2": 40.0, "rooms": 1, "zip_code": "75014"},
    ]

    results = []
    for l in listings:
        if l["surface_m2"] < criteria.surface_min:
            continue
        if l["rooms"] < criteria.rooms_min:
            continue
        fake_property = PropertyInput(
            city=criteria.city,
            zip_code=l["zip_code"],
            surface_m2=l["surface_m2"],
            rooms=l["rooms"],
            property_type=criteria.property_type,
        )
        price = estimate_price(fake_property)
        if price > criteria.budget_max:
            continue
        results.append(
            PropertyResult(
                id=l["id"],
                city=criteria.city,
                zip_code=l["zip_code"],
                surface_m2=l["surface_m2"],
                rooms=l["rooms"],
                price=round(price),
                price_per_sqm=round(price / l["surface_m2"]),
                property_type=criteria.property_type,
            )
        )
    return results