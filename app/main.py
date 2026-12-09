import logging
from contextlib import asynccontextmanager
from threading import Lock, Thread

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import CORS_ORIGINS, llm_is_configured
from app.api.routes import router
from app.services.voice_service import VoiceServiceError, warm_local_voice


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("stockline")
_kokoro_warm_lock = Lock()
_kokoro_warm_started = False


def _warm_kokoro_in_background() -> None:
    """Best-effort local speech warm-up; text and API startup stay independent."""

    try:
        warm_local_voice()
        logger.info("Local Kokoro voice is ready.")
    except VoiceServiceError as exc:
        logger.warning("Local Kokoro warm-up was skipped: %s", exc)


def _start_kokoro_warmup_once() -> None:
    """Avoid duplicate warm-ups across development reloads and test clients."""

    global _kokoro_warm_started
    with _kokoro_warm_lock:
        if _kokoro_warm_started:
            return
        _kokoro_warm_started = True
    Thread(target=_warm_kokoro_in_background, name="stockline-kokoro-warmup", daemon=True).start()


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Stockline backend initialised.")
    _start_kokoro_warmup_once()

    yield

    logger.info("Stockline backend shut down.")


app = FastAPI(
    title="Stockline API",
    description="Multi-agent AI operating system for fast-fashion retail.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)


@app.get("/")
async def root():
    return {
        "application": "Stockline",
        "status": "online",
        "message": "Welcome to the Stockline API.",
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "llm_configured": llm_is_configured(),
    }
