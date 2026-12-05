"""Futtato szkript: Open-Meteo idojaras letoltese a stage-be.

Hasznalat (konteinerben):
docker compose run --rm project-shell python scripts/run_extract_weather.py \
    --start 2024-01-01 --end 2024-01-31

A koordinatak, idozona es a stage-konyvtar a kornyezeti valtozokbol jonnek
(.env), de parancssori kapcsolokkal felulirhatok.
"""

from __future__ import annotations

import argparse
import os

from pipeline.extract.weather import extract_weather


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Open-Meteo idojaras -> stage")
    parser.add_argument("--start", required=True,
                        help="kezdo datum, YYYY-MM-DD")
    parser.add_argument("--end", required=True, help="zaro datum, YYYY-MM-DD")
    parser.add_argument(
        "--lat", type=float, default=float(os.environ.get("WEATHER_LATITUDE", "43.65")))
    parser.add_argument(
        "--lon", type=float, default=float(os.environ.get("WEATHER_LONGITUDE", "-79.38")))
    parser.add_argument(
        "--tz", default=os.environ.get("WEATHER_TIMEZONE", "America/Toronto"))
    parser.add_argument(
        "--data-dir", default=os.environ.get("DATA_DIR", "data"))
    args = parser.parse_args()

    stage_dir = os.path.join(args.data_dir, "stage")

    out_path = extract_weather(
        start_date=args.start,
        end_date=args.end,
        latitude=args.lat,
        longitude=args.lon,
        timezone=args.tz,
        stage_dir=stage_dir,
    )
    print(f"Kesz: {out_path}")


if __name__ == "__main__":
    main()
