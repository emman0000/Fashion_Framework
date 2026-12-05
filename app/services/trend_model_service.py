"""Serve the trained historical trend models supplied with Stockline."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from typing import Any

import lightgbm as lgb
import numpy as np
import pandas as pd

from app.config import BASE_DIR


ARTIFACT_DIR = BASE_DIR / "models" / "trend_models"
SUPPORTED_HORIZONS = (1, 2, 4)


@lru_cache(maxsize=1)
def _metadata() -> dict[str, Any]:
    path = ARTIFACT_DIR / "metadata.json"
    if not path.exists():
        raise FileNotFoundError("Trained trend-model metadata is unavailable.")
    return json.loads(path.read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def _features() -> pd.DataFrame:
    path = ARTIFACT_DIR / "latest_trend_features.parquet"
    if not path.exists():
        raise FileNotFoundError("Trained trend-model features are unavailable.")
    return pd.read_parquet(path)


def _forecast_frame(horizon_weeks: int) -> pd.DataFrame:
    if horizon_weeks not in SUPPORTED_HORIZONS:
        raise ValueError("Trend forecast horizon must be 1, 2, or 4 weeks.")
    metadata = _metadata()
    model_path = ARTIFACT_DIR / f"trend_{horizon_weeks}w.txt"
    if not model_path.exists():
        raise FileNotFoundError(f"Trained {horizon_weeks}-week trend model is unavailable.")

    features = _features().copy()
    for column in metadata["categorical_columns"]:
        features[column] = pd.Categorical(
            features[column], categories=metadata["categorical_values"][column]
        )
    prediction = np.clip(
        lgb.Booster(model_file=str(model_path)).predict(features[metadata["feature_columns"]]),
        0,
        1,
    )
    result = features[["week", "family", "signal", "share"]].copy()
    result["predicted_share"] = prediction
    result["change_percentage_points"] = (prediction - result["share"]) * 100
    result["forecast_week"] = result["week"] + pd.Timedelta(weeks=horizon_weeks)
    return result.sort_values("change_percentage_points", ascending=False)


def _record(row: Any) -> dict[str, Any]:
    change = float(row.change_percentage_points)
    return {
        "trend": str(row.signal),
        "family": str(row.family),
        "current_share_percent": round(float(row.share) * 100, 3),
        "predicted_share_percent": round(float(row.predicted_share) * 100, 3),
        "change_percentage_points": round(change, 3),
        "direction": "rising" if change > 0 else "declining" if change < 0 else "flat",
    }


def get_trend_forecast(horizon_weeks: int = 1, limit: int = 20) -> dict[str, Any]:
    """Return model-derived historical purchase-share trend forecasts."""

    frame = _forecast_frame(horizon_weeks)
    metadata = _metadata()
    evaluation = next(
        item for item in metadata["evaluation"] if item["horizon_weeks"] == horizon_weeks
    )
    rising = frame[frame["change_percentage_points"] > 0].head(limit)
    reference_week = pd.Timestamp(frame.iloc[0].week).date().isoformat()
    forecast_week = pd.Timestamp(frame.iloc[0].forecast_week).date().isoformat()
    return {
        "status": "success",
        "dataset_type": "historical_fashion_research",
        "model": "LightGBM historical trend forecaster",
        "prediction_target": "future_recorded_purchase_share",
        "reference_week": reference_week,
        "forecast_week": forecast_week,
        "horizon_weeks": horizon_weeks,
        "forecast_is_live": False,
        "forecast_count": int(len(frame)),
        "trends": [_record(row) for row in rising.itertuples(index=False)],
        "evaluation": {
            "wape_percent": evaluation["model"]["wape_percent"],
            "persistence_baseline_wape_percent": evaluation["persistence_baseline"]["wape_percent"],
            "beats_persistence_baseline": evaluation["beats_baseline_mae"],
        },
        "limitations": [
            "Predictions refer to historical purchase-share data ending in 2020, not live fashion demand.",
            "On the held-out evaluation, this model did not beat the persistence baseline; use it as a research signal rather than a standalone decision rule.",
            "Trend share is not stock, availability, price, or a customer recommendation.",
        ],
    }
