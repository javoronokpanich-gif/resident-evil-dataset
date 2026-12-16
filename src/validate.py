from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATASET_PATH = BASE_DIR / "data" / "processed" / "resident_evil_games.csv"

REQUIRED_COLUMNS = [
    "game_id",
    "title",
    "category",
    "release_date",
    "release_year",
    "platforms",
    "camera_perspective",
    "engine",
    "protagonists",
    "metacritic_score",
    "user_rating",
    "ratings_count",
    "playtime_hours",
    "is_remake",
    "steam_app_id",
    "wikidata_qid",
]

VALID_CATEGORIES = {
    "mainline",
    "remake",
    "remaster",
    "spin-off",
    "dlc",
    "vr",
    "port",
    "collection",
}

VALID_CAMERAS = {
    "fixed_camera",
    "over_the_shoulder",
    "first_person",
    "first_or_third_person",
    "light_gun",
    "top_down",
    "strategy",
}


def validate_dataset(path=DEFAULT_DATASET_PATH):
    df = pd.read_csv(path)
    errors = []

    missing_cols = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing_cols:
        errors.append(f"Missing columns: {missing_cols}")

    if df.empty:
        errors.append("Dataset is empty")

    if df["game_id"].duplicated().any():
        dups = df.loc[df["game_id"].duplicated(), "game_id"].tolist()
        errors.append(f"Duplicate game_id values: {dups}")

    for col in ["game_id", "title", "category", "release_date", "release_year", "platforms"]:
        if df[col].isna().any():
            errors.append(f"Null values found in required column: {col}")

    bad_categories = set(df["category"].dropna().unique()) - VALID_CATEGORIES
    if bad_categories:
        errors.append(f"Unexpected categories: {bad_categories}")

    bad_cameras = set(df["camera_perspective"].dropna().unique()) - VALID_CAMERAS
    if bad_cameras:
        errors.append(f"Unexpected camera_perspective values: {bad_cameras}")

    years = df["release_year"].dropna()
    if ((years < 1996) | (years > 2027)).any():
        errors.append("release_year out of expected range [1996, 2027]")

    mc = df["metacritic_score"].dropna()
    if ((mc < 0) | (mc > 100)).any():
        errors.append("metacritic_score out of range [0, 100]")

    ur = df["user_rating"].dropna()
    if ((ur < 0) | (ur > 10)).any():
        errors.append("user_rating out of range [0, 10]")

    rc = df["ratings_count"].dropna()
    if (rc < 0).any():
        errors.append("Negative ratings_count found")

    pt = df["playtime_hours"].dropna()
    if (pt <= 0).any():
        errors.append("Non-positive playtime_hours found")

    return errors
