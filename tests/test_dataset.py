from pathlib import Path
import pandas as pd
from src.build_dataset import build_dataset
from src.validate import REQUIRED_COLUMNS, VALID_CATEGORIES, validate_dataset

DATASET_PATH = Path(__file__).resolve().parent.parent / "data" / "processed" / "resident_evil_games.csv"


def test_build_and_file_exists():
    df = build_dataset()
    assert DATASET_PATH.exists()
    assert len(df) >= 85


def test_validation_passes():
    errors = validate_dataset(DATASET_PATH)
    assert errors == []


def test_schema_and_types():
    df = pd.read_csv(DATASET_PATH)
    assert list(df.columns) == REQUIRED_COLUMNS
    assert df["game_id"].is_unique
    assert set(df["category"].unique()).issubset(VALID_CATEGORIES)
    assert df["is_remake"].dtype == bool


def test_key_titles_present():
    df = pd.read_csv(DATASET_PATH)
    ids = set(df["game_id"])
    expected = {
        "re-1996",
        "re2-remake-2019",
        "re4-2005",
        "re4-remake-2023",
        "re7-2017",
        "re-village-2021",
        "re-requiem-2026",
    }
    assert expected.issubset(ids)
