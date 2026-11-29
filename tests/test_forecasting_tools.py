
from unittest.mock import patch

from app.tools import agent_tools


def test_stockline_demand_forecast_uses_baseline():
    fake_market_data = {"products": []}
    expected_result = {
        "forecast_type": "simulated_historical_baseline",
        "horizon_days": 30,
    }

    with (
        patch.object(agent_tools, "load_market_data", return_value=fake_market_data),
        patch.object(agent_tools, "forecast_demand", return_value=expected_result) as mock_forecast,
    ):
        result = agent_tools.generate_demand_forecast(horizon_days=30)

    assert result == expected_result
    mock_forecast.assert_called_once_with(
        market_data=fake_market_data,
        horizon_days=30,
    )


def test_stockline_forecast_rejects_invalid_horizon():
    result = agent_tools.generate_demand_forecast(horizon_days=500)

    assert "error" in result


def test_hm_benchmark_uses_separate_model():
    expected_result = {
        "status": "success",
        "forecast_type": "hm_historical_benchmark",
        "article_id": "0194242050",
        "predicted_units": 0.05,
        "model": "LightGBM",
        "model_version": "hm_demand_v1",
    }

    with patch.object(
        agent_tools,
        "predict_article_demand",
        return_value=expected_result,
    ) as mock_prediction:
        result = agent_tools.generate_hm_benchmark_forecast("0194242050")

    assert result == expected_result
    mock_prediction.assert_called_once_with("0194242050")


def test_hm_benchmark_rejects_empty_article_id():
    with patch.object(agent_tools, "predict_article_demand") as mock_prediction:
        result = agent_tools.generate_hm_benchmark_forecast(" ")

    assert result["status"] == "error"
    mock_prediction.assert_not_called()
