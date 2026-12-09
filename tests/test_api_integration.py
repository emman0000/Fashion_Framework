"""End-to-end tests for Stockline's deterministic backend contracts."""

from fastapi.testclient import TestClient

from app.main import app
from app.services.agent_service import LlmProviderUnavailableError
from app.services.voice_service import (
    KOKORO_VOICES,
    VoiceServiceError,
    _split_local_tts,
    full_speech_chunks,
    spoken_reply_excerpt,
)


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
        catalogue_search = client.get("/api/catalogue/search?q=calvin%20klien")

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
        == "trained_bpr_customer_product_recommender"
    )
    assert collection_payload["personalised_recommendations"]["recommendations"]
    search_payload = catalogue_search.json()["payload"]
    assert search_payload["results"]
    assert "Calvin" in search_payload["results"][0]["product"]


def test_chat_reports_missing_credential_without_attempting_a_model_call(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.delenv("GROQ_API_KEYS", raising=False)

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


def test_voice_turn_returns_the_grounded_response_before_local_tts(
    monkeypatch,
):
    """Voice transcription and grounded text must not wait for local speech."""

    async def grounded_response(**_kwargs):
        return {
            "experience": "business",
            "session_id": "voice-session",
            "response": "The demand model ranked the catalogue products.",
        }

    monkeypatch.setattr(
        "app.api.routes.transcribe_audio",
        lambda *_args, **_kwargs: "Which products have demand next week?",
    )
    monkeypatch.setattr("app.api.routes.send_message", grounded_response)

    with TestClient(app) as client:
        response = client.post(
            "/api/voice/turn/business",
            data={"user_id": "voice-test"},
            files={"audio": ("voice.wav", b"wav", "audio/wav")},
        )

    assert response.status_code == 200
    assert response.json()["transcript"] == "Which products have demand next week?"
    assert response.json()["speech_status"] == "speech_pending"
    assert response.json()["audio_base64"] is None


def test_voice_speech_renders_an_excerpt_separately(monkeypatch):
    """The optional local audio route remains bounded and has a safe error."""

    monkeypatch.setattr(
        "app.api.routes.synthesize_speech",
        lambda text, experience: {
            "audio_base64": f"spoken:{experience}:{text}",
            "audio_mime_type": "audio/wav",
        },
    )
    long_response = " ".join(["A useful Stockline sentence." for _ in range(30)])

    with TestClient(app) as client:
        response = client.post(
            "/api/voice/speech/customer",
            json={"text": long_response},
        )

    assert response.status_code == 200
    body = response.json()
    assert body["speech_status"] == "kokoro_local_tts"
    assert len(body["audio_base64"].removeprefix("spoken:customer:")) <= 180


def test_voice_speech_stream_returns_full_response_in_sentence_chunks(monkeypatch):
    monkeypatch.setattr(
        "app.api.routes.synthesize_speech",
        lambda text, experience: {
            "audio_base64": f"spoken:{experience}:{text}",
            "audio_mime_type": "audio/wav",
        },
    )
    text = "Anna is ready. This answer is streamed completely. Every sentence has its own audio."

    with TestClient(app) as client:
        response = client.post("/api/voice/speech/stream/customer", json={"text": text})

    assert response.status_code == 200
    events = [line for line in response.text.splitlines() if line]
    segments = [__import__("json").loads(line) for line in events if '"segment"' in line]
    assert " ".join(segment["text"] for segment in segments) == text
    assert __import__("json").loads(events[-1])["type"] == "done"


def test_kokoro_persona_voices_are_distinct_and_long_text_is_split():
    text = " ".join(["A concise sentence about Stockline." for _ in range(20)])

    chunks = _split_local_tts(text, limit=100)

    assert len(chunks) > 1
    assert all(len(chunk) <= 100 for chunk in chunks)
    assert " ".join(chunks) == text
    assert KOKORO_VOICES["customer"][0] != KOKORO_VOICES["business"][0]
    assert spoken_reply_excerpt(text).endswith(".")
    assert len(spoken_reply_excerpt(text)) <= 180
    assert len(full_speech_chunks(text, limit=100)) > 1
