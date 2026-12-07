"""Safe, lazy serving for the trained research-model artifacts.

The models in this module are benchmarks trained on external datasets. They
are exposed as explicit research endpoints and are deliberately not mixed into
the simulated Stockline dashboard or purchasing workflow.
"""

from __future__ import annotations

from functools import lru_cache
import importlib.util
import json
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_FILE = PROJECT_ROOT / "models" / "registry.json"

FILE_FIELDS = (
    "artifact",
    "encoder",
    "schema_file",
    "preprocessing_file",
    "metrics_file",
    "metadata_file",
    "user_map",
    "item_map",
)

FRAMEWORK_DEPENDENCIES = {
    "CatBoost": "catboost",
    "XGBoost": "xgboost",
    "PyTorch": "torch",
    "LightGBM": "lightgbm",
}


class ModelServiceError(Exception):
    """Base exception for model-service failures."""


class ModelNotFoundError(ModelServiceError):
    """Raised when an API caller requests an unknown model ID."""


class ModelUnavailableError(ModelServiceError):
    """Raised when an artifact or its runtime dependency is unavailable."""


class ModelInputError(ModelServiceError):
    """Raised when a record does not satisfy a model's feature contract."""


def _path(relative_path: str) -> Path:
    return PROJECT_ROOT / relative_path


@lru_cache(maxsize=1)
def _registry() -> dict[str, Any]:
    with REGISTRY_FILE.open(encoding="utf-8") as file:
        return json.load(file)


def _definition(model_id: str) -> dict[str, Any]:
    for definition in _registry()["models"]:
        if definition["model_id"] == model_id:
            return definition
    raise ModelNotFoundError(f"Unknown model: {model_id}")


def _required_paths(definition: dict[str, Any]) -> dict[str, Path]:
    return {
        field: _path(definition[field])
        for field in FILE_FIELDS
        if field in definition
    }


def _metrics(definition: dict[str, Any]) -> dict[str, Any] | None:
    metrics_file = definition.get("metrics_file")
    if not metrics_file:
        return definition.get("metrics")

    path = _path(metrics_file)
    if not path.is_file():
        return None

    with path.open(encoding="utf-8") as file:
        return json.load(file)


def list_models() -> dict[str, Any]:
    """Return catalog and serving readiness without deserialising any model."""

    models: list[dict[str, Any]] = []
    for definition in _registry()["models"]:
        paths = _required_paths(definition)
        files_ready = all(path.is_file() for path in paths.values())
        dependency = FRAMEWORK_DEPENDENCIES.get(definition["framework"])
        dependency_ready = (
            dependency is None or importlib.util.find_spec(dependency) is not None
        )

        if definition["status"] == "awaiting_training":
            serving_status = "awaiting_training"
        elif not files_ready:
            serving_status = "artifact_missing"
        elif not dependency_ready:
            serving_status = "runtime_dependency_missing"
        else:
            serving_status = "ready"

        models.append(
            {
                "model_id": definition["model_id"],
                "name": definition["name"],
                "framework": definition["framework"],
                "task": definition["task"],
                "source": definition["source"],
                "status": definition["status"],
                "serving_status": serving_status,
                "production_approved": definition["production_approved"],
                "metrics": _metrics(definition),
                "artifacts": {
                    field: str(path.relative_to(PROJECT_ROOT))
                    for field, path in paths.items()
                },
            }
        )

    return {
        "registry_version": _registry()["registry_version"],
        "models": models,
    }


def model_schema(model_id: str) -> dict[str, Any]:
    """Return the exact request contract for a model without predicting."""

    definition = _definition(model_id)
    if model_id in {
        "thelook_demand_forecaster",
        "thelook_bpr_recommender",
        "thelook_trend_forecasters",
        "thelook_inventory_models",
    }:
        routes = {
            "thelook_demand_forecaster": ["GET /api/dashboard", "GET /api/products", "GET /api/inventory"],
            "thelook_bpr_recommender": ["GET /api/collection", "POST /api/chat/customer"],
            "thelook_trend_forecasters": ["GET /api/trends?horizon_weeks=1|2|4"],
            "thelook_inventory_models": ["GET /api/replenishment", "POST /api/chat/business"],
        }
        return {
            "model_id": model_id,
            "input_type": "server_managed_point_in_time_features",
            "message": "This model is served through its product route so feature timestamps and catalogue joins remain consistent.",
            "serving_routes": routes[model_id],
        }
    if model_id == "hm_bpr_recommender":
        return {
            "model_id": model_id,
            "input_type": "recommendation_request",
            "required": {"customer_id": "string"},
            "optional": {
                "limit": "integer from 1 to 100",
                "candidate_article_ids": "array of known H&M article IDs",
            },
        }

    if model_id == "hm_legacy_lightgbm":
        model = _legacy_lightgbm()
        features = list(model.feature_name_)
        categorical = features[:6]
    elif definition["status"] == "awaiting_training":
        return {
            "model_id": model_id,
            "input_type": "unavailable",
            "message": f"{definition['name']} has not been trained yet.",
        }
    elif model_id == "m5_walmart_demand_benchmark":
        features = list(_load_json(definition["schema_file"]))
        categorical = list(
            _load_json(definition["preprocessing_file"])["categorical_columns"]
        )
    else:
        features, categorical = _schema(definition)

    return {
        "model_id": model_id,
        "input_type": "records",
        "required_features": features,
        "categorical_features": categorical,
        "numeric_features": [
            feature for feature in features if feature not in set(categorical)
        ],
    }


def _ensure_ready(definition: dict[str, Any]) -> None:
    if definition["status"] == "awaiting_training":
        raise ModelUnavailableError(
            f"{definition['name']} has not been trained yet."
        )

    missing = [
        str(path.relative_to(PROJECT_ROOT))
        for path in _required_paths(definition).values()
        if not path.is_file()
    ]
    if missing:
        raise ModelUnavailableError(
            f"Missing required artifact files: {', '.join(missing)}"
        )

    dependency = FRAMEWORK_DEPENDENCIES.get(definition["framework"])
    if dependency and importlib.util.find_spec(dependency) is None:
        raise ModelUnavailableError(
            f"Install the '{dependency}' package to serve {definition['name']}."
        )


def _load_json(relative_path: str) -> Any:
    with _path(relative_path).open(encoding="utf-8") as file:
        return json.load(file)


def _frame(
    records: list[dict[str, Any]],
    features: list[str],
    categorical_features: list[str],
) -> pd.DataFrame:
    if not records:
        raise ModelInputError("Provide at least one feature record.")

    raw = pd.DataFrame(records)
    missing = [feature for feature in features if feature not in raw.columns]
    if missing:
        raise ModelInputError(
            "Missing required features: " + ", ".join(missing)
        )

    frame = raw.loc[:, features].copy()
    categorical = set(categorical_features)
    for feature in features:
        if feature in categorical:
            frame[feature] = frame[feature].fillna("Unknown").astype(str)
            continue

        frame[feature] = pd.to_numeric(frame[feature], errors="raise")
        if frame[feature].isna().any():
            raise ModelInputError(
                f"Numeric feature '{feature}' cannot contain null values."
            )

    return frame


def _schema(definition: dict[str, Any]) -> tuple[list[str], list[str]]:
    if "schema_file" in definition:
        schema = _load_json(definition["schema_file"])
        return list(schema["features"]), list(schema["categorical_features"])

    metadata = _load_json(definition["metadata_file"])
    return (
        list(metadata["feature_columns"]),
        list(metadata["categorical_columns"]),
    )


@lru_cache(maxsize=1)
def _legacy_lightgbm() -> Any:
    definition = _definition("hm_legacy_lightgbm")
    _ensure_ready(definition)
    return joblib.load(_path(definition["artifact"]))


@lru_cache(maxsize=4)
def _catboost_model(model_id: str) -> Any:
    from catboost import CatBoostClassifier, CatBoostRegressor

    definition = _definition(model_id)
    _ensure_ready(definition)
    if model_id in {"hm_demand_lapse_proxy", "m2_inventory_risk"}:
        model: Any = CatBoostClassifier()
    else:
        model = CatBoostRegressor()
    model.load_model(str(_path(definition["artifact"])))
    return model


@lru_cache(maxsize=1)
def _m5_bundle() -> tuple[Any, Any]:
    import xgboost as xgb

    definition = _definition("m5_walmart_demand_benchmark")
    _ensure_ready(definition)
    model = xgb.XGBRegressor()
    model.load_model(str(_path(definition["artifact"])))
    encoder = joblib.load(_path(definition["encoder"]))
    return model, encoder


@lru_cache(maxsize=1)
def _bpr_bundle() -> tuple[Any, pd.DataFrame, pd.DataFrame]:
    import torch

    definition = _definition("hm_bpr_recommender")
    _ensure_ready(definition)
    # `weights_only=True` rejects arbitrary pickle globals from model files.
    payload = torch.load(
        _path(definition["artifact"]),
        map_location="cpu",
        weights_only=True,
    )
    state_dict = payload["state_dict"]
    if {"user.weight", "item.weight"} - set(state_dict):
        raise ModelUnavailableError("BPR artifact does not contain embedding weights.")

    users = pd.read_parquet(_path(definition["user_map"]))
    items = pd.read_parquet(_path(definition["item_map"]))
    return state_dict, users, items


def _predict_legacy_lightgbm(records: list[dict[str, Any]]) -> list[dict[str, float]]:
    model = _legacy_lightgbm()
    features = list(model.feature_name_)
    categorical = features[:6]
    frame = _frame(records, features, categorical)
    trained_categories = model.booster_.pandas_categorical

    for feature, categories in zip(categorical, trained_categories):
        # Historical source data can contain a category that was absent from
        # the fitted sample (for example a newly introduced product type).
        # LightGBM supports a missing categorical value; using that native
        # handling retains model inference and never substitutes a formula.
        known_values = frame[feature].where(frame[feature].isin(categories))
        frame[feature] = pd.Categorical(known_values, categories=categories)

    predictions = np.maximum(model.predict(frame), 0)
    return [{"predicted_next_week_units": float(value)} for value in predictions]


def _predict_catboost(
    model_id: str,
    records: list[dict[str, Any]],
) -> list[dict[str, float]]:
    definition = _definition(model_id)
    features, categorical = _schema(definition)
    frame = _frame(records, features, categorical)
    model = _catboost_model(model_id)

    if model_id in {"hm_demand_lapse_proxy", "m2_inventory_risk"}:
        probabilities = model.predict_proba(frame)[:, 1]
        key = "risk_probability"
        return [{key: float(value)} for value in probabilities]

    predictions = np.maximum(model.predict(frame), 0)
    return [{"predicted_units": float(value)} for value in predictions]


def _predict_m5(records: list[dict[str, Any]]) -> list[dict[str, float]]:
    definition = _definition("m5_walmart_demand_benchmark")
    features = list(_load_json(definition["schema_file"]))
    preprocessing = _load_json(definition["preprocessing_file"])
    categorical = list(preprocessing["categorical_columns"])
    frame = _frame(records, features, categorical)
    model, encoder = _m5_bundle()

    try:
        encoded = encoder.transform(frame[categorical])
    except Exception as exc:
        raise ModelInputError(f"Could not encode M5 categories: {exc}") from exc

    encoded_frame = pd.DataFrame(
        np.asarray(encoded),
        columns=categorical,
        index=frame.index,
    )
    numeric_features = [
        feature for feature in features if feature not in set(categorical)
    ]
    frame = pd.concat(
        [encoded_frame, frame.loc[:, numeric_features]],
        axis=1,
    ).loc[:, features]
    prediction = np.maximum(model.predict(frame.astype("float32")), 0)
    return [{"predicted_daily_units": float(value)} for value in prediction]


def predict(model_id: str, records: list[dict[str, Any]]) -> dict[str, Any]:
    """Make schema-validated predictions from a trained artifact."""

    definition = _definition(model_id)
    _ensure_ready(definition)

    if model_id == "hm_legacy_lightgbm":
        predictions = _predict_legacy_lightgbm(records)
    elif model_id in {
        "hm_demand_catboost",
        "hm_demand_lapse_proxy",
        "m2_inventory_risk",
        "m6_price_promotion_response",
    }:
        predictions = _predict_catboost(model_id, records)
    elif model_id == "m5_walmart_demand_benchmark":
        predictions = _predict_m5(records)
    elif model_id == "hm_bpr_recommender":
        raise ModelInputError(
            "Use the recommender endpoint for hm_bpr_recommender."
        )
    else:
        raise ModelUnavailableError(
            f"No serving adapter is available for {definition['name']}."
        )

    return {
        "model_id": model_id,
        "model_name": definition["name"],
        "research_only": not definition["production_approved"],
        "predictions": predictions,
    }


def recommend(
    customer_id: str,
    limit: int = 10,
    candidate_article_ids: list[str] | None = None,
) -> dict[str, Any]:
    """Rank known H&M articles for a known H&M customer identifier."""

    if not customer_id.strip():
        raise ModelInputError("customer_id cannot be empty.")
    if not 1 <= limit <= 100:
        raise ModelInputError("limit must be between 1 and 100.")

    import torch

    state_dict, users, items = _bpr_bundle()
    user_matches = users[users["customer_id"].astype(str) == customer_id]
    if user_matches.empty:
        raise ModelInputError("customer_id is not represented in the trained BPR model.")

    candidates = items
    if candidate_article_ids is not None:
        ids = {str(article_id) for article_id in candidate_article_ids}
        candidates = items[items["article_id"].astype(str).isin(ids)]
        if candidates.empty:
            raise ModelInputError(
                "None of the candidate_article_ids are represented in the trained model."
            )

    user_index = int(user_matches.iloc[0]["model_index"])
    item_indices = torch.tensor(
        candidates["model_index"].to_numpy(), dtype=torch.long
    )
    user_embedding = state_dict["user.weight"][user_index]
    item_embeddings = state_dict["item.weight"][item_indices]
    scores = torch.mv(item_embeddings, user_embedding)
    selected = min(limit, len(candidates))
    values, positions = torch.topk(scores, k=selected)

    recommendations = []
    for value, position in zip(values.tolist(), positions.tolist()):
        article_id = candidates.iloc[position]["article_id"]
        recommendations.append(
            {"article_id": str(article_id), "ranking_score": float(value)}
        )

    return {
        "model_id": "hm_bpr_recommender",
        "research_only": True,
        "customer_id": customer_id,
        "recommendations": recommendations,
    }
