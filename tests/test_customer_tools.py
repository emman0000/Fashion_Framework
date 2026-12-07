"""Tests for trained-recommender customer tooling."""

from unittest.mock import patch

from app.tools.customer_tools import recommend_customer_products


def test_customer_recommendations_use_the_trained_recommender_service():
    model_result = {
        "status": "success",
        "profile_id": "profile-02",
        "recommendation_model": "trained_bpr_customer_product_recommender",
        "recommendations": [{"product": "Article A"}],
        "limitations": ["Historical profile only."],
    }

    with patch(
        "app.tools.customer_tools.get_recommendations",
        return_value=model_result,
    ) as mock_recommendations:
        result = recommend_customer_products(
            preferences="relaxed style",
            category="Dresses",
            budget_max=20,
            limit=4,
            research_profile="profile-02",
        )

    mock_recommendations.assert_called_once_with(
        profile_id="profile-02",
        limit=4,
        category="Dresses",
    )
    assert result["recommendation_model"] == "trained_bpr_customer_product_recommender"
    assert result["recommendations"] == [{"product": "Article A"}]
    assert result["research_profile"] == "profile-02"


def test_customer_recommendations_reject_invalid_limits():
    result = recommend_customer_products(limit=0)

    assert result == {
        "status": "error",
        "message": "limit must be between 1 and 20.",
    }


def test_customer_recommendations_reject_invalid_budget():
    result = recommend_customer_products(budget_max=-1)

    assert result == {
        "status": "error",
        "message": "budget_max cannot be negative.",
    }
