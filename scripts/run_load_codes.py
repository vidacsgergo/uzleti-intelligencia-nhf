"""Futtato szkript: TTC okkod-szotar letoltese a stage-be.

Hasznalat (konteinerben):
docker compose run --rm project-shell python scripts/run_load_codes.py
"""

from __future__ import annotations

import argparse
import os

from pipeline.extract.codes import extract_codes


def main() -> None:
    parser = argparse.ArgumentParser(description="TTC okkod-szotar -> stage")
    parser.add_argument(
        "--data-dir", default=os.environ.get("DATA_DIR", "data"))
    args = parser.parse_args()

    stage_dir = os.path.join(args.data_dir, "stage")
    out_path = extract_codes(stage_dir=stage_dir)
    print(f"Kesz: {out_path}")


if __name__ == "__main__":
    main()
