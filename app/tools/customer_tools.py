"""Deterministic customer-facing product discovery tools."""

from typing import Any

from app.tools.data_loader import load_market_data
from app.tools.product_evaluator import evaluate_products, rank_products


PREFERENCE_ALIASES = {
    "breathable": {"cotton", "linen"},
    "breathable fabrics": {"cotton", "linen"},
    "hot weather": {"cotton", "linen"},
    "summer": {"cotton", "linen"},
}


def recommend_customer_products(
    preferences: str = "",
    category: str | None = None,
    budget_max: float | None = None,
    limit: int = 5,
) -> dict[str, Any]:
    """Return product options supported by the supplied customer dataset.

    Matching is based on explicit product/category names and a small set of
    documented material aliases. This tool does not claim live stock, sizing,
    colour, fit, or current pricing.
    """
    if limit < 1 or limit > 20:
        return {
            "status": "error",
            "message": "limit must be between 1 and 20.",
        }
    if budget_max is not None and budget_max < 0:
        return {
            "status": "error",
            "message": "budget_max cannot be negative.",
        }

    data = load_market_data()
    commercial_rankings = rank_products(evaluate_products(data))
    commercial_by_product = {
        item["product"]: item
        for item in commercial_rankings
    }
    normalized_category = (category or "").strip().lower()
    normalized_preferences = (preferences or "").strip().lower()
    requested_terms = set()

    for phrase, aliases in PREFERENCE_ALIASES.items():
        if phrase in normalized_preferences:
            requested_terms.update(aliases)

    # Keep directly named materials and product types as explicit terms.
    for term in ("cotton", "linen", "t-shirt", "shirt", "trousers", "dress", "co-ord"):
        if term in normalized_preferences:
            requested_terms.add(term.replace("-", " "))

    recommendations = []
    for sale in data.get("historical_sales", []):
        product_name = str(sale.get("product", ""))
        product_category = str(sale.get("category", ""))
        product_text = (
            f"{product_name} {product_category}"
            .lower()
            .replace("-", " ")
        )
        padded_product_text = f" {product_text} "

        if normalized_category and normalized_category not in product_category.lower():
            continue

        price = float(sale.get("average_selling_price", 0))
        if budget_max is not None and price > budget_max:
            continue

        matched_terms = sorted(
            term
            for term in requested_terms
            if f" {term} " in padded_product_text
        )
        commercial = commercial_by_product.get(product_name)
        recommendations.append({
            "product_id": str(sale.get("product_id") or product_name),
            "product": product_name,
            "category": product_category,
            "reference_price": price,
            "price_basis": "simulated historical average selling price",
            "historical_units_sold": int(sale.get("units_sold", 0)),
            "matched_preferences": matched_terms,
            "match_basis": "explicit product/category names and documented material aliases",
            "commercial_context": (
                {
                    "business_rank": commercial["rank"],
                    "overall_score": commercial["overall_score"],
                    "component_scores": commercial["component_scores"],
                    "scoring_coverage_percent": commercial[
                        "scoring_coverage_percent"
                    ],
                    "explanation": commercial["explanation"],
                }
                if commercial else None
            ),
        })

    recommendations.sort(
        key=lambda item: (
            len(item["matched_preferences"]),
            item["historical_units_sold"],
            -item["reference_price"],
        ),
        reverse=True,
    )
    recommendations = recommendations[:limit]

    return {
        "status": "success",
        "dataset_type": data.get("metadata", {}).get("dataset_type", "unknown"),
        "filters": {
            "preferences": preferences,
            "category": category,
            "budget_max": budget_max,
        },
        "recommendation_count": len(recommendations),
        "recommendations": recommendations,
        "limitations": [
            "The market dataset is simulated.",
            "Reference prices are historical sample values, not live prices.",
            "Stock availability, sizes, colours, fit and detailed materials are not provided.",
            "A missing preference match means the dataset lacks evidence; it does not mean the item is unsuitable.",
            "Commercial scores describe simulated business performance, not personal style suitability.",
        ],
    }
