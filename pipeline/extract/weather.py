"""Open-Meteo orankenti idojaras letoltese a stage retegbe.

A stage reteg a nyershez kozeli: az API valaszat minimalisan alakitjuk
(a parhuzamos tomboket egy tablava fuzzuk), es betoltesi metaadatokkal
latjuk el. Kimenet: Parquet fajl a data/stage/weather/ alatt.
"""

from __future__ import annotations

import datetime as dt
from pathlib import Path

import pandas as pd
import requests

ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

# Ezeket az orankenti valtozokat kerjuk le (a spec szerint: homerseklet,
# csapadek, ho). A nevek az Open-Meteo API mezonevei.
HOURLY_VARIABLES = ["temperature_2m", "precipitation", "snowfall"]


def fetch_weather(
    start_date: str,
    end_date: str,
    latitude: float,
    longitude: float,
    timezone: str,
) -> pd.DataFrame:
    """Letolti az orankenti idojarast es DataFrame-kent adja vissza.

    A datumok 'YYYY-MM-DD' formatumuak. A valasz parhuzamos tombjeibol
    (time + minden valtozo) egyetlen, soronkent egy orat tartalmazo tablat
    epitunk.
    """
    response = requests.get(
        ARCHIVE_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "start_date": start_date,
            "end_date": end_date,
            "hourly": ",".join(HOURLY_VARIABLES),
            "timezone": timezone,
        },
        timeout=60,
    )
    response.raise_for_status()
    hourly = response.json()["hourly"]

    frame = pd.DataFrame(
        {"time": hourly["time"], **{v: hourly[v] for v in HOURLY_VARIABLES}})
    frame["time"] = pd.to_datetime(frame["time"])
    return frame


def extract_weather(
    start_date: str,
    end_date: str,
    latitude: float,
    longitude: float,
    timezone: str,
    stage_dir: Path,
) -> Path:
    """Letolti az idojarast es Parquet-kent a stage retegbe menti.

    Visszaadja a letrehozott fajl utvonalat.
    """
    frame = fetch_weather(start_date, end_date, latitude, longitude, timezone)

    # Betoltesi metaadatok: honnan es mikor jott az adat.
    frame["_source"] = "open-meteo-archive"
    frame["_loaded_at"] = dt.datetime.now(dt.timezone.utc)

    out_dir = Path(stage_dir) / "weather"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"weather_{start_date}_{end_date}.parquet"
    frame.to_parquet(out_path, index=False)
    return out_path
