"""Smoke tesztek az okkod-szotar extractorhoz (halozat nelkul)."""

from __future__ import annotations

import io

import pandas as pd

from pipeline.extract import codes


def test_read_codes_normalizes_columns(monkeypatch):
    # Hamis CSV-tartalom a CODE/DESCRIPTION fejlecekkel.
    csv_bytes = b"CODE,DESCRIPTION\nEFB,BODY\nMFWEA,WEATHER RELATED\n"

    class FakeResponse:
        content = csv_bytes
        def raise_for_status(self): pass

    monkeypatch.setattr(codes.requests, "get", lambda *a, **k: FakeResponse())

    df = codes._read_codes({"url": "x"})
    assert list(df.columns) == ["code", "description"]
    assert df.loc[0, "code"] == "EFB"


def test_extract_codes_writes_parquet(tmp_path, monkeypatch):
    fake = pd.DataFrame({"code": ["EFB"], "description": ["BODY"]})
    monkeypatch.setattr(codes, "list_resources", lambda ds: [{"url": "x"}])
    monkeypatch.setattr(codes, "_find_code_resource", lambda rs: {"url": "x"})
    monkeypatch.setattr(codes, "_read_codes", lambda r: fake.copy())

    out_path = codes.extract_codes(stage_dir=tmp_path)

    assert out_path.exists()
    df = pd.read_parquet(out_path)
    # Mindket modra lefut (bus + streetcar) -> 2 sor.
    assert set(df["_mode"]) == {"bus", "streetcar"}
    assert "description" in df.columns
