# PropTech API

A REST API that helps property buyers make informed decisions. Given a property's characteristics, it returns a market price estimate, flags suspicious pricing, and surfaces similar listings.

---

## How it works

The project is split into two independent phases:

- **Offline** — download DVF transaction data, clean it, train a regression model, export the artifact.
- **Online** — a FastAPI server loads the trained model at startup and serves predictions.

A lightweight web UI (`ui/index.html`) sits on top of the API so non-technical users can interact with it without touching Swagger.

---

## Project structure

```
proptech_api/
├── data/
│   └── prepare_dvf.py      # Downloads and cleans DVF data
├── training/
│   └── train.py            # Trains the model and exports model.joblib
├── ui/
│   └── index.html          # Web interface (vanilla HTML/CSS/JS)
├── main.py                 # FastAPI app — route definitions
├── schemas.py              # Pydantic models for inputs and outputs
├── model.py                # Model loading and business logic
├── Dockerfile
├── .dockerignore
└── requirements.txt
```

---

## Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| `GET` | `/health` | Check the API is running |
| `POST` | `/evaluate` | Estimate the market price of a property |
| `POST` | `/anomalies` | Detect whether the asking price looks suspicious |
| `GET` | `/search` | Find properties matching a set of criteria |

Full interactive documentation is available at `/docs` once the API is running.

---

## Getting started

### Requirements

- Python 3.11+
- pip

### Install dependencies

```bash
pip install -r requirements.txt
```

---

## Step by step

### 1. Download and prepare data

Data comes from DVF (Demandes de Valeurs Foncières), published by the French tax authority on data.gouv.fr. It contains all real estate transactions in France over the past five years.

We download by department to keep memory usage reasonable — the full national file is over 1GB uncompressed.

```bash
# Paris only (fast, ~5MB)
python data/prepare_dvf.py --deps 75

# Paris and inner suburbs
python data/prepare_dvf.py --deps 75,92,93,94

# Multiple years
python data/prepare_dvf.py --deps 75,92,93,94 --years 2022 2023
```

Output: `data/dvf_clean.csv`

### 2. Train the model

```bash
python training/train.py
```

Loads `data/dvf_clean.csv`, trains a `RandomForestRegressor`, prints evaluation metrics (MAE, MAPE), and saves the pipeline.

Output: `model.joblib`

### 3. Start the API

```bash
uvicorn main:app --reload
```

The API runs at `http://localhost:8000`.
Swagger docs at `http://localhost:8000/docs`.

### 4. Open the UI

Open `ui/index.html` directly in your browser. It connects to `http://localhost:8000` by default.

---

## Docker

Make sure `model.joblib` exists before building the image.

```bash
docker build -t proptech-api .
docker run -p 8000:8000 proptech-api
```

---

## Model

A `RandomForestRegressor` trained on the following features:

| Feature | Description |
|---------|-------------|
| `surface_reelle_bati` | Floor area in m² |
| `nombre_pieces_principales` | Number of rooms |
| `code_departement` | Department code (location proxy) |
| `type_local` | Property type — Appartement or Maison |

Target variable: `valeur_fonciere` (sale price in euros).

The pipeline includes a `StandardScaler` for numerical features and an `OrdinalEncoder` for categorical ones.

---

## Known limitations

The `/search` endpoint currently returns a small set of hardcoded listings. DVF data covers past transactions, not active listings — so there is no real inventory to query. A proper implementation would pull from a live listings source (scraped or via a third-party API).