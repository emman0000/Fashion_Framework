"""End-to-end tests for Stockline's deterministic backend contracts."""

from fastapi.testclient import TestClient

from app.main import app
from app.services.agent_service import LlmProviderUnavailableError


def test_dashboard_product_inventory_and_collection_interfaces_align():
    """Verify the frontend-facing backend workflow without an LLM credential."""

    with TestClient(app) as client:
        health = client.get("/health")
        status = client.get("/api/status")
        dashboard = client.get("/api/dashboard?horizon_days=7")
        products = client.get("/api/products")
        inventory = client.get("/api/inventory?horizon_days=7")
        collection = client.get("/api/collection")
        trends = client.get("/api/trends")
        catalogue_search = client.get("/api/catalogue/search?q=jadd%20skiny%20denim")

    assert health.status_code == 200
    assert health.json()["status"] == "healthy"
    assert status.status_code == 200
    assert status.json()["status"] == "online"

    assert dashboard.status_code == 200
    assert products.status_code == 200
    assert inventory.status_code == 200
    assert collection.status_code == 200
    assert trends.status_code == 200
    assert catalogue_search.status_code == 200

    dashboard_payload = dashboard.json()["payload"]
    product_payload = products.json()["payload"]
    inventory_payload = inventory.json()["payload"]
    collection_payload = collection.json()["payload"]

    rankings = product_payload["rankings"]
    assert rankings
    assert dashboard_payload["products"] == rankings
    assert dashboard_payload["summary"]["top_product"] == rankings[0]

    inventory_result = inventory_payload["replenishment"]
    dashboard_inventory = dashboard_payload["inventory"]
    assert dashboard_inventory == inventory_result
    assert inventory_payload["forecast"]["forecast_horizon_days"] == 7
    assert inventory_result["forecast_horizon_days"] == 7

    assert {
        product["product"] for product in collection_payload["products"]
    } == {product["product"] for product in rankings}
    assert dashboard_payload["metrics"]["articles_forecasted"] >= len(rankings)
    assert all("predicted_next_week_units" in product for product in rankings)
    assert (
        collection_payload["personalised_recommendations"]["recommendation_model"]
        == "trained_customer_article_recommender"
    )
    assert collection_payload["personalised_recommendations"]["recommendations"]
    search_payload = catalogue_search.json()["payload"]
    assert search_payload["results"]
    assert "Jade" in search_payload["results"][0]["product"]


def test_chat_reports_missing_credential_without_attempting_a_model_call(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)

    with TestClient(app) as client:
        response = client.post(
            "/api/chat/customer",
            json={"user_id": "test-user", "message": "Suggest a shirt"},
        )

    assert response.status_code == 503
    assert "GROQ_API_KEY" in response.json()["detail"]


def test_chat_reports_a_retryable_provider_outage(monkeypatch):
    """Temporary model-provider failures must not appear as application 500s."""

    async def unavailable(**_kwargs):
        raise LlmProviderUnavailableError("The AI provider is temporarily busy.")

    monkeypatch.setattr("app.api.routes.send_message", unavailable)

    with TestClient(app) as client:
        response = client.post(
            "/api/chat",
            json={"user_id": "test-user", "message": "Suggest a shirt"},
        )

    assert response.status_code == 503
    assert "temporarily busy" in response.json()["detail"]
