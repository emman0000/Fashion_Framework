
from fastapi import APIRouter, HTTPException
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
