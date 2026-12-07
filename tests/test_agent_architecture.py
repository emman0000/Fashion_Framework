"""Tests for the provider-neutral chat tool boundary."""

from app.services.agent_service import (
    BUSINESS_TOOLS,
    CUSTOMER_TOOLS,
    TOOL_REGISTRY,
    _experience_configuration,
)


def _tool_names(tools):
    return {tool["function"]["name"] for tool in tools}


def test_business_chat_exposes_real_model_and_data_boundary_tools():
    names = _tool_names(BUSINESS_TOOLS)
    assert {
        "generate_demand_forecast",
        "generate_article_demand_forecast",
        "evaluate_and_rank_products",
        "analyse_inventory",
    }.issubset(names)
    assert "recommend_customer_products" not in names


def test_customer_chat_exposes_the_trained_recommender():
    names = _tool_names(CUSTOMER_TOOLS)
    assert "recommend_customer_products" in names
    assert "generate_demand_forecast" not in names


def test_router_configuration_and_registry_are_valid():
    system, tools = _experience_configuration("stockline")
    assert "unified synthetic research data" in system
    assert "recommend_customer_products" in _tool_names(tools)
    assert set(TOOL_REGISTRY) >= {
        "generate_demand_forecast",
        "recommend_customer_products",
    }
