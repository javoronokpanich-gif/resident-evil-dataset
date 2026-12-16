import json
from pathlib import Path
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
REFERENCE_PATH = BASE_DIR / "data" / "reference" / "manual_metadata.csv"
RAW_SNAPSHOT_PATH = BASE_DIR / "data" / "raw" / "api_snapshot.json"
OUTPUT_PATH = BASE_DIR / "data" / "processed" / "resident_evil_games.csv"

FINAL_COLUMNS = [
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


def load_reference(path=REFERENCE_PATH):
    return pd.read_csv(path, dtype={"game_id": str, "title": str, "wikidata_qid": str})


def load_api_snapshot(path=RAW_SNAPSHOT_PATH):
    with open(path, "r", encoding="utf-8") as f:
        payload = json.load(f)
    rows = []
    for game_id, metrics in payload.get("games", {}).items():
        row = {"game_id": game_id}
        row.update(metrics)
        rows.append(row)
    return pd.DataFrame(rows)


def merge_and_clean(ref_df, api_df):
    df = ref_df.merge(api_df, on="game_id", how="left")
    df = df.drop_duplicates(subset=["game_id"], keep="first").copy()

    df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce")
    df["release_year"] = df["release_date"].dt.year.astype("Int64")
    df["release_date"] = df["release_date"].dt.strftime("%Y-%m-%d")

    df["title"] = df["title"].str.strip()
    df["category"] = df["category"].str.strip().str.lower()
    df["platforms"] = df["platforms"].fillna("").str.strip()
    df["camera_perspective"] = df["camera_perspective"].str.strip().str.lower()
    df["engine"] = df["engine"].fillna("Unknown").str.strip()
    df["protagonists"] = df["protagonists"].fillna("Unknown").str.strip()

    df["metacritic_score"] = pd.to_numeric(df["metacritic_score"], errors="coerce").round().astype("Int64")
    df["user_rating"] = pd.to_numeric(df["user_rating"], errors="coerce").round(1)
    df["ratings_count"] = pd.to_numeric(df["ratings_count"], errors="coerce").round().astype("Int64")
    df["playtime_hours"] = pd.to_numeric(df["playtime_hours"], errors="coerce").round(1)
    df["steam_app_id"] = pd.to_numeric(df["steam_app_id"], errors="coerce").astype("Int64")
    df["is_remake"] = df["is_remake"].astype(bool)

    df = df.sort_values(by=["release_date", "game_id"]).reset_index(drop=True)
    return df[FINAL_COLUMNS]


def build_dataset(output_path=OUTPUT_PATH):
    ref_df = load_reference()
    api_df = load_api_snapshot()
    clean_df = merge_and_clean(ref_df, api_df)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    clean_df.to_csv(output_path, index=False, encoding="utf-8")
    return clean_df
