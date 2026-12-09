"""Raw reteg betoltese a DuckDB tarhazba.

A raw/stage Parquet fajlokat (delays + codes + weather) a DuckDB `raw`
semajaba toltjuk, hogy a kovetkezo reteg (dbt) SQL-bol elerje oket.

Idempotens: akarhanyszor fut, ugyanaz az eredmeny (nem duplazodik az adat).
A weathernel az osszes stage-fajlt beolvassuk es idobelyeg szerint
deduplikaljuk, igy a tobbszori letoltes sem okoz atfedest.
"""

from __future__ import annotations

from pathlib import Path

import duckdb


def load_raw(duckdb_path: Path, raw_dir: Path, stage_dir: Path) -> None:
    """Betolti a raw.delays, raw.codes es raw.weather tablakat a tarhazba."""
    duckdb_path = Path(duckdb_path)
    duckdb_path.parent.mkdir(parents=True, exist_ok=True)

    delays_parquet = Path(raw_dir) / "delays.parquet"
    codes_parquet = Path(stage_dir) / "codes" / "code_descriptions.parquet"
    weather_glob = str(Path(stage_dir) / "weather" / "*.parquet")

    if not delays_parquet.exists():
        raise FileNotFoundError(f"Hianyzik: {delays_parquet}")
    if not codes_parquet.exists():
        raise FileNotFoundError(f"Hianyzik: {codes_parquet}")

    con = duckdb.connect(str(duckdb_path))
    try:
        con.execute("CREATE SCHEMA IF NOT EXISTS raw")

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
        # Weather: az osszes stage-fajl, idobelyeg szerint deduplikalva.
        # A QUALIFY az ablakfuggveny eredmenyere szur: oranként egy sort tartunk.
        con.execute(
            "CREATE OR REPLACE TABLE raw.weather AS "
            "SELECT * FROM read_parquet(?, union_by_name=true) "
            "QUALIFY row_number() OVER (PARTITION BY time ORDER BY _loaded_at DESC) = 1",
            [weather_glob],
        )

        delays_n = con.execute("SELECT count(*) FROM raw.delays").fetchone()[0]
        codes_n = con.execute("SELECT count(*) FROM raw.codes").fetchone()[0]
        weather_n = con.execute(
            "SELECT count(*) FROM raw.weather").fetchone()[0]
        print(
            f"raw.delays: {delays_n} | raw.codes: {codes_n} | raw.weather: {weather_n}")
    finally:
        con.close()
