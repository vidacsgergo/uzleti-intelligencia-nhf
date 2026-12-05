"""Futtato szkript: TTC busz/villamos kesesi adat letoltese a stage-be.

Hasznalat (konteinerben):
docker compose run --rm project-shell python scripts/run_extract_ttc.py \
    --mode bus --year 2024

A stage-konyvtar a kornyezeti valtozobol jon (.env), de felulirhato.
"""

from __future__ import annotations

import argparse
import os

from pipeline.extract.ttc import extract_ttc


def main() -> None:
    parser = argparse.ArgumentParser(description="TTC kesesi adat -> stage")
    parser.add_argument("--mode", required=True,
                        choices=["bus", "streetcar"], help="kozlekedesi mod")
    parser.add_argument("--year", required=True, type=int, help="ev, pl. 2024")
    parser.add_argument(
        "--data-dir", default=os.environ.get("DATA_DIR", "data"))
    args = parser.parse_args()

    stage_dir = os.path.join(args.data_dir, "stage")

    out_path = extract_ttc(mode=args.mode, year=args.year, stage_dir=stage_dir)
    print(f"Kesz: {out_path}")


if __name__ == "__main__":
    main()
