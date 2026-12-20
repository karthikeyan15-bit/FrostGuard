from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd

from ..config import get_settings

_MODEL_BUNDLE: Optional[dict[str, Any]] = None
_MODEL_METRICS: Optional[dict[str, Any]] = None


def _download_from_s3_if_configured(settings) -> tuple[Optional[Path], Optional[Path]]:
    if not settings.s3_bucket:
        return None, None
    try:
        import boto3  # type: ignore

        s3 = boto3.client("s3", region_name=settings.aws_region)
        tmp_dir = Path(tempfile.gettempdir()) / "frostguard_s3"
        tmp_dir.mkdir(parents=True, exist_ok=True)

        model_local = tmp_dir / Path(settings.s3_ml_model_key).name
        if not model_local.exists():
            s3.download_file(settings.s3_bucket, settings.s3_ml_model_key, str(model_local))

        metrics_local = tmp_dir / Path(settings.s3_ml_metrics_key).name
        if not metrics_local.exists():
            try:
                s3.download_file(settings.s3_bucket, settings.s3_ml_metrics_key, str(metrics_local))
            except Exception:
                metrics_local = None  # type: ignore
        return model_local, metrics_local
    except Exception:
        return None, None


def load_ml_bundle() -> tuple[Optional[dict[str, Any]], dict[str, Any]]:
    global _MODEL_BUNDLE, _MODEL_METRICS
    settings = get_settings()

    if _MODEL_BUNDLE is None or _MODEL_METRICS is None:
        s3_model, s3_metrics = _download_from_s3_if_configured(settings)
        if _MODEL_BUNDLE is None:
            model_path = s3_model if (s3_model and s3_model.exists()) else settings.ml_model_path
            if model_path.exists():
                _MODEL_BUNDLE = joblib.load(model_path)

        if _MODEL_METRICS is None:
            metrics_path = s3_metrics if (s3_metrics and s3_metrics.exists()) else settings.ml_metrics_path
            if metrics_path.exists():
                _MODEL_METRICS = json.loads(metrics_path.read_text(encoding="utf-8"))

    return _MODEL_BUNDLE, _MODEL_METRICS or {}


def predict_cold_stress_probability(ml_features: dict[str, float]) -> dict[str, Any]:
    """
    Runs the Scikit-learn Logistic Regression model trained on 2016-2025 Karnataka
    NASA POWER observations to predict P(next-day Tmin <= 12.0 C).
    """
    bundle, metrics = load_ml_bundle()
    if bundle is None:
        # Fallback if artifact hasn't been trained yet
        tmin = ml_features.get("T2M_MIN", 16.0)
        logit = (12.5 - tmin) * 0.85
        prob = 1.0 / (1.0 + np.exp(-logit))
        return {
            "model_available": False,
            "model_name": "Logistic Regression (Unloaded Fallback)",
            "probability": round(float(prob), 4),
            "probability_pct": round(float(prob) * 100, 1),
            "predicted_event": bool(prob >= 0.5),
            "target_definition": "Next-day minimum temperature <= 12.0 C",
            "top_drivers": [],
            "metrics": metrics,
        }

    pipeline = bundle["pipeline"]
    feature_cols: list[str] = bundle["features"]
    row = pd.DataFrame([[ml_features.get(col, 0.0) for col in feature_cols]], columns=feature_cols)

    prob = float(pipeline.predict_proba(row)[0, 1])
    scaler = pipeline.named_steps["scaler"]
    clf = pipeline.named_steps["clf"]

    # Compute standardized linear contribution per feature for explainability
    z_vals = (row.values[0] - scaler.mean_) / np.where(scaler.scale_ == 0, 1.0, scaler.scale_)
    contribs = z_vals * clf.coef_[0]

    driver_labels = {
        "T2M_MIN": "Today's Min Temp (°C)",
        "T2M_MAX": "Today's Max Temp (°C)",
        "DIURNAL_RANGE": "Diurnal Temp Range (°C)",
        "T2MDEW": "Dew Point Temp (°C)",
        "DEW_DEPRESSION": "Dew Point Depression (°C)",
        "RH2M": "Relative Humidity (%)",
        "WS2M": "Wind Speed (m/s)",
        "ALLSKY_SFC_SW_DWN": "Solar Radiation (MJ/m²)",
        "PRECTOTCORR": "Precipitation (mm)",
        "TMIN_LAG1": "Yesterday's Min Temp (°C)",
        "TMIN_ROLL3_MEAN": "3-Day Avg Min Temp (°C)",
        "TMIN_ROLL3_DELTA": "3-Day Cooling Trend (°C)",
        "SIN_DOY": "Seasonal Cycle (sin)",
        "COS_DOY": "Seasonal Cycle (cos)",
    }

    drivers = []
    for col, contrib, raw_val in zip(feature_cols, contribs, row.values[0]):
        drivers.append(
            {
                "feature": col,
                "label": driver_labels.get(col, col),
                "value": round(float(raw_val), 2),
                "contribution": round(float(contrib), 3),
                "direction": "increases_risk" if contrib > 0 else "reduces_risk",
            }
        )
    drivers.sort(key=lambda d: abs(d["contribution"]), reverse=True)

    threshold = float(metrics.get("decision_threshold", 0.5))
    test_metrics = metrics.get("splits", {}).get("test_2024_2025", {})
    return {
        "model_available": True,
        "model_name": "Scikit-learn Logistic Regression (NASA POWER 2016–2025)",
        "probability": round(prob, 4),
        "probability_pct": round(prob * 100, 1),
        "predicted_event": bool(prob >= threshold),
        "decision_threshold": threshold,
        "target_definition": metrics.get("target_definition", "Next-day minimum 2m temperature <= 12.0 C"),
        "scope_note": (
            "Predicts the probability of a meteorological cold-weather event (Tmin <= 12°C), "
            "not direct biological crop loss. Severe cold & frost are evaluated separately by the scientific rules engine."
        ),
        "top_drivers": drivers[:5],
        "validation_summary": {
            "test_roc_auc": test_metrics.get("roc_auc"),
            "test_recall": test_metrics.get("recall"),
            "test_precision": test_metrics.get("precision"),
        },
    }
