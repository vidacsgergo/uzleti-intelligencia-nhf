"""Keses-predikcio: 'jelentos keses' (min_delay >= 20) klasszifikacio.

A fact_delay + dimenziok adataibol RandomForest modellt tanitunk, ami egy
kesesi esemenyrol megbecsuli, mekkora esellyel lesz jelentos (>=20 perc).
A predikciokat a dwh.pred_delay tablaba irjuk (Superset: predikcio vs. teny).

Modszertan:
- tanito adat: csak valodi kesesek (min_delay > 0)
- jellemzok: mod, napszak, hetvege, evszak, homerseklet-sav, csapadek, ho,
    ok-kategoria (kategorikusak one-hot kodolassal)
- tanito/teszt szetvalasztas a valos pontossag mer-esehez
"""

from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import roc_auc_score, accuracy_score
from sklearn.model_selection import train_test_split

# A cel: ennyi perctol szamit "jelentos" a keses.
SIGNIFICANT_THRESHOLD = 20

# A modell jellemzoi (mind kategorikus -> one-hot kodolas).
FEATURE_COLUMNS = [
    "mode_name",
    "day_part",
    "is_weekend",
    "season",
    "temp_band",
    "has_precipitation",
    "is_snowing",
    "cause_category",
]


def load_training_frame(con: duckdb.DuckDBPyConnection) -> pd.DataFrame:
    """Kiolvassa a tanitashoz szukseges, dimenziokkal dusitott esemenyeket.

    Csak valodi keseseket tartunk (min_delay > 0). Minden jellemzo ember-
    olvashato formaban jon (napszak, evszak stb.), a cel pedig a min_delay.
    """
    query = f"""
        select
            f.delay_key,
            f.min_delay,
            m.mode_name,
            t.day_part,
            d.is_weekend,
            d.season,
            w.temp_band,
            w.has_precipitation,
            w.is_snowing,
            c.cause_category
        from dwh.fact_delay f
        join dwh.dim_mode m     on f.mode_key = m.mode_key
        join dwh.dim_time t     on f.time_key = t.time_key
        join dwh.dim_date d     on f.date_key = d.date_key
        join dwh.dim_weather w  on f.weather_key = w.weather_key
        join dwh.dim_cause c    on f.cause_key = c.cause_key
        where f.min_delay > 0
    """
    return con.execute(query).fetch_df()


def prepare_features(frame: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Eloallitja a jellemzo-matrixot (X) es a celvaltozot (y).

    A kategorikus jellemzoket one-hot kodoljuk. A cel: jelentos-e a keses.
    """
    y = (frame["min_delay"] >= SIGNIFICANT_THRESHOLD).astype(int)

    # One-hot kodolas: minden kategoria-ertekbol egy 0/1 oszlop lesz.
    x = pd.get_dummies(frame[FEATURE_COLUMNS], drop_first=False)
    return x, y


def train_and_evaluate(x: pd.DataFrame, y: pd.Series) -> tuple[RandomForestClassifier, dict]:
    """Tanit egy RandomForest modellt, es a teszthalmazon kiertekeli.

    A tanito/teszt szetvalasztas miatt a pontossag valos (nem 'magolt').
    Visszaadja a betanitott modellt es a metrikakat (+ jellemzo-fontossag).
    """
    x_train, x_test, y_train, y_test = train_test_split(
        x, y, test_size=0.25, random_state=42, stratify=y
    )

    model = RandomForestClassifier(
        n_estimators=200,
        max_depth=12,
        min_samples_leaf=20,
        random_state=42,
        n_jobs=-1,
        class_weight="balanced",   # kezeli, hogy a jelentos kesesek kisebbsegben vannak
    )
    model.fit(x_train, y_train)

    # Kiertekeles a teszthalmazon.
    pred_proba = model.predict_proba(x_test)[:, 1]
    pred_label = model.predict(x_test)
    metrics = {
        "n_train": len(x_train),
        "n_test": len(x_test),
        "accuracy": round(accuracy_score(y_test, pred_label), 3),
        "auc": round(roc_auc_score(y_test, pred_proba), 3),
        "positive_rate": round(float(y.mean()), 3),
    }

    # Jellemzo-fontossag: mi szamit a legjobban (ertekes kovetkeztetes).
    importances = (
        pd.Series(model.feature_importances_, index=x.columns)
        .sort_values(ascending=False)
        .head(10)
        .round(3)
        .to_dict()
    )
    metrics["top_features"] = importances
    return model, metrics


def write_predictions(
    con: duckdb.DuckDBPyConnection,
    frame: pd.DataFrame,
    x: pd.DataFrame,
    model: RandomForestClassifier,
) -> int:
    """A teljes adathalmazra predikciot keszit, es a dwh.pred_delay-be irja.

    Minden esemenyhez: a jelentos keses valoszinusege + a 0/1 cimke + a tenyadat.
    Visszaadja a beirt sorok szamat.
    """
    proba = model.predict_proba(x)[:, 1]

    out = pd.DataFrame(
        {
            "delay_key": frame["delay_key"].values,
            "min_delay": frame["min_delay"].values,
            "is_significant_actual": (frame["min_delay"] >= SIGNIFICANT_THRESHOLD).astype(int).values,
            "prob_significant": proba.round(4),
            "pred_significant": (proba >= 0.5).astype(int),
        }
    )

    con.execute("CREATE SCHEMA IF NOT EXISTS dwh")
    con.register("pred_df", out)
    con.execute(
        "CREATE OR REPLACE TABLE dwh.pred_delay AS SELECT * FROM pred_df")
    con.unregister("pred_df")
    return len(out)


def run_prediction(duckdb_path: Path) -> dict:
    """Teljes predikcios futas: betoltes -> tanitas -> kiertekeles -> mentes."""
    con = duckdb.connect(str(duckdb_path))
    try:
        frame = load_training_frame(con)
        x, y = prepare_features(frame)
        model, metrics = train_and_evaluate(x, y)
        n_written = write_predictions(con, frame, x, model)
        metrics["n_predictions_written"] = n_written
        return metrics
    finally:
        con.close()
