import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error, mean_absolute_percentage_error
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OrdinalEncoder
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler

FEATURES = [
    "surface_reelle_bati",
    "nombre_pieces_principales",
    "code_departement",
    "type_local",
]
TARGET = "valeur_fonciere"

CATEGORICAL = ["code_departement", "type_local"]
NUMERICAL = ["surface_reelle_bati", "nombre_pieces_principales"]

DEFAULT_INPUT = Path("data/dvf_clean.csv")
DEFAULT_OUTPUT = Path("model.joblib")

def build_pipeline() -> Pipeline:
    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERICAL),
            (
                "cat",
                OrdinalEncoder(handle_unknown="use_encoded_value", unknown_value=-1),
                CATEGORICAL,
            ),
        ]
    )
    model = RandomForestRegressor(
        n_estimators=100,
        max_depth=15,
        min_samples_leaf=5,
        n_jobs=-1,
        random_state=42,
    )
    return Pipeline([("preprocessor", preprocessor), ("model", model)])

def train(input_path: Path, output_path: Path) -> None:
    print(f"=== Chargement {input_path} ===")
    df = pd.read_csv(input_path, low_memory=False)
    print(f"{len(df):,} lignes")

    df = df[FEATURES + [TARGET]].dropna()
    df["code_departement"] = df["code_departement"].astype(str).str.zfill(2)
    print(f"{len(df):,} lignes après suppression des NaN")

    X = df[FEATURES]
    y = df[TARGET]

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )
    print(f"\nTrain : {len(X_train):,} | Test : {len(X_test):,}")

    print("\n=== Entraînement ===")
    pipeline = build_pipeline()
    pipeline.fit(X_train, y_train)

    print("\n=== Évaluation ===")
    y_pred = pipeline.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    mape = mean_absolute_percentage_error(y_test, y_pred) * 100
    print(f"MAE  : {mae:,.0f} €")
    print(f"MAPE : {mape:.1f} %")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(pipeline, output_path)
    print(f"\n✓ Modèle sauvegardé dans {output_path}")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", type=Path, default=DEFAULT_INPUT)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()

    train(args.input, args.output)


if __name__ == "__main__":
    main()