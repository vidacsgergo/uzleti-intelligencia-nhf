"""TTC busz/villamos kesesi adatok letoltese a stage retegbe.

A City of Toronto a CKAN nyilt-adat platformot hasznalja. A fajlok URL-jei
nem stabilak, ezert a `package_show` API-bol futasidoben deritsük fel, melyik
resource (fajl) tartozik egy adott evhez. A regi evek (2014-2024) evenkenti
XLSX-ek, 2025-tol egy osszevont "since ..." CSV. A stage retegben a nyers
oszlopokat hagyjuk; az egysegesites a raw retegben (M2) tortenik.
"""

from __future__ import annotations

import datetime as dt
import io
import re
from pathlib import Path

import pandas as pd
import requests

CKAN_BASE = "https://ckan0.cf.opendata.inter.prod-toronto.ca"
PACKAGE_SHOW = f"{CKAN_BASE}/api/3/action/package_show"

# A ket dataset CKAN-azonositoja mod szerint.
DATASET_IDS = {
    "bus": "ttc-bus-delay-data",
    "streetcar": "ttc-streetcar-delay-data",
}


def list_resources(dataset_id: str) -> list[dict]:
    """Visszaadja a dataset osszes resource-jat a CKAN package_show-bol."""
    response = requests.get(PACKAGE_SHOW, params={
                            "id": dataset_id}, timeout=60)
    response.raise_for_status()
    return response.json()["result"]["resources"]


def _is_delay_data_resource(resource: dict) -> bool:
    """Igaz, ha a resource tenyleges kesesi adatfajl (nem readme/kodszotar)."""
    name = (resource.get("name") or "").lower()
    if "readme" in name or "code description" in name:
        return False
    return "delay-data" in name or "delay data" in name


def find_resource_for_year(resources: list[dict], year: int) -> dict:
    """Kivalasztja az adott evhez tartozo resource-t.

    - 2025-tol az osszevont "since ..." resource CSV valtozatat preferaljuk.
    - Korabbi evekre a nevben szereplo evszam alapjan keresunk XLSX-et.
    """
    delay_resources = [r for r in resources if _is_delay_data_resource(r)]

    # Osszevont "since" resource (2025+): a CSV formatumot keressuk.
    if year >= 2025:
        for r in delay_resources:
            name = (r.get("name") or "").lower()
            if "since" in name and (r.get("format") or "").upper() == "CSV":
                return r

    # Evenkenti fajl: a nevben pontosan ez az evszam szerepeljen.
    for r in delay_resources:
        name = r.get("name") or ""
        if re.search(rf"\b{year}\b", name):
            return r

    raise ValueError(f"Nincs resource a(z) {year} evhez")


def _read_resource(resource: dict) -> pd.DataFrame:
    """Letolti a resource-t es DataFrame-be olvassa a formatuma szerint.

    Minden oszlopot SZOVEGKENT olvasunk (dtype=str): a stage reteg a nyershez
    kozeli, nem engedjuk, hogy a pandas tipust talalgasson. A regi XLSX evek
    pl. a Route oszlopban vegyesen tartalmaznak szamot ('102') es szoveget
    ('LINE 2'); ezt szovegkent problemamentes. A tipuskonverzio a raw
    retegben (M2) tortenik, kontrollaltan.
    """
    url = resource["url"]
    fmt = (resource.get("format") or "").upper()
    response = requests.get(url, timeout=180)
    response.raise_for_status()
    content = io.BytesIO(response.content)

    if fmt == "CSV":
        return pd.read_csv(content, dtype=str)
    if fmt == "XLSX":
        return pd.read_excel(content, dtype=str)
    raise ValueError(f"Nem tamogatott formatum: {fmt}")


def extract_ttc(mode: str, year: int, stage_dir: Path) -> Path:
    """Letolti egy mod (bus/streetcar) adott evi kesesi adatat a stage-be.

    Visszaadja a letrehozott Parquet fajl utvonalat.
    """
    if mode not in DATASET_IDS:
        raise ValueError(f"Ismeretlen mod: {mode} (bus vagy streetcar legyen)")

    resources = list_resources(DATASET_IDS[mode])
    resource = find_resource_for_year(resources, year)
    frame = _read_resource(resource)

    # A nyers oszlopokat megtartjuk; csak betoltesi metaadatokat adunk.
    frame["_source"] = DATASET_IDS[mode]
    frame["_mode"] = mode
    frame["_year"] = year
    frame["_resource_id"] = resource.get("id")
    frame["_loaded_at"] = dt.datetime.now(dt.timezone.utc)

    out_dir = Path(stage_dir) / "ttc"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{mode}_{year}.parquet"
    frame.to_parquet(out_path, index=False)
    return out_path
