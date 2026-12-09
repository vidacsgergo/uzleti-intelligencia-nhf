"""Futtato szkript: keses-predikcio tanitasa es mentese.

Hasznalat (konteinerben):
docker compose run --rm project-shell python scripts/run_train_predict.py
"""

from __future__ import annotations

import argparse
import json
import os

from pipeline.ml.predict import run_prediction


def main() -> None:
    parser = argparse.ArgumentParser(
        description="keses-predikcio -> dwh.pred_delay")
    parser.add_argument(
        "--data-dir", default=os.environ.get("DATA_DIR", "data"))
    parser.add_argument("--duckdb-path", default=os.environ.get("DUCKDB_PATH"))
    args = parser.parse_args()

    duckdb_path = args.duckdb_path or os.path.join(
        args.data_dir, "warehouse.duckdb")

    metrics = run_prediction(duckdb_path=duckdb_path)
    print(json.dumps(metrics, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
