from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


from app.data_pipeline import prepare_dataset


if __name__ == "__main__":
    export_sqlite = "--sqlite" in sys.argv
    artifacts = prepare_dataset(force=True, export_sqlite=export_sqlite)
    labels = ["raw_data", "processed_data", "companies"]
    if export_sqlite:
        labels.append("database")
    for label in labels:
        path = artifacts[label]
        print(f"{label}: {path}")
