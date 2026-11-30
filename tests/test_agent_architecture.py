from app.agents.business_agent import business_agent
from app.agents.customer_agent import customer_agent
from app.agents.stockline_router import stockline_router


def test_router_exposes_customer_and_business_agents():
    assert {agent.name for agent in stockline_router.sub_agents} == {
        "customer_agent",
        "business_agent",
    }


def test_customer_agent_has_product_and_trend_tools():
    tool_names = {tool.__name__ for tool in customer_agent.tools}

    assert "recommend_customer_products" in tool_names
    assert "search_fashion_knowledge" in tool_names
    assert "customer_research_agent" in {
        agent.name for agent in customer_agent.sub_agents
    }


def test_business_agent_delegates_to_domain_specialists():
    specialist_names = {agent.name for agent in business_agent.sub_agents}

    assert {
        "product_intelligence_agent",
        "trend_research_agent",
        "demand_forecasting_agent",
        "inventory_management_agent",
        "risk_management_agent",
        "supplier_intelligence_agent",
        "purchasing_optimisation_agent",
    }.issubset(specialist_names)
