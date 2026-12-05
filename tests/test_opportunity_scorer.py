from app.trend_intelligence.opportunity_scorer import (
    score_commercial_opportunities,
)


def _product():
    return {
        "product": "Cotton T-shirt",
        "category": "Tops",
        "historical_units_sold": 100,
        "projected_gross_margin_percent": 60,
        "component_scores": {
            "gross_margin": 80,
            "competitor_demand": 60,
        },
    }


def _score(classified_signals):
    return score_commercial_opportunities(
        ranked_products=[_product()],
        forecasts={"forecasts": [{"product": "Cotton T-shirt", "forecast_units": 30}]},
        customer_insights=[
            {"preference": "Breathable fabrics", "interest_level": "High"}
        ],
        classified_signals=classified_signals,
    )[0]


def test_explanation_summarizes_rank_and_editorial_evidence():
    result = _score([
        {
            "source_name": "Fashion Journal",
            "classifications": {"categories": ["tops"]},
        }
    ])

    assert result["overall_score"] is not None
    assert result["scoring_coverage_percent"] == 100
    assert "Overall score" in result["explanation"]
    assert "customer preference alignment" in result["explanation"]
    assert "1 classified editorial signal(s)" in result["explanation"]
    assert "does not establish consumer demand" in result["explanation"]


def test_explanation_discloses_missing_trend_evidence():
    result = _score([])

    assert result["component_scores"]["trend_alignment"] is None
    assert "editorial trend alignment" in result["explanation"]
    assert "No score was available" in result["explanation"]


def test_explanation_handles_no_available_component_scores():
    product = _product()
    product["component_scores"] = {"gross_margin": None, "competitor_demand": None}
    result = score_commercial_opportunities(
        ranked_products=[product],
        forecasts={"forecasts": []},
        customer_insights=[],
        classified_signals=[],
    )[0]

    assert result["overall_score"] is None
    assert result["scoring_coverage_percent"] == 0
    assert result["explanation"] == (
        "No component evidence was available to calculate an overall score."
    )
