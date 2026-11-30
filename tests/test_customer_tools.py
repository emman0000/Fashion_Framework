from app.tools.customer_tools import recommend_customer_products


def _market_data():
    return {
        "metadata": {"dataset_type": "simulated"},
        "historical_sales": [
            {
                "product": "Cotton T-shirt",
                "category": "Tops",
                "average_selling_price": 18,
                "average_unit_cost": 8,
                "units_sold": 850,
            },
            {
                "product": "Linen shirt",
                "category": "Tops",
                "average_selling_price": 32,
                "average_unit_cost": 15,
                "units_sold": 620,
            },
            {
                "product": "Summer dress",
                "category": "Dresses",
                "average_selling_price": 42,
                "average_unit_cost": 20,
                "units_sold": 390,
            },
        ],
        "competitor_products": [],
        "supplier_catalog": [
            {"product": "Cotton T-shirt", "unit_cost": 8, "minimum_order_quantity": 10, "lead_time_days": 7},
            {"product": "Linen shirt", "unit_cost": 15, "minimum_order_quantity": 10, "lead_time_days": 7},
            {"product": "Summer dress", "unit_cost": 20, "minimum_order_quantity": 10, "lead_time_days": 7},
        ],
        "business": {"target_gross_margin_percent": 50},
    }


def test_customer_recommendations_match_explicit_material_and_filters(monkeypatch):
    monkeypatch.setattr(
        "app.tools.customer_tools.load_market_data",
        _market_data,
    )

    result = recommend_customer_products(
        preferences="breathable fabric",
        category="tops",
        budget_max=20,
    )

    assert result["status"] == "success"
    assert result["recommendation_count"] == 1
    assert result["recommendations"][0]["product"] == "Cotton T-shirt"
    assert result["recommendations"][0]["matched_preferences"] == ["cotton"]
    assert result["recommendations"][0]["commercial_context"]["business_rank"] == 1
    assert result["recommendations"][0]["commercial_context"]["overall_score"] is not None
    assert "not live prices" in result["limitations"][1]


def test_customer_recommendations_disclose_no_matches(monkeypatch):
    monkeypatch.setattr(
        "app.tools.customer_tools.load_market_data",
        _market_data,
    )

    result = recommend_customer_products(
        category="outerwear",
        budget_max=50,
    )

    assert result["status"] == "success"
    assert result["recommendations"] == []
    assert result["recommendation_count"] == 0


def test_customer_recommendations_reject_invalid_limits():
    result = recommend_customer_products(limit=0)

    assert result == {
        "status": "error",
        "message": "limit must be between 1 and 20.",
    }
