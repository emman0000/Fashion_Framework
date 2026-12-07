"""Tests for agent tools that expose trained demand-model output."""

from unittest.mock import patch

from app.tools import agent_tools


def test_demand_forecast_returns_the_trained_model_summary():
    forecast = {
        "forecast_type": "trained_product_demand_model",
        "forecast_horizon_days": 7,
        "total_predicted_units": 123.4,
    }
    planning = {
        "forecast": forecast,
        "replenishment": {"top_demand_articles": [{"product": "Article A"}]},
    }

    with patch.object(agent_tools, "get_demand_planning", return_value=planning):
        result = agent_tools.generate_demand_forecast(horizon_days=7)

    assert result["forecast_type"] == "trained_product_demand_model"
    assert result["total_predicted_units"] == 123.4
    assert result["top_products"] == [{"product": "Article A"}]


def test_demand_forecast_rejects_a_horizon_the_model_cannot_predict():
    result = agent_tools.generate_demand_forecast(horizon_days=30)

    assert "error" in result
    assert "7-day" in result["error"]


def test_product_forecast_uses_the_trained_product_model():
    expected_result = {
        "status": "success",
        "prediction": {"product_id": "123", "predicted_next_week_units": 0.05},
        "model": "LightGBM product-demand forecaster",
    }

    with patch.object(
        agent_tools,
        "predict_product_demand",
        return_value=expected_result,
    ) as mock_prediction:
        result = agent_tools.generate_article_demand_forecast("123")

    assert result == expected_result
    mock_prediction.assert_called_once_with("123")


def test_product_forecast_rejects_empty_product_id():
    with patch.object(agent_tools, "predict_product_demand") as mock_prediction:
        result = agent_tools.generate_article_demand_forecast(" ")

    assert result["status"] == "error"
    mock_prediction.assert_not_called()


def test_product_forecast_never_substitutes_a_formula_when_artifacts_are_missing():
    with patch.object(
        agent_tools,
        "predict_product_demand",
        side_effect=FileNotFoundError("latest_demand_features.parquet"),
    ):
        result = agent_tools.generate_article_demand_forecast("123")

    assert result["status"] == "unavailable"
    assert "prediction" not in result
