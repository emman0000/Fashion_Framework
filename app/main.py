import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import CORS_ORIGINS, llm_is_configured
from app.api.routes import router


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("stockline")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Stockline backend initialised.")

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
