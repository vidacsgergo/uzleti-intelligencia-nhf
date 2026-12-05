"""TTC okkod-szotar (Code Descriptions) letoltese a stage retegbe.

Mindket datasetnek (bus, streetcar) sajat okkod-szotara van. Ez a modul
letolti mindkettot, es egy egyesitett tablakent menti a stage-be. A szotar
csak CODE + DESCRIPTION parokat tartalmaz; a kategoriaba sorolast kesobb,
kulon lepesben adjuk hozza (a valos kodok ismereteben).
"""

from __future__ import annotations

import datetime as dt
import io
from pathlib import Path

import pandas as pd
import requests

from pipeline.extract.ttc import CKAN_BASE, DATASET_IDS, list_resources


def _find_code_resource(resources: list[dict]) -> dict:
    """Megkeresi a Code Descriptions CSV resource-t a dataseten belul."""
    for r in resources:
        name = (r.get("name") or "").lower()
        fmt = (r.get("format") or "").upper()
        if "code description" in name and fmt == "CSV":
            return r
    raise ValueError("Nincs Code Descriptions CSV resource")


def _read_codes(resource: dict) -> pd.DataFrame:
    """Letolti es beolvassa a szotarat; egysegesiti az oszlopneveket."""
    response = requests.get(resource["url"], timeout=60)
    response.raise_for_status()
    frame = pd.read_csv(io.BytesIO(response.content), dtype=str)

    # A ket szotar oszlopnevei elterhetnek (CODE/Code, DESCRIPTION/...).
    # Egysegesitunk: code, description.
    rename = {}
    for col in frame.columns:
        low = col.strip().lower()
        if low.startswith("code"):
            rename[col] = "code"
        elif low.startswith("desc"):
            rename[col] = "description"
    frame = frame.rename(columns=rename)
    return frame[["code", "description"]]


def extract_codes(stage_dir: Path) -> Path:
    """Letolti mindket mod okkod-szotarat, egyesitve a stage-be menti."""
    frames = []
    for mode, dataset_id in DATASET_IDS.items():
        resources = list_resources(dataset_id)
        resource = _find_code_resource(resources)
        frame = _read_codes(resource)
        frame["_mode"] = mode
        frames.append(frame)

    combined = pd.concat(frames, ignore_index=True)
    combined["_source"] = "ttc-code-descriptions"
    combined["_loaded_at"] = dt.datetime.now(dt.timezone.utc)

    out_dir = Path(stage_dir) / "codes"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "code_descriptions.parquet"
    combined.to_parquet(out_path, index=False)
    return out_path
