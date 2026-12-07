
from fastapi import APIRouter, HTTPException, File, Form, UploadFile
from app.services.voice_service import (
    transcribe_audio,
    synthesize_speech,

)
from pydantic import BaseModel, Field

from app.services.agent_service import send_message
from app.tools.data_loader import load_market_data
from app.tools.product_evaluator import evaluate_products, rank_products

from starlette.concurrency import run_in_threadpool

from app.trend_intelligence.pipeline import run_trend_intelligence
from app.trend_intelligence.storage import load_signals
from app.trend_intelligence.trend_scorer import score_trends

router = APIRouter(prefix="/api", tags=["Stockline"])


class ChatRequest(BaseModel):
    user_id: str = Field(min_length=1, max_length=128)
    message: str = Field(min_length=1, max_length=10000)
    session_id: str | None = None


class ChatResponse(BaseModel):
    experience: str
    session_id: str
    response: str


@router.get("/products")
async def get_products():
    try:
        data = load_market_data()
        evaluations = evaluate_products(data)
        rankings = rank_products(evaluations)

        return {
            "products": rankings,
            "total_products": len(rankings),
            "dataset_type": "simulated",
            "business": data["business"]["business_name"],
            "target_gross_margin_percent": data["business"][
                "target_gross_margin_percent"
            ],
        }
    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))

@router.get("/trends")
async def get_trends():
    """Return scored trends from persisted fashion observations."""
    try:
        signals = load_signals()

        trends = score_trends(
            classified_signals=signals,
            historical_signals=signals,
        )

        return {
            "status": "success" if signals else "no_data",
            "total_signals": len(signals),
            "classified_signals": sum(
                1 for item in signals
                if item.get("classification_status") == "classified"
            ),
            "trends": trends,
            "signals": signals,
            "limitations": [
                "Editorial mentions do not prove consumer demand.",
                "Trend scores are heuristic, not trained predictions.",
                "Historical growth requires comparable time windows.",
                "Competitor and sales validation are not yet integrated.",
            ],
        }

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/trends/refresh")
async def refresh_trends():
    """Collect, classify, store and score new fashion signals."""
    try:
        result = await run_in_threadpool(run_trend_intelligence)

        return result

    except Exception as exc:
        raise HTTPException(status_code=500, detail=str(exc))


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
):
    """Transcribe speech, run the appropriate agent and generate audio."""
    print(f"VOICE DEBUG: experience={experience!r}")

    if experience not in ("customer", "business"):
        raise HTTPException(
            status_code=400,
            detail="Experience must be customer or business.",
        )

    if not user_id.strip() or len(user_id) > 128:
        raise HTTPException(
            status_code=400,
            detail="Invalid user ID.",
        )

    allowed_types = {
        "audio/webm",
        "audio/wav",
        "audio/ogg",
        "audio/mp4",
        "audio/mpeg",
        "audio/aac",
        "audio/flac",
    }

    mime_type = (audio.content_type or "").split(";")[0].strip().lower()

    if mime_type not in allowed_types:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported audio format: {mime_type}",
        )

    try:
        audio_data = await audio.read(10 * 1024 * 1024 + 1)

        if not audio_data:
            raise HTTPException(
                status_code=400,
                detail="The uploaded audio is empty.",
            )

        if len(audio_data) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="Audio exceeds the 10 MB limit.",
            )

        transcript = await run_in_threadpool(
            transcribe_audio,
            audio_data,
            mime_type,
        )
        print("VOICE DEBUG: Transcription successful")

        agent_result = await send_message(
            experience=experience,
            user_id=user_id,
            message=transcript,
            session_id=session_id,
        )

        speech = await run_in_threadpool(
            print("VOICE DEBUG: Starting speech generation")
            synthesize_speech,
            agent_result["response"],
            experience,
        )
        print("VOICE DEBUG: Agent response successful")
        return {
            "experience": experience,
            "session_id": agent_result["session_id"],
            "transcript": transcript,
            "response": agent_result["response"],
            "audio_base64": speech["audio_base64"],
            "audio_mime_type": speech["audio_mime_type"],
        }

    except HTTPException:
        raise

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="The voice assistant encountered an error.",
        )

    finally:
        await audio.close()
