"""Toronto Transit Pulse - a teljes adat-pipeline Airflow DAG-kent.

A specifikacio szerinti kulon jobok egy DAG-ban, fuggosegekkel lancolva:
extract_ttc (bus/streetcar) + extract_weather + load_codes
    -> transform_clean -> load_raw -> build_dwh (dbt) -> train_predict

Parameterezett (start_year, end_year) es backfillelheto. Napi utemezes,
de szuneteltetve jon letre (kezzel vagy backfillel inditjuk).
"""

from __future__ import annotations

import os
import pendulum
from airflow.models.dag import DAG
from airflow.models.param import Param
from airflow.operators.bash import BashOperator
from airflow.operators.python import PythonOperator

DATA_DIR = os.environ.get("DATA_DIR", "/opt/project/data")
DUCKDB_PATH = os.environ.get(
    "DUCKDB_PATH", "/opt/project/data/warehouse.duckdb")
STAGE_DIR = os.path.join(DATA_DIR, "stage")
RAW_DIR = os.path.join(DATA_DIR, "raw")
DBT_DIR = "/opt/project/dbt"

# --- A taskok Python-fuggvenyei (a pipeline kodot hivjak) ---


def _extract_ttc(mode: str, **context):
    from pipeline.extract.ttc import extract_ttc
    params = context["params"]
    for year in range(int(params["start_year"]), int(params["end_year"]) + 1):
        path = extract_ttc(mode=mode, year=year, stage_dir=STAGE_DIR)
        print(f"{mode} {year} -> {path}")


def _extract_weather(**context):
    from pipeline.extract.weather import extract_weather
    params = context["params"]
    start = f"{int(params['start_year'])}-01-01"
    end = f"{int(params['end_year'])}-12-31"
    path = extract_weather(
        start_date=start, end_date=end,
        latitude=float(os.environ.get("WEATHER_LATITUDE", "43.65")),
        longitude=float(os.environ.get("WEATHER_LONGITUDE", "-79.38")),
        timezone=os.environ.get("WEATHER_TIMEZONE", "America/Toronto"),
        stage_dir=STAGE_DIR,
    )
    print(f"weather -> {path}")


def _load_codes(**context):
    from pipeline.extract.codes import extract_codes
    print(extract_codes(stage_dir=STAGE_DIR))


def _transform_clean(**context):
    from pipeline.transform.clean import transform_delays
    print(transform_delays(stage_dir=STAGE_DIR, raw_dir=RAW_DIR))


def _load_raw(**context):
    from pipeline.transform.load_raw import load_raw
    load_raw(duckdb_path=DUCKDB_PATH, raw_dir=RAW_DIR, stage_dir=STAGE_DIR)


def _train_predict(**context):
    from pipeline.ml.predict import run_prediction
    metrics = run_prediction(duckdb_path=DUCKDB_PATH)
    print(metrics)

# --- A DAG definicioja ---


with DAG(
    dag_id="ttpulse_pipeline",
    description="Toronto Transit Pulse teljes adat-pipeline",
    schedule="@daily",
    start_date=pendulum.datetime(2024, 1, 1, tz="UTC"),
    catchup=False,
    tags=["ttpulse", "etl"],
    params={
        "start_year": Param(
            int(os.environ.get("TTC_START_YEAR", "2024")),
            type="integer",
            title="Kezdo ev",
        ),
        "end_year": Param(
            int(os.environ.get("TTC_END_YEAR", "2025")),
            type="integer",
            title="Zaro ev",
        ),
    },
) as dag:

    extract_ttc_bus = PythonOperator(
        task_id="extract_ttc_bus",
        python_callable=_extract_ttc,
        op_kwargs={"mode": "bus"},
    )

    extract_ttc_streetcar = PythonOperator(
        task_id="extract_ttc_streetcar",
        python_callable=_extract_ttc,
        op_kwargs={"mode": "streetcar"},
    )

    extract_weather = PythonOperator(
        task_id="extract_weather",
        python_callable=_extract_weather,
    )

    load_codes = PythonOperator(
        task_id="load_codes",
        python_callable=_load_codes,
    )

    transform_clean = PythonOperator(
        task_id="transform_clean",
        python_callable=_transform_clean,
    )

    load_raw = PythonOperator(
        task_id="load_raw",
        python_callable=_load_raw,
    )

    build_dwh = BashOperator(
        task_id="build_dwh",
        bash_command=f"cd {DBT_DIR} && dbt build --profiles-dir {DBT_DIR}",
    )

    train_predict = PythonOperator(
        task_id="train_predict",
        python_callable=_train_predict,
    )

    # Fuggosegi lanc: a negy extract parhuzamosan, utana sorban a tobbi.
    [extract_ttc_bus, extract_ttc_streetcar, extract_weather, load_codes] \
        >> transform_clean >> load_raw >> build_dwh >> train_predict
