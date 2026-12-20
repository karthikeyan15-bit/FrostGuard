"""
FrostGuard Pan-India ML Training Pipeline
-----------------------------------------
Fetches historical NASA POWER daily agro-climatology observations (2016-2025)
across representative Indian agro-climatic stations, engineers lagged &
radiative-cooling meteorological features, and trains a Scikit-learn Logistic
Regression classifier to predict next-day meteorological cold stress (Tmin <= 12.0 C).

Temporal split (no data leakage):
- Train:      2016-01-01 to 2021-12-31
- Validation: 2022-01-01 to 2023-12-31
- Test:       2024-01-01 to 2025-12-31
"""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
import requests
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    fbeta_score,
    precision_score,
    recall_score,
    roc_auc_score,
)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

INDIA_STATIONS = [
    {"name": "Ludhiana_Punjab", "lat": 30.9010, "lon": 75.8573},
    {"name": "Agra_UttarPradesh", "lat": 27.1767, "lon": 78.0081},
    {"name": "Shimla_Himachal", "lat": 31.1048, "lon": 77.1734},
    {"name": "Sikar_Rajasthan", "lat": 27.6094, "lon": 75.1398},
    {"name": "Indore_MadhyaPradesh", "lat": 22.7196, "lon": 75.8577},
    {"name": "Nashik_Maharashtra", "lat": 19.9975, "lon": 73.7898},
    {"name": "Kolar_Karnataka", "lat": 13.1367, "lon": 78.1292},
    {"name": "Darjeeling_WestBengal", "lat": 27.0410, "lon": 88.2663},
]

FEATURE_COLUMNS = [
    "T2M_MIN",
    "T2M_MAX",
    "DIURNAL_RANGE",
    "T2MDEW",
    "DEW_DEPRESSION",
    "RH2M",
    "WS2M",
    "ALLSKY_SFC_SW_DWN",
    "PRECTOTCORR",
    "TMIN_LAG1",
    "TMIN_ROLL3_MEAN",
    "TMIN_ROLL3_DELTA",
    "SIN_DOY",
    "COS_DOY",
]

ARTIFACTS_DIR = Path(__file__).resolve().parent / "app" / "ml_artifacts"


def fetch_nasa_power_station(lat: float, lon: float, start: str = "20160101", end: str = "20251231") -> pd.DataFrame:
    url = "https://power.larc.nasa.gov/api/temporal/daily/point"
    params = {
        "parameters": "T2M_MIN,T2M_MAX,T2MDEW,RH2M,WS2M,ALLSKY_SFC_SW_DWN,PRECTOTCORR",
        "community": "AG",
        "longitude": lon,
        "latitude": lat,
        "start": start,
        "end": end,
        "format": "JSON",
    }
    resp = requests.get(url, params=params, timeout=60)
    resp.raise_for_status()
    payload = resp.json()
    param_data = payload["properties"]["parameter"]

    dates = sorted(param_data["T2M_MIN"].keys())
    rows: list[dict[str, Any]] = []
    for d in dates:
        row = {"date": pd.to_datetime(d, format="%Y%m%d")}
        for col in ["T2M_MIN", "T2M_MAX", "T2MDEW", "RH2M", "WS2M", "ALLSKY_SFC_SW_DWN", "PRECTOTCORR"]:
            val = param_data.get(col, {}).get(d, -999.0)
            row[col] = np.nan if val is None or val <= -900 else float(val)
        rows.append(row)

    return pd.DataFrame(rows).sort_values("date").reset_index(drop=True)


def engineer_features(df: pd.DataFrame, station_name: str) -> pd.DataFrame:
    df = df.copy()
    for col in ["T2M_MIN", "T2M_MAX", "T2MDEW", "RH2M", "WS2M", "ALLSKY_SFC_SW_DWN", "PRECTOTCORR"]:
        df[col] = df[col].ffill().bfill()

    df["DIURNAL_RANGE"] = df["T2M_MAX"] - df["T2M_MIN"]
    df["DEW_DEPRESSION"] = df["T2M_MIN"] - df["T2MDEW"]
    df["TMIN_LAG1"] = df["T2M_MIN"].shift(1)
    df["TMIN_ROLL3_MEAN"] = df["T2M_MIN"].rolling(3).mean()
    df["TMIN_ROLL3_DELTA"] = df["T2M_MIN"] - df["TMIN_ROLL3_MEAN"]

    doy = df["date"].dt.day_of_year
    df["SIN_DOY"] = np.sin(2.0 * math.pi * doy / 365.25)
    df["COS_DOY"] = np.cos(2.0 * math.pi * doy / 365.25)

    df["NEXT_DAY_TMIN"] = df["T2M_MIN"].shift(-1)
    df["TARGET_COLD_STRESS"] = (df["NEXT_DAY_TMIN"] <= 12.0).astype(int)
    df["station"] = station_name
    df["year"] = df["date"].dt.year

    return df.dropna(subset=FEATURE_COLUMNS + ["NEXT_DAY_TMIN"]).reset_index(drop=True)


def evaluate_split(model: Pipeline, df_split: pd.DataFrame, threshold: float = 0.5) -> dict[str, Any]:
    X = df_split[FEATURE_COLUMNS]
    y = df_split["TARGET_COLD_STRESS"].values
    probs = model.predict_proba(X)[:, 1]
    preds = (probs >= threshold).astype(int)
    tn, fp, fn, tp = confusion_matrix(y, preds, labels=[0, 1]).ravel()
    return {
        "samples": int(len(y)),
        "positive_events": int(y.sum()),
        "positive_rate": round(float(y.mean()), 4),
        "roc_auc": round(float(roc_auc_score(y, probs)), 4),
        "pr_auc": round(float(average_precision_score(y, probs)), 4),
        "recall": round(float(recall_score(y, preds, zero_division=0)), 4),
        "precision": round(float(precision_score(y, preds, zero_division=0)), 4),
        "f1": round(float(f1_score(y, preds, zero_division=0)), 4),
        "brier_score": round(float(brier_score_loss(y, probs)), 4),
        "confusion_matrix": {"tn": int(tn), "fp": int(fp), "fn": int(fn), "tp": int(tp)},
    }


def main() -> None:
    ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)
    frames = []
    for st in INDIA_STATIONS:
        print(f"Fetching NASA POWER 2016-2025 for {st['name']} ({st['lat']}, {st['lon']})...")
        raw = fetch_nasa_power_station(st["lat"], st["lon"])
        feat = engineer_features(raw, st["name"])
        frames.append(feat)
        print(f"  -> {len(feat)} daily samples, cold-stress events (Tmin<=12C): {int(feat['TARGET_COLD_STRESS'].sum())}")

    full_df = pd.concat(frames, ignore_index=True)

    train_df = full_df[(full_df["year"] >= 2016) & (full_df["year"] <= 2021)]
    val_df = full_df[(full_df["year"] >= 2022) & (full_df["year"] <= 2023)]
    test_df = full_df[(full_df["year"] >= 2024) & (full_df["year"] <= 2025)]

    best_c = 1.0
    best_val_auc = -1.0
    best_model = None

    for c_val in [0.05, 0.1, 0.25, 0.5, 1.0, 2.0, 5.0]:
        pipe = Pipeline([
            ("scaler", StandardScaler()),
            ("clf", LogisticRegression(C=c_val, max_iter=1000, random_state=42)),
        ])
        pipe.fit(train_df[FEATURE_COLUMNS], train_df["TARGET_COLD_STRESS"])
        val_probs = pipe.predict_proba(val_df[FEATURE_COLUMNS])[:, 1]
        val_auc = roc_auc_score(val_df["TARGET_COLD_STRESS"], val_probs)
        if val_auc > best_val_auc:
            best_val_auc = val_auc
            best_c = c_val
            best_model = pipe

    assert best_model is not None

    val_probs = best_model.predict_proba(val_df[FEATURE_COLUMNS])[:, 1]
    val_y = val_df["TARGET_COLD_STRESS"].values
    best_thresh = 0.5
    best_f2 = -1.0
    for th in np.linspace(0.15, 0.65, 51):
        preds = (val_probs >= th).astype(int)
        score = fbeta_score(val_y, preds, beta=2.0, zero_division=0)
        if score > best_f2:
            best_f2 = score
            best_thresh = round(float(th), 3)

    train_metrics = evaluate_split(best_model, train_df, threshold=best_thresh)
    val_metrics = evaluate_split(best_model, val_df, threshold=best_thresh)
    test_metrics = evaluate_split(best_model, test_df, threshold=best_thresh)

    clf: LogisticRegression = best_model.named_steps["clf"]
    coef_map = {
        feat: round(float(coef), 4)
        for feat, coef in sorted(zip(FEATURE_COLUMNS, clf.coef_[0]), key=lambda x: abs(x[1]), reverse=True)
    }

    metadata = {
        "model_type": "LogisticRegression",
        "coverage": "Pan-India Agro-Climatic Zones (8 representative stations)",
        "target_definition": "Next-day minimum 2m air temperature <= 12.0 C",
        "data_source": "NASA POWER AG Daily (2016-2025)",
        "stations": INDIA_STATIONS,
        "feature_columns": FEATURE_COLUMNS,
        "best_C": best_c,
        "decision_threshold": best_thresh,
        "splits": {
            "train_2016_2021": train_metrics,
            "validation_2022_2023": val_metrics,
            "test_2024_2025": test_metrics,
        },
        "standardized_coefficients": coef_map,
        "intercept": round(float(clf.intercept_[0]), 4),
    }

    model_path = ARTIFACTS_DIR / "cold_stress_logreg.joblib"
    metrics_path = ARTIFACTS_DIR / "model_metrics.json"
    joblib.dump({"pipeline": best_model, "features": FEATURE_COLUMNS, "metadata": metadata}, model_path)
    metrics_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")

    print("\n=== Pan-India Training Complete ===")
    print(f"Best C: {best_c}, Decision Threshold: {best_thresh}")
    print(f"Validation (2022-2023) ROC-AUC: {val_metrics['roc_auc']}, Recall: {val_metrics['recall']}")
    print(f"Test (2024-2025)       ROC-AUC: {test_metrics['roc_auc']}, Recall: {test_metrics['recall']}")


if __name__ == "__main__":
    main()
