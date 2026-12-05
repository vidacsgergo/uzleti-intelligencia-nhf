"""Smoke tesztek az idojaras-extractorhoz.

A fo teszt NEM hasznal halozatot: a letoltest egy hamis valaszra csereljuk
(monkeypatch), es csak azt ellenorizzuk, hogy a kodunk helyesen dolgozza fel.
Igy a teszt gyors es megbizhato (nem fugg az API elerhetosegetol).
"""

from __future__ import annotations

import pandas as pd

from pipeline.extract import weather


def _fake_hourly_response():
    """Ket orara eleg mintaadat, az Open-Meteo valasz szerkezeteben."""
    return pd.DataFrame(
        {
            "time": pd.to_datetime(["2024-01-01 00:00", "2024-01-01 01:00"]),
            "temperature_2m": [0.1, -0.5],
            "precipitation": [0.1, 0.0],
            "snowfall": [0.07, 0.0],
        }
    )


def test_extract_weather_writes_parquet(tmp_path, monkeypatch):
    # A halozati fetch-et kicsereljuk a hamis valaszra.
    monkeypatch.setattr(weather, "fetch_weather", lambda *a,
                        **k: _fake_hourly_response())

    out_path = weather.extract_weather(
        start_date="2024-01-01",
        end_date="2024-01-01",
        latitude=43.65,
        longitude=-79.38,
        timezone="America/Toronto",
        stage_dir=tmp_path,
    )

    assert out_path.exists()
    df = pd.read_parquet(out_path)

    # Nem ures, es megvannak a vart oszlopok.
    assert len(df) == 2
    for col in ["time", "temperature_2m", "precipitation", "snowfall", "_source", "_loaded_at"]:
        assert col in df.columns

    # A betoltesi metaadat helyes.
    assert (df["_source"] == "open-meteo-archive").all()
