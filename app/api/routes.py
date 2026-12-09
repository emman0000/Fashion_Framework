import json
from typing import Any

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from starlette.concurrency import run_in_threadpool

from app.config import llm_is_configured
from app.services.agent_service import (
    LlmConfigurationError,
    LlmProviderUnavailableError,
    send_message,
)
from app.services.intelligence_service import (
    get_business_dashboard,
    get_customer_collection,
    get_inventory_intelligence,
    get_replenishment_intelligence,
    get_product_intelligence,
    get_trend_intelligence,
)
from app.services.thelook_data_service import search_catalogue
from app.services.voice_service import (
    VoiceServiceError,
    full_speech_chunks,
    spoken_reply_excerpt,
    synthesize_speech,
    transcribe_audio,
)
from app.services.model_service import (
    ModelInputError,
    ModelNotFoundError,
    ModelUnavailableError,
    list_models,
    model_schema,
    predict,
    recommend,
)


router = APIRouter(prefix="/api", tags=["Stockline"])


class ChatRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=10000)
    session_id: str | None = None


class ChatResponse(BaseModel):
    experience: str
    session_id: str
    response: str


class SpeechRequest(BaseModel):
    """Text to speak after a voice turn has already delivered its answer."""

    text: str = Field(min_length=1, max_length=10_000)


class IntelligenceResponse(BaseModel):
    """Stable envelope for deterministic intelligence endpoints."""

    status: str
    payload: dict[str, Any]


class ServiceStatusResponse(BaseModel):
    status: str
    llm_configured: bool
    chat_available: bool


class ModelPredictionRequest(BaseModel):
    """Schema-validated feature records for a trained research model."""

    records: list[dict[str, Any]] = Field(min_length=1, max_length=1_000)


class RecommendationRequest(BaseModel):
    """Known H&M identifier and optional article set for BPR ranking."""

    customer_id: str = Field(min_length=1, max_length=128)
    limit: int = Field(default=10, ge=1, le=100)
    candidate_article_ids: list[str] | None = Field(default=None, max_length=10_000)


def _intelligence_response(payload: dict[str, Any]) -> IntelligenceResponse:
    return IntelligenceResponse(
        status=str(payload.get("status", "success")),
        payload=payload,
    )


@router.get("/status", response_model=ServiceStatusResponse)
async def service_status() -> ServiceStatusResponse:
    """Return non-sensitive runtime capability information."""

    configured = llm_is_configured()
    return ServiceStatusResponse(
        status="online",
        llm_configured=configured,
        chat_available=configured,
    )


@router.get("/models")
async def model_catalog() -> dict[str, Any]:
    """List trained-model artifacts and their backend serving readiness."""

    return list_models()


@router.get("/models/{model_id}/schema")
async def model_input_schema(model_id: str) -> dict[str, Any]:
    """Return the required feature fields before a model is called."""

    try:
        return model_schema(model_id)
    except ModelNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/models/{model_id}/predict")
async def model_prediction(
    model_id: str,
    request: ModelPredictionRequest,
) -> dict[str, Any]:
    """Run one of the schema-validated trained research models."""

    try:
        return predict(model_id, request.records)
    except ModelNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ModelInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/models/hm-bpr-recommender/recommend")
async def model_recommendations(
    request: RecommendationRequest,
) -> dict[str, Any]:
    """Rank H&M articles for a customer retained in the trained BPR model."""

    try:
        return recommend(
            customer_id=request.customer_id,
            limit=request.limit,
            candidate_article_ids=request.candidate_article_ids,
        )
    except ModelInputError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ModelUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/dashboard", response_model=IntelligenceResponse)
async def business_dashboard(
    horizon_days: int = Query(default=7, ge=1, le=365),
) -> IntelligenceResponse:
    """Return the composed business overview consumed by the frontend."""

    try:
        return _intelligence_response(get_business_dashboard(horizon_days))
    except (ValueError, KeyError, FileNotFoundError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/products", response_model=IntelligenceResponse)
async def product_intelligence() -> IntelligenceResponse:
    """Return real article rankings ordered by trained demand predictions."""

    try:
        return _intelligence_response(get_product_intelligence())
    except (ValueError, KeyError, FileNotFoundError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/catalogue/search", response_model=IntelligenceResponse)
async def catalogue_search(
    q: str = Query(min_length=2, max_length=200),
    limit: int = Query(default=20, ge=1, le=50),
) -> IntelligenceResponse:
    """Search unified catalogue records with typo tolerance."""

    try:
        return _intelligence_response(search_catalogue(q, limit))
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/inventory", response_model=IntelligenceResponse)
async def inventory_intelligence(
    horizon_days: int = Query(default=7, ge=1, le=365),
) -> IntelligenceResponse:
    """Return the trained one-week demand-planning interface."""

    try:
        return _intelligence_response(get_inventory_intelligence(horizon_days))
    except (ValueError, KeyError, FileNotFoundError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/trends", response_model=IntelligenceResponse)
async def trend_intelligence(
    horizon_weeks: int = Query(default=1, ge=1, le=4),
) -> IntelligenceResponse:
    """Return trained historical trend forecasts for a supported horizon."""

    try:
        return _intelligence_response(get_trend_intelligence(horizon_weeks))
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/replenishment", response_model=IntelligenceResponse)
async def replenishment_intelligence() -> IntelligenceResponse:
    """Return trained inventory outputs sharing the catalogue product IDs."""

    try:
        return _intelligence_response(get_replenishment_intelligence())
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.get("/collection", response_model=IntelligenceResponse)
async def customer_collection() -> IntelligenceResponse:
    """Return customer-safe product records for catalogue views."""

    try:
        return _intelligence_response(get_customer_collection())
    except (ValueError, KeyError, FileNotFoundError) as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/chat", response_model=ChatResponse)
async def stockline_chat(request: ChatRequest):
    """Route a conversation to the customer or business agent automatically."""
    try:
        return await send_message(
            experience="stockline",
            user_id=request.user_id,
            message=request.message,
            session_id=request.session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except LlmConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except LlmProviderUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="The Stockline assistant encountered an error.",
        )


@router.post("/chat/customer", response_model=ChatResponse)
async def customer_chat(request: ChatRequest):
    try:
        return await send_message(
            experience="customer",
            user_id=request.user_id,
            message=request.message,
            session_id=request.session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except LlmConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except LlmProviderUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="The customer assistant encountered an error.",
        )


@router.post("/chat/business", response_model=ChatResponse)
async def business_chat(request: ChatRequest):
    try:
        return await send_message(
            experience="business",
            user_id=request.user_id,
            message=request.message,
            session_id=request.session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    except LlmConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except LlmProviderUnavailableError as exc:
        raise HTTPException(status_code=503, detail=str(exc))
    except Exception:
        raise HTTPException(
            status_code=500,
            detail="The business assistant encountered an error.",
        )


@router.post("/voice/turn/{experience}")
async def voice_turn(
    experience: str,
    audio: UploadFile = File(...),
    user_id: str = Form(...),
    session_id: str | None = Form(None),
 ) -> dict[str, Any]:
    """Transcribe and answer a voice turn without blocking on local speech."""

    if experience not in {"customer", "business"}:
        raise HTTPException(status_code=400, detail="Experience must be customer or business.")
    if not user_id.strip() or len(user_id) > 128:
        raise HTTPException(status_code=400, detail="Invalid user ID.")
    mime_type = (audio.content_type or "").split(";", 1)[0].strip().lower()
    allowed_types = {"audio/webm", "audio/wav", "audio/ogg", "audio/mp4", "audio/mpeg", "audio/aac", "audio/flac"}
    if mime_type not in allowed_types:
        raise HTTPException(status_code=415, detail=f"Unsupported audio format: {mime_type or 'unknown'}")

    try:
        audio_data = await audio.read(10 * 1024 * 1024 + 1)
        if not audio_data:
            raise HTTPException(status_code=400, detail="The uploaded audio is empty.")
        if len(audio_data) > 10 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="Audio exceeds the 10 MB limit.")
        transcript = await run_in_threadpool(
            transcribe_audio,
            audio_data,
            mime_type,
            audio.filename or "stockline-voice.webm",
        )
        agent_result = await send_message(
            experience=experience,
            user_id=user_id,
            message=transcript,
            session_id=session_id,
        )
        return {
            "experience": experience,
            "session_id": agent_result["session_id"],
            "transcript": transcript,
            "response": agent_result["response"],
            "speech_status": "speech_pending",
            "audio_base64": None,
            "audio_mime_type": None,
        }
    except HTTPException:
        raise
    except (LlmConfigurationError, LlmProviderUnavailableError, VoiceServiceError) as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        await audio.close()


@router.post("/voice/speech/{experience}")
async def voice_speech(experience: str, request: SpeechRequest) -> dict[str, Any]:
    """Render a concise local Kokoro companion voice after the text is visible."""

    if experience not in {"customer", "business"}:
        raise HTTPException(status_code=400, detail="Experience must be customer or business.")
    try:
        speech = await run_in_threadpool(
            synthesize_speech,
            spoken_reply_excerpt(request.text),
            experience,
        )
        return {"speech_status": "kokoro_local_tts", **speech}
    except VoiceServiceError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.post("/voice/speech/stream/{experience}")
async def stream_voice_speech(experience: str, request: SpeechRequest) -> StreamingResponse:
    """Stream full local speech in short chunks for synced playback and text."""

    if experience not in {"customer", "business"}:
        raise HTTPException(status_code=400, detail="Experience must be customer or business.")
    chunks = full_speech_chunks(request.text)
    if not chunks:
        raise HTTPException(status_code=400, detail="Cannot speak an empty response.")

    async def event_stream():
        for text in chunks:
            try:
                speech = await run_in_threadpool(synthesize_speech, text, experience)
            except VoiceServiceError as exc:
                yield json.dumps({"type": "error", "detail": str(exc)}) + "\n"
                return
            yield json.dumps(
                {
                    "type": "segment",
                    "text": text,
                    "audio_base64": speech["audio_base64"],
                    "audio_mime_type": speech["audio_mime_type"],
                }
            ) + "\n"
        yield json.dumps({"type": "done"}) + "\n"

    return StreamingResponse(
        event_stream(),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Accel-Buffering": "no"},
    )
