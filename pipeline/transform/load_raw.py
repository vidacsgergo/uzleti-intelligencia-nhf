"""Raw reteg betoltese a DuckDB tarhazba.

A raw Parquet fajlokat (delays + codes) a DuckDB `raw` semajaba toltjuk,
hogy a kovetkezo reteg (dbt) SQL-bol elerje oket. A DuckDB kozvetlenul tud
Parquet-et olvasni, igy a betoltes egy egyszeru CREATE OR REPLACE TABLE.

Idempotens: akarhanyszor fut, ugyanaz az eredmeny (nem duplazodik az adat).
"""

from __future__ import annotations

from pathlib import Path

import duckdb


def load_raw(duckdb_path: Path, raw_dir: Path, stage_dir: Path) -> None:
    """Betolti a raw.delays es raw.codes tablakat a DuckDB tarhazba."""
    duckdb_path = Path(duckdb_path)
    duckdb_path.parent.mkdir(parents=True, exist_ok=True)

    delays_parquet = Path(raw_dir) / "delays.parquet"
    codes_parquet = Path(stage_dir) / "codes" / "code_descriptions.parquet"

    if not delays_parquet.exists():
        raise FileNotFoundError(f"Hianyzik: {delays_parquet}")
    if not codes_parquet.exists():
        raise FileNotFoundError(f"Hianyzik: {codes_parquet}")

    con = duckdb.connect(str(duckdb_path))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS raw")

        # A read_parquet SQL-fuggvennyel kozvetlenul a fajlbol toltunk.
        con.execute(
            "CREATE OR REPLACE TABLE raw.delays AS "
            "SELECT * FROM read_parquet(?)",
            [str(delays_parquet)],
        )
        con.execute(
            "CREATE OR REPLACE TABLE raw.codes AS "
            "SELECT * FROM read_parquet(?)",
            [str(codes_parquet)],
        )

        # Rovid visszajelzes a betoltott sorokrol.
        delays_n = con.execute("SELECT count(*) FROM raw.delays").fetchone()[0]
        codes_n = con.execute("SELECT count(*) FROM raw.codes").fetchone()[0]
        print(f"raw.delays: {delays_n} sor | raw.codes: {codes_n} sor")
    finally:
        con.close()
