"""Contract tests for serving registered trained model artifacts."""

from types import SimpleNamespace

from fastapi.testclient import TestClient
import numpy as np
import pandas as pd

from app.main import app
from app.services import model_service


def _hm_record() -> dict[str, object]:
    return {
        "product_type_name": "Dress",
        "product_group_name": "Garment Full body",
        "department_name": "Dresses",
        "index_group_name": "Ladieswear",
        "colour_group_name": "Black",
        "garment_group_name": "Dresses Ladies",
        "demand_current_week": 10,
        "demand_lag_1": 9,
        "demand_lag_2": 8,
        "demand_lag_4": 7,
        "demand_lag_8": 6,
        "demand_lag_13": 5,
        "demand_avg_4w": 8.5,
        "demand_avg_8w": 7.5,
        "demand_avg_13w": 6.5,
        "average_price": 19.99,
        "article_age_weeks": 52,
        "week_of_year": 12,
        "month": 3,
    }


def test_model_catalog_reports_registered_artifacts():
    with TestClient(app) as client:
        response = client.get("/api/models")

    assert response.status_code == 200
    models = {model["model_id"]: model for model in response.json()["models"]}
    assert models["hm_legacy_lightgbm"]["serving_status"] == "ready"
    assert models["m2_inventory_risk"]["status"] == "research_only"
    assert models["m4_editorial_trend_classifier"]["serving_status"] == "awaiting_training"


def test_joblib_hm_model_serves_a_valid_feature_record():
    with TestClient(app) as client:
        response = client.post(
            "/api/models/hm_legacy_lightgbm/predict",
            json={"records": [_hm_record()]},
        )

    assert response.status_code == 200
    prediction = response.json()["predictions"][0]["predicted_next_week_units"]
    assert prediction >= 0


def test_hm_demand_response_is_the_loaded_model_prediction(monkeypatch):
    """A unique estimator output must reach the API adapter unchanged.

    This guards against silently replacing the registered LightGBM model with
    a baseline, mean, or hand-written demand formula.
    """

    class SentinelLightGBM:
        feature_name_ = list(_hm_record())
        booster_ = SimpleNamespace(
            pandas_categorical=[
                ["Dress"],
                ["Garment Full body"],
                ["Dresses"],
                ["Ladieswear"],
                ["Black"],
                ["Dresses Ladies"],
            ]
        )

        def predict(self, frame):
            assert list(frame.columns) == self.feature_name_
            return np.array([37.25])

    monkeypatch.setattr(
        model_service,
        "_legacy_lightgbm",
        lambda: SentinelLightGBM(),
    )

    response = model_service.predict("hm_legacy_lightgbm", [_hm_record()])

    assert response["predictions"] == [{"predicted_next_week_units": 37.25}]


def test_model_schema_exposes_the_joblib_feature_contract():
    with TestClient(app) as client:
        response = client.get("/api/models/hm_legacy_lightgbm/schema")

    assert response.status_code == 200
    schema = response.json()
    assert schema["required_features"][0] == "product_type_name"
    assert len(schema["required_features"]) == 19


def test_model_endpoint_rejects_incomplete_feature_records():
    with TestClient(app) as client:
        response = client.post(
            "/api/models/hm_legacy_lightgbm/predict",
            json={"records": [{"demand_current_week": 10}]},
        )

    assert response.status_code == 422
    assert "Missing required features" in response.json()["detail"]


def test_m5_xgboost_model_serves_a_schema_valid_record():
    record = {
        "item_id": "FOODS_1_001",
        "dept_id": "FOODS_1",
        "cat_id": "FOODS",
        "store_id": "CA_1",
        "state_id": "CA",
        "weekday": "Monday",
        "event_name_1": "NoEvent",
        "month": 1,
        "year": 2016,
        "snap_CA": 0,
        "snap_TX": 0,
        "snap_WI": 0,
        "lag_1": 2,
        "lag_7": 2,
        "lag_28": 2,
        "rolling_mean_28": 2,
    }

    with TestClient(app) as client:
        response = client.post(
            "/api/models/m5_walmart_demand_benchmark/predict",
            json={"records": [record]},
        )

    assert response.status_code == 200
    assert response.json()["predictions"][0]["predicted_daily_units"] >= 0


def test_m5_response_is_the_loaded_model_prediction(monkeypatch):
    """The M5 path must return the XGBoost output, not a demand formula."""

    class SentinelEncoder:
        def transform(self, frame):
            return np.zeros((len(frame), len(frame.columns)))

    class SentinelXGBoost:
        def predict(self, frame):
            assert frame.shape == (1, 16)
            return np.array([41.75])

    monkeypatch.setattr(
        model_service,
        "_m5_bundle",
        lambda: (SentinelXGBoost(), SentinelEncoder()),
    )
    record = {
        "item_id": "FOODS_1_001",
        "dept_id": "FOODS_1",
        "cat_id": "FOODS",
        "store_id": "CA_1",
        "state_id": "CA",
        "weekday": "Monday",
        "event_name_1": "NoEvent",
        "month": 1,
        "year": 2016,
        "snap_CA": 0,
        "snap_TX": 0,
        "snap_WI": 0,
        "lag_1": 2,
        "lag_7": 2,
        "lag_28": 2,
        "rolling_mean_28": 2,
    }

    response = model_service.predict("m5_walmart_demand_benchmark", [record])

    assert response["predictions"] == [{"predicted_daily_units": 41.75}]


def test_bpr_recommender_serves_a_known_training_customer():
    users = pd.read_parquet(
        "models/artifacts/hm/hm_bpr_user_map.parquet",
    )
    customer_id = str(users.iloc[0]["customer_id"])

    with TestClient(app) as client:
        response = client.post(
            "/api/models/hm-bpr-recommender/recommend",
            json={"customer_id": customer_id, "limit": 3},
        )

    assert response.status_code == 200
    recommendations = response.json()["recommendations"]
    assert len(recommendations) == 3
    assert all("article_id" in item for item in recommendations)


def test_bpr_ranking_uses_embedding_scores_not_a_static_recommendation(monkeypatch):
    """A controlled embedding ranking proves the BPR score controls output."""

    import torch

    state_dict = {
        "user.weight": torch.tensor([[1.0, 0.0]]),
        "item.weight": torch.tensor([[0.2, 0.0], [0.9, 0.0]]),
    }
    users = pd.DataFrame([{"customer_id": "sentinel-user", "model_index": 0}])
    items = pd.DataFrame(
        [
            {"article_id": "lower-score", "model_index": 0},
            {"article_id": "higher-score", "model_index": 1},
        ]
    )
    monkeypatch.setattr(
        model_service,
        "_bpr_bundle",
        lambda: (state_dict, users, items),
    )

    response = model_service.recommend("sentinel-user", limit=2)

    assert [item["article_id"] for item in response["recommendations"]] == [
        "higher-score",
        "lower-score",
    ]
