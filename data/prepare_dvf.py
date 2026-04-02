import argparse
import io
from pathlib import Path
import pandas as pd
import requests

DVF_DEP_URL = "https://files.data.gouv.fr/geo-dvf/latest/csv/{year}/departements/{dep}.csv.gz"

REQUIRED_COLUMNS = [
    "valeur_fonciere",
    "surface_reelle_bati",
    "nombre_pieces_principales",
    "code_departement",
    "type_local",
]

KEEP_TYPES = ["Appartement", "Maison"]

OUTPUT_DIR = Path(__file__).parent
OUTPUT_FILE = OUTPUT_DIR / "dvf_clean.csv"

def download_dep(year: int, dep: str) -> pd.DataFrame:
    url = DVF_DEP_URL.format(year=year, dep=dep)
    print(f"  Téléchargement {url} ...")
    response = requests.get(url, timeout=60)
    response.raise_for_status()
    df = pd.read_csv(
        io.BytesIO(response.content),
        compression="gzip",
        sep=",",
        low_memory=False,
    )
    print(f"  → {len(df):,} lignes pour dép. {dep} ({year})")
    return df

def clean(df: pd.DataFrame) -> pd.DataFrame:
    cols = REQUIRED_COLUMNS + ["code_postal", "nom_commune"]
    available = [c for c in cols if c in df.columns]
    df = df[available].copy()

    df = df[df["type_local"].isin(KEEP_TYPES)]
    df = df.dropna(subset=REQUIRED_COLUMNS)

    df["valeur_fonciere"] = pd.to_numeric(df["valeur_fonciere"], errors="coerce")
    df["surface_reelle_bati"] = pd.to_numeric(df["surface_reelle_bati"], errors="coerce")
    df["nombre_pieces_principales"] = pd.to_numeric(
        df["nombre_pieces_principales"], errors="coerce"
    ).astype("Int64")
    df["code_departement"] = df["code_departement"].astype(str).str.zfill(2)

    df = df.dropna(subset=REQUIRED_COLUMNS)

    df = df[df["valeur_fonciere"] > 10_000]
    df = df[df["valeur_fonciere"] < 5_000_000]
    df = df[df["surface_reelle_bati"] >= 9]
    df = df[df["surface_reelle_bati"] <= 500]
    df = df[df["nombre_pieces_principales"] >= 1]
    df = df[df["nombre_pieces_principales"] <= 15]

    df = df.drop_duplicates(
        subset=["valeur_fonciere", "surface_reelle_bati", "code_departement"]
    )

    return df.reset_index(drop=True)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--years", nargs="+", type=int, default=[2023])
    parser.add_argument("--deps", type=str, default="75",
                        help="Départements séparés par des virgules (ex: 75,92,93,94)")
    args = parser.parse_args()

    deps = [d.strip().zfill(2) for d in args.deps.split(",")]

    print(f"=== Téléchargement DVF — deps={deps} années={args.years} ===\n")

    frames = []
    for year in args.years:
        for dep in deps:
            try:
                df = download_dep(year, dep)
                frames.append(df)
            except Exception as e:
                print(f"  Erreur dep {dep} / {year} : {e}")

    if not frames:
        raise RuntimeError("Aucune donnée téléchargée.")

    raw = pd.concat(frames, ignore_index=True)
    print(f"\n{len(raw):,} lignes brutes au total")

    print("\n=== Nettoyage ===")
    clean_df = clean(raw)
    print(f"{len(clean_df):,} lignes après nettoyage")
    print(clean_df["type_local"].value_counts().to_string())
    print(f"\nPrix médian    : {clean_df['valeur_fonciere'].median():,.0f} €")
    print(f"Surface médiane: {clean_df['surface_reelle_bati'].median():.0f} m²")

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(OUTPUT_FILE, index=False)
    print(f"\n✓ Sauvegardé dans {OUTPUT_FILE} ({len(clean_df):,} lignes)")


if __name__ == "__main__":
    main()