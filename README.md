# PropTech API

> A decision-support tool for property buyers in France. Given a property's characteristics, it estimates its market value, flags suspicious pricing, and surfaces similar listings.
>
> **Authors:** Sacha Boublil, Neil Dinia

---

## What problem does this solve?

When buying a property in France, buyers often lack a quick, independent way to assess whether an asking price is reasonable. Agencies have access to transaction history and market data, buyers generally don't.

This project exposes that same data (DVF, published by the French tax authority) through a simple API and web interface, giving buyers a baseline estimate and a clear signal when a price looks off.

**Target user:** someone actively looking to buy a property (primary residence or investment) who wants a sanity check before making an offer.

---

## What it does

### Evaluate a property (`POST /evaluate`)

The user inputs surface area, number of rooms, zip code, and property type. The API returns:
- A market price estimate in euros
- A price per m²
- A confidence interval (±8% around the estimate: see limitations)

A price is considered suspicious if it deviates from the model estimate by more than 15%. For example, a 65m² apartment in Paris 11th estimated at 580,000€ with an asking price of 720,000€ would be flagged as overpriced by ~24%.

### Detect anomalies (`POST /anomalies`)

Same inputs, plus the actual asking price. Returns a boolean flag, the deviation percentage, and a plain-language explanation. Both directions are covered: overpriced and underpriced (the latter can signal hidden issues with the property).

### Search listings (`GET /search`)

Filter by city, budget, minimum surface, number of rooms, and property type. Returns matching properties with their estimated market value.

> **Note:** the search endpoint currently returns hardcoded stub listings. See limitations below.

---

## Model

We use a `RandomForestRegressor` (scikit-learn) trained on DVF transaction data.

**Why Random Forest?** It handles non-linear relationships between features (e.g. surface and price don't scale linearly) and is robust to the outliers that remain after cleaning. We didn't run a systematic model selection, in the context of this project, it was a reasonable starting point that gave interpretable results quickly.

**Features used:**

| Feature | Description |
|---------|-------------|
| `surface_reelle_bati` | Floor area in m² |
| `nombre_pieces_principales` | Number of rooms |
| `code_departement` | Department code (coarse location proxy) |
| `type_local` | Appartement or Maison |

**Target:** `valeur_fonciere`: the declared sale price in euros.

**Metrics on test set (Paris, 2023, ~20k transactions):**

| Metric | Value |
|--------|-------|
| MAE | 147,070 € |
| MAPE | 32.6% |

A 32% MAPE sounds high, but is expected given the features available. The model has no access to precise location (street, arrondissement), floor, condition, or exposure, all of which drive significant price variation in Paris. The estimate is a market baseline, not a precise appraisal.

---

## Data pipeline

Data comes from **DVF (Demandes de Valeurs Foncières)**, published by the French tax authority (DGFiP) at [data.gouv.fr](https://explore.data.gouv.fr/fr/immobilier). It covers all real estate transactions in France over the past five years.

We download by department to avoid loading the full national file (~1GB uncompressed) into memory. Cleaning steps include:

- Keeping only Appartement and Maison transaction types
- Filtering price per m² between 500€ and 25,000€ (removes caves, parking spots, data entry errors)
- Capping surface at 300m²
- Removing the top and bottom 2% of prices

---

## Running the project

### Requirements

- Python 3.11+

### Install

```bash
pip install -r requirements.txt
```

### 1. Download and prepare data

```bash
# Paris only
python data/prepare_dvf.py --deps 75

# Paris and inner suburbs
python data/prepare_dvf.py --deps 75,92,93,94
```

### 2. Train the model

```bash
python training/train.py
```

### 3. Start the API

```bash
uvicorn main:app --reload
```

API runs at `http://localhost:8000`. Interactive docs at `http://localhost:8000/docs`.

### 4. Open the UI

Open `ui/index.html` directly in your browser.

---

## Docker

```bash
# model.joblib must exist before building
python training/train.py

docker build -t proptech-api .
docker run -p 8000:8000 proptech-api
```

---

## Known limitations

**Model accuracy.** With a MAPE of 32%, the estimate is a rough market baseline. It should not be used as a precise valuation. The main missing features are fine-grained location (arrondissement, street), property condition, floor, and exposure.

**Confidence interval.** The ±8% band around the estimate is a heuristic, not a statistically derived interval. A proper implementation would use quantile regression or bootstrapped prediction intervals.

**Search endpoint.** The `/search` endpoint returns hardcoded stub listings. DVF covers past transactions, not active listings: there is no real inventory to query from this dataset. A production implementation would require scraping active listings or integrating a third-party API.

**Model artifact in the repository.** `model.joblib` is committed to the git repository for convenience in the context of this assignment. This is not acceptable in a professional project: binary files bloat the repository history permanently and cannot truly be deleted from git. In production, serialized models should be stored in a dedicated artifact registry (S3 bucket, MLflow, HuggingFace Hub, etc.) and referenced by version, not committed to source control.

**CORS configuration.** CORS is currently set to `allow_origins=["*"]` to allow the local HTML file to call the API during development. This is intentionally permissive and has not been reviewed by a security expert. It must be locked down before any public-facing deployment.

**Generated code.** The web UI (`ui/index.html`) was generated with AI assistance and reviewed manually. The authors are not frontend experts, this file should be reviewed before any production use.

---

## For maintainers

If you update the model (new data, new features, new hyperparameters), here are the things to be careful about:

**Data compatibility.** The model pipeline includes an `OrdinalEncoder` fitted on the training data. If a new `code_departement` or `type_local` value appears at inference time that wasn't seen during training, it will be encoded as `-1` (unknown). This is handled gracefully but will degrade accuracy for those inputs. If you retrain on new departments, check that the API inputs are consistent.

**Schema compatibility.** The `PropertyInput` schema defines what the API accepts. If you add or remove features from the model, update the schema and the `estimate_price` function in `model.py` accordingly. A mismatch between the schema and the model's expected features will cause a runtime error.

**Validating a new model version before deploying.** At minimum, run the API locally with the new `model.joblib` and manually test a few known cases (e.g. a 65m² apartment in Paris should return somewhere between 400k and 800k€). A more robust approach would be to maintain a small set of fixed test cases with expected price ranges and run them automatically, similar to what CESAR's acceptance tests do.

**No experiment tracking.** We don't currently log training runs. If you retrain often, consider adding a simple CSV log (timestamp, data used, MAE, MAPE) so you can compare versions over time. MLflow would be the natural next step.