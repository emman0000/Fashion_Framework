"""ADK tools for commercial opportunity analysis."""

from typing import Any

from app.tools.agent_tools import (
    evaluate_and_rank_products,
    generate_demand_forecast,
)
from app.tools.data_loader import load_market_data
from app.trend_intelligence.opportunity_scorer import (
    score_commercial_opportunities,
)
from app.trend_intelligence.storage import load_signals


def analyse_commercial_opportunities(
    horizon_days: int = 30,
) -> dict[str, Any]:
    """Rank product opportunities using commercial and fashion evidence."""

    if not 1 <= horizon_days <= 365:
        return {
            "status": "error",
            "message": "horizon_days must be between 1 and 365.",
        }

    try:
        market_data = load_market_data()
        ranked_products = evaluate_and_rank_products()
        forecasts = generate_demand_forecast(horizon_days)
        signals = load_signals()

        classified_signals = [
            signal
            for signal in signals
            if signal.get("classification_status") == "classified"
            and isinstance(signal.get("classifications"), dict)
        ]

        opportunities = score_commercial_opportunities(
            ranked_products=ranked_products,
            forecasts=forecasts,
            customer_insights=market_data.get(
                "customer_insights", []
            ),
            classified_signals=classified_signals,
        )

        return {
            "status": "success",
            "dataset_type": market_data.get(
                "metadata", {}
            ).get("dataset_type", "unknown"),
            "forecast_horizon_days": horizon_days,
            "editorial_signals_considered": len(
                classified_signals
            ),
            "opportunity_count": len(opportunities),
            "opportunities": opportunities,
            "limitations": [
                "Commercial business data is simulated.",
                "Demand forecasts use the historical baseline method.",
                "Editorial signals indicate fashion attention, not proven sales demand.",
                "H&M research predictions are excluded from purchasing decisions.",
            ],
        }

    except (ValueError, KeyError, FileNotFoundError) as exc:
        return {
            "status": "error",
            "message": str(exc),
        }
