"""Smoke teszt a predikcios adat-elokeszitesre.

A modell tanitasat nem teszteljuk elesen (lassu, nem-determinisztikus modon
erdekes); a determinisztikus adat-logikat ellenorizzuk: a celvaltozo-kuszob
es a one-hot kodolas helyesseget.
"""

from __future__ import annotations

import pandas as pd

from pipeline.ml import predict


def _fake_frame():
    """Mini, kezi adathalmaz a jellemzo-elokeszites ellenorzesehez."""
    return pd.DataFrame(
        {
            "delay_key": ["a", "b", "c", "d"],
            "min_delay": [5, 20, 25, 19],  # kuszob 20: b, c jelentos; a, d nem
            "mode_name": ["Bus", "Bus", "Streetcar", "Streetcar"],
            "day_part": ["Night", "Midday", "Morning rush", "Evening"],
            "is_weekend": [False, True, False, True],
            "season": ["Winter", "Summer", "Winter", "Spring"],
            "temp_band": ["Cold (0..10C)", "Warm (>=20C)", "Extreme cold (<-10C)", "Mild (10..20C)"],
            "has_precipitation": [True, False, True, False],
            "is_snowing": [True, False, False, False],
            "cause_category": ["Mechanical", "Operations", "Weather", "Security"],
        }
    )


def test_target_threshold():
    x, y = predict.prepare_features(_fake_frame())
    # A >=20 kuszob: index 1 (20) es 2 (25) jelentos, 0 (5) es 3 (19) nem.
    assert list(y) == [0, 1, 1, 0]


def test_features_are_numeric_onehot():
    x, _ = predict.prepare_features(_fake_frame())
    # One-hot utan minden oszlop szam (0/1), nincs szoveg.
    assert all(str(dt).startswith(("uint", "int", "bool", "float"))
               for dt in x.dtypes)
    # A mod ket ertekebol kulon oszlop lett.
    assert "mode_name_Bus" in x.columns and "mode_name_Streetcar" in x.columns
    # A sorok szama valtozatlan.
    assert len(x) == 4
