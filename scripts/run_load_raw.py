"""Futtato szkript: raw Parquet-ek betoltese a DuckDB tarhazba.

Hasznalat (konteinerben):
docker compose run --rm project-shell python scripts/run_load_raw.py
"""

from __future__ import annotations

import argparse
import os

from pipeline.transform.load_raw import load_raw


def main() -> None:
    parser = argparse.ArgumentParser(description="raw Parquet -> DuckDB")
    parser.add_argument(
        "--data-dir", default=os.environ.get("DATA_DIR", "data"))
    parser.add_argument("--duckdb-path", default=os.environ.get("DUCKDB_PATH"))
    args = parser.parse_args()

    data_dir = args.data_dir
    duckdb_path = args.duckdb_path or os.path.join(
        data_dir, "warehouse.duckdb")

    load_raw(
        duckdb_path=duckdb_path,
        raw_dir=os.path.join(data_dir, "raw"),
        stage_dir=os.path.join(data_dir, "stage"),
    )
    print(f"Kesz: {duckdb_path}")


if __name__ == "__main__":
    main()
