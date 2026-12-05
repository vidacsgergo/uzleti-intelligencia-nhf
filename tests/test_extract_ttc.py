"""Smoke tesztek a TTC-extractorhoz (halozat nelkul).

A CKAN-hivast es a letoltest monkeypatch-eljuk: nem megyunk ki a halozatra,
csak a kivalasztasi logikat es a stage-be irast ellenorizzuk.
"""

from __future__ import annotations

import pandas as pd

from pipeline.extract import ttc


# Nehany hamis resource-leiras a CKAN package_show szerkezeteben.
FAKE_RESOURCES = [
    {"name": "ttc-bus-delay-data-readme", "format": "XLSX", "id": "r0", "url": "x"},
    {"name": "ttc-bus-delay-data-2024", "format": "XLSX", "id": "r1", "url": "x"},
    {"name": "TTC Bus Delay Data since 2025",
        "format": "XLSX", "id": "r2", "url": "x"},
    {"name": "TTC Bus Delay Data since 2025.csv",
        "format": "CSV", "id": "r3", "url": "x"},
    {"name": "Code Descriptions", "format": "CSV", "id": "r4", "url": "x"},
]


def test_find_resource_prefers_year_file():
    r = ttc.find_resource_for_year(FAKE_RESOURCES, 2024)
    assert r["id"] == "r1"  # az evenkenti 2024-es fajl


def test_find_resource_since_2025_picks_csv():
    r = ttc.find_resource_for_year(FAKE_RESOURCES, 2025)
    assert r["id"] == "r3"  # a "since 2025" CSV valtozat


def test_find_resource_skips_readme_and_codes():
    # A readme es a Code Descriptions sosem valaszthato adat-resource-kent.
    for r in FAKE_RESOURCES:
        if r["id"] in {"r0", "r4"}:
            assert not ttc._is_delay_data_resource(r)


def test_extract_ttc_writes_parquet(tmp_path, monkeypatch):
    fake_df = pd.DataFrame(
        {"Route": ["89", "LINE 2"], "Min Delay": ["10", "20"]})
    monkeypatch.setattr(ttc, "list_resources", lambda ds: FAKE_RESOURCES)
    monkeypatch.setattr(ttc, "_read_resource", lambda r: fake_df.copy())

    out_path = ttc.extract_ttc(mode="bus", year=2024, stage_dir=tmp_path)

    assert out_path.exists()
    df = pd.read_parquet(out_path)
    assert len(df) == 2
    for col in ["_source", "_mode", "_year", "_resource_id", "_loaded_at"]:
        assert col in df.columns
    assert (df["_mode"] == "bus").all()
    assert (df["_year"] == 2024).all()
