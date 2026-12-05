"""Smoke tesztek a raw-transzformaciohoz.

Kezzel gyartott, 'koszos' mintan ellenorizzuk a tisztitas lepeseit:
oszlopnev-egysegesites, idobelyeg-kepzes, irany-normalas, dedup, kulcs.
"""

from __future__ import annotations

import pandas as pd

from pipeline.transform import clean


def _fake_bus_stage():
    """A bus XLSX szerkezetet utanzo mini stage-tabla (ket azonos sor is)."""
    return pd.DataFrame(
        {
            "Date": ["2024-01-01 00:00:00", "2024-01-01 00:00:00", "2024-01-02 00:00:00"],
            "Route": ["89", "89", None],
            "Time": ["02:08", "02:08", "05:30"],
            "Day": ["Monday", "Monday", "Tuesday"],
            "Location": ["KEELE", "KEELE", "FINCH"],
            "Incident": ["Vision", "Vision", "General Delay"],
            "Min Delay": ["10", "10", "20"],
            "Min Gap": ["20", "20", "40"],
            "Direction": ["N", "N", "8"],  # '8' ervenytelen irany
            "Vehicle": ["7107", "7107", "8914"],
            "_mode": ["bus", "bus", "bus"],
        }
    )


def test_normalize_columns_unifies_names():
    out = clean.normalize_columns(_fake_bus_stage())
    for col in clean.CANONICAL_COLUMNS:
        assert col in out.columns
    assert "route" in out.columns and "Route" not in out.columns


def test_clean_builds_timestamp_and_dedups():
    out = clean.clean_delays(_fake_bus_stage())

    # A ket azonos sorbol egy marad -> 2 egyedi sor.
    assert len(out) == 2
    assert out["delay_key"].is_unique

    # Idobelyeg helyes (datum + ido).
    first = out.sort_values("event_ts").iloc[0]
    assert str(first["event_ts"]) == "2024-01-01 02:08:00"

    # Numerikus konverzio.
    assert out["min_delay"].dtype.kind in "if"


def test_clean_normalizes_direction_and_missing():
    out = clean.clean_delays(_fake_bus_stage())
    # A '8' irany -> Unknown; a hianyzo route -> Unknown.
    assert set(out["direction"]) <= {"N", "S", "E", "W", "Unknown"}
    assert "Unknown" in set(out["route"]) or out["route"].notna().all()
