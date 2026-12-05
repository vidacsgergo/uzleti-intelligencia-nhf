"""Raw reteg: a stage TTC fajlok egysegesitese es tisztitasa.

A kulonbozo forrasok (bus/streetcar, regi XLSX / uj CSV) oszlopnevei es
tipusai elternek. Itt egyetlen egyseges, tiszta tablava gyurjuk oket:
oszlopnev-egysegesites, tipuskonverzio, hianykezeles, dedup, kulcskepzes.
Kimenet: data/raw/delays.parquet.
"""

from __future__ import annotations

import hashlib
from pathlib import Path

import pandas as pd

# Forrasoszlop -> egyseges nev. A ket korszak/mod eltero neveit itt fogjuk ossze.
COLUMN_MAP = {
    "Route": "route",
    "Line": "route",
    "Location": "location",
    "Station": "location",
    "Incident": "cause_raw",   # regi XLSX: gyakran leiras-szoveg
    "Code": "cause_raw",       # uj CSV: okkod
    "Direction": "direction",
    "Bound": "direction",
    "Day": "day_of_week",
    "Min Delay": "min_delay",
    "Min Gap": "min_gap",
    "Vehicle": "vehicle",
    "Date": "_date_raw",
    "Time": "_time_raw",
}

# Az egyseges (nem-metaadat) oszlopok, amiket minden forrasnak tartalmaznia kell.
CANONICAL_COLUMNS = [
    "route", "location", "cause_raw", "direction",
    "day_of_week", "min_delay", "min_gap", "vehicle",
    "_date_raw", "_time_raw",
]

VALID_BOUNDS = {"N", "S", "E", "W"}


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Atnevezi az oszlopokat egyseges nevekre; a hianyzokat NaN-kent potolja."""
    renamed = df.rename(columns=COLUMN_MAP)
    for col in CANONICAL_COLUMNS:
        if col not in renamed.columns:
            renamed[col] = pd.NA
    # Megtartjuk az egyseges oszlopokat + a betoltesi metaadatokat.
    # A forrasfuggo technikai mezoket (pl. _id a datastore-bol) eldobjuk.
    drop_meta = {"_id"}
    meta = [
        c for c in renamed.columns
        if c.startswith("_") and c not in CANONICAL_COLUMNS and c not in drop_meta
    ]
    return renamed[CANONICAL_COLUMNS + meta]


def build_event_ts(df: pd.DataFrame) -> pd.Series:
    """Datum + ido -> egyetlen idobelyeg (event_ts).

    A Date-nek csak a datumreszet hasznaljuk (a bus forrasnal van ejfeli
    idoresz is), a Time adja az orat/percet.
    """
    date_part = pd.to_datetime(
        df["_date_raw"], errors="coerce").dt.date.astype("string")
    time_part = df["_time_raw"].astype("string").str.strip()
    combined = date_part + " " + time_part
    return pd.to_datetime(combined, errors="coerce")


def _row_key(row: pd.Series) -> str:
    """Stabil sorazonosito a lenyegi mezokbol (dedup + kesobbi hivatkozas)."""
    parts = [
        str(row.get("_mode", "")), str(row.get("event_ts", "")),
        str(row.get("route", "")), str(row.get("location", "")),
        str(row.get("cause_raw", "")), str(row.get("vehicle", "")),
        str(row.get("min_delay", "")),
    ]
    return hashlib.md5("|".join(parts).encode("utf-8")).hexdigest()


def clean_delays(df: pd.DataFrame) -> pd.DataFrame:
    """Egy forras-DataFrame teljes tisztitasa egyseges raw formara."""
    out = normalize_columns(df)

    # Idobelyeg kepzese, majd a nyers datum/ido oszlopok eldobasa.
    out["event_ts"] = build_event_ts(out)
    out = out.drop(columns=["_date_raw", "_time_raw"])

    # Numerikus konverzio (tipusfuggetlenul, biztonsagosan).
    out["min_delay"] = pd.to_numeric(out["min_delay"], errors="coerce")
    out["min_gap"] = pd.to_numeric(out["min_gap"], errors="coerce")

    # Szoveges mezok egysegesitese + hianykezeles.
    for col in ["route", "location", "cause_raw", "direction", "day_of_week", "vehicle"]:
        out[col] = out[col].astype("string").str.strip()

    # Irany normalizalasa: ami nem N/S/E/W, az Unknown.
    out["direction"] = out["direction"].where(
        out["direction"].isin(VALID_BOUNDS), "Unknown")

    # Hianyzo kategorikus ertekek -> "Unknown".
    for col in ["route", "location", "cause_raw", "day_of_week"]:
        out[col] = out[col].fillna("Unknown").replace("", "Unknown")

    # Ervenytelen idobelyegu sorok eldobasa (nelkuluk nem elemezheto).
    out = out[out["event_ts"].notna()].copy()

    # Sorkulcs + deduplikalas.
    out["delay_key"] = out.apply(_row_key, axis=1)
    out = out.drop_duplicates(subset="delay_key").reset_index(drop=True)
    return out


def transform_delays(stage_dir: Path, raw_dir: Path) -> Path:
    """Beolvassa az osszes stage/ttc Parquet-et, tisztitja, egyesiti, raw-ba menti."""
    stage_dir = Path(stage_dir)
    files = sorted((stage_dir / "ttc").glob("*.parquet"))
    if not files:
        raise FileNotFoundError(f"Nincs stage/ttc Parquet itt: {stage_dir}")

    frames = [clean_delays(pd.read_parquet(f)) for f in files]
    combined = pd.concat(frames, ignore_index=True)

    raw_dir = Path(raw_dir)
    raw_dir.mkdir(parents=True, exist_ok=True)
    out_path = raw_dir / "delays.parquet"
    combined.to_parquet(out_path, index=False)
    return out_path
