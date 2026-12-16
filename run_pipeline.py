import sys
from src.build_dataset import build_dataset
from src.fetch_api import collect_all
from src.validate import validate_dataset

if "--fetch" in sys.argv:
    collect_all()

df = build_dataset()
errors = validate_dataset()

if errors:
    for err in errors:
        print(f"ERROR: {err}")
    sys.exit(1)

print(f"Dataset built successfully: {len(df)} rows, {len(df.columns)} columns")
print(df["category"].value_counts().to_string())
