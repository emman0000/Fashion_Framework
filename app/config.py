
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

MODEL_NAME = os.getenv("STOCKLINE_MODEL", "qwen/qwen3.8-27b")
MODEL_TIMEOUT_SECONDS = float(os.getenv("STOCKLINE_MODEL_TIMEOUT_SECONDS", "45"))
GROQ_API_BASE_URL = os.getenv("GROQ_API_BASE_URL", "https://api.groq.com/openai/v1")

APP_NAME = "stockline"

# Keep runtime state local to the application by default.  Deployments can
# place it elsewhere without changing source by setting STOCKLINE_DATA_DIR.
DATA_DIR = Path(
    os.getenv("STOCKLINE_DATA_DIR", str(BASE_DIR / ".runtime"))
).expanduser()
DATA_DIR.mkdir(parents=True, exist_ok=True)

DATABASE_URL = os.getenv(
    "STOCKLINE_DATABASE_URL",
    "sqlite+aiosqlite:///"
    + (DATA_DIR / "stockline_sessions.db").as_posix(),
)

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "STOCKLINE_CORS_ORIGINS",
        "http://localhost:5173,http://127.0.0.1:5173",
    ).split(",")
    if origin.strip()
]


def llm_is_configured() -> bool:
    """Return whether a Groq-compatible chat credential is configured.

    This deliberately exposes only configuration state, never credentials.
    """

    return bool(os.getenv("GROQ_API_KEY"))
