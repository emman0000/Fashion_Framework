"""Customer discovery tools backed by the trained recommender artifact."""

from __future__ import annotations

from app.services.thelook_data_service import get_recommendations, get_research_profiles


def recommend_customer_products(
    preferences: str = "",
    category: str | None = None,
    budget_max: float | None = None,
    limit: int = 5,
    research_profile: str = "profile-01",
) -> dict:
    """Rank catalogue products with the trained customer/product recommender.

    The trained model represents anonymised synthetic shopper profiles. It
    must not be represented as personalisation for a newly created app user.
    """

    if not 1 <= limit <= 20:
        return {"status": "error", "message": "limit must be between 1 and 20."}
    if budget_max is not None and budget_max < 0:
        return {"status": "error", "message": "budget_max cannot be negative."}

    valid_profiles = {profile["profile_id"] for profile in get_research_profiles()}
    resolved_profile = research_profile if research_profile in valid_profiles else "profile-01"
    result = get_recommendations(
        profile_id=resolved_profile,
        limit=limit,
        category=category,
    )
    return {
        "status": result["status"],
        "dataset_type": "unified_synthetic_ecommerce_research",
        "filters": {
            "preferences": preferences,
            "category": category,
            "budget_max": budget_max,
        },
        "research_profile": result["profile_id"],
        "recommendation_model": result["recommendation_model"],
        "recommendation_count": len(result["recommendations"]),
        "recommendations": result["recommendations"],
        "limitations": result["limitations"] + [
            "Stated preferences and budget are conversation context; the current trained recommender ranks synthetic-profile interactions and can only apply a supplied category filter.",
        ],
    }
