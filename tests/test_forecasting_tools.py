"""Tests for agent tools that expose trained demand-model output."""

from unittest.mock import patch

from app.tools import agent_tools


def test_demand_forecast_returns_the_trained_model_summary():
    forecast = {
        "forecast_type": "trained_article_demand_model",
        "forecast_horizon_days": 7,
        "total_predicted_units": 123.4,
    }
    planning = {
        "forecast": forecast,
        "replenishment": {"top_demand_articles": [{"product": "Article A"}]},
    }

    with patch.object(agent_tools, "get_demand_planning", return_value=planning):
        result = agent_tools.generate_demand_forecast(horizon_days=7)

    assert result["forecast_type"] == "trained_article_demand_model"
    assert result["total_predicted_units"] == 123.4
    assert result["top_articles"] == [{"product": "Article A"}]


def test_demand_forecast_rejects_a_horizon_the_model_cannot_predict():
    result = agent_tools.generate_demand_forecast(horizon_days=30)

    assert "error" in result
    assert "7-day" in result["error"]


def test_article_forecast_uses_the_trained_article_model():
    expected_result = {
        "status": "success",
        "forecast_type": "trained_article_demand_model",
        "article_id": "0194242050",
        "predicted_units": 0.05,
        "model": "LightGBM article-demand forecaster",
    }

    with patch.object(
        agent_tools,
        "predict_article_demand",
        return_value=expected_result,
    ) as mock_prediction:
        result = agent_tools.generate_article_demand_forecast("0194242050")

    assert result == expected_result
    mock_prediction.assert_called_once_with("0194242050")


def test_article_forecast_rejects_empty_article_id():
    with patch.object(agent_tools, "predict_article_demand") as mock_prediction:
        result = agent_tools.generate_article_demand_forecast(" ")

    assert result["status"] == "error"
    mock_prediction.assert_not_called()


def test_article_forecast_never_substitutes_a_formula_when_features_are_missing():
    with patch.object(
        agent_tools,
        "predict_article_demand",
        side_effect=FileNotFoundError("weekly_article_features.parquet"),
    ):
        result = agent_tools.generate_article_demand_forecast("0194242050")

    assert result["status"] == "unavailable"
    assert "predicted_units" not in result
