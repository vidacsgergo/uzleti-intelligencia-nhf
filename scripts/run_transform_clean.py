"""Futtato szkript: stage TTC fajlok -> egyseges raw tabla.

Hasznalat (kontenerben):
docker compose run --rm project-shell python scripts/run_transform_clean.py
"""

from __future__ import annotations

import argparse
import os

from pipeline.transform.clean import transform_delays


def main() -> None:
    parser = argparse.ArgumentParser(description="stage TTC -> raw delays")
    parser.add_argument(
        "--data-dir", default=os.environ.get("DATA_DIR", "data"))
    args = parser.parse_args()

    stage_dir = os.path.join(args.data_dir, "stage")
    raw_dir = os.path.join(args.data_dir, "raw")

    out_path = transform_delays(stage_dir=stage_dir, raw_dir=raw_dir)
    print(f"Kesz: {out_path}")


if __name__ == "__main__":
    main()
