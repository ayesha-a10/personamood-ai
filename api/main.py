"""
FastAPI backend for PersonaMood-AI.
"""

from pathlib import Path
import sys
from importlib import import_module
from typing import Optional

# Add src to Python path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = PROJECT_ROOT / "src"

sys.path.append(str(SRC_DIR))

from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field

from chatbot import PersonaMoodChatbot
from config import OPENAI_MODEL
from session_store import SessionStore
from utils import get_logger


logger = get_logger(__name__)

bot = None
bot_sessions = {}
session_store = SessionStore("data/sessions.db")
REQUIRED_RUNTIME_MODULES = (
    "sklearn",
    "joblib",
    "openai",
)


def check_runtime_dependencies():
    missing = []

    for module_name in REQUIRED_RUNTIME_MODULES:
        try:
            import_module(module_name)
        except ModuleNotFoundError as exc:
            missing.append(exc.name or module_name)

    return missing


def get_preflight_status():
    missing_dependencies = check_runtime_dependencies()
    session_store_ready = False
    session_store_error = None

    try:
        session_store._ensure_db()
        session_store_ready = True
    except Exception as exc:
        session_store_error = str(exc)

    return {
        "missing_dependencies": missing_dependencies,
        "session_store_ready": session_store_ready,
        "session_store_error": session_store_error,
    }


# ====================================================
# FastAPI App
# ====================================================

app = FastAPI(

    title="PersonaMood-AI",

    description="""
AI chatbot that adapts responses using

• Big Five Personality Detection

• Emotion Detection

• Prompt Engineering

• GPT-4.1-mini
""",

    version="1.0.0"

)

logger.info("Starting PersonaMood-AI API...")


@app.on_event("startup")
def startup_event():
    preflight = get_preflight_status()

    if preflight["missing_dependencies"]:
        logger.warning(
            "Runtime dependency preflight found missing modules: %s",
            ", ".join(preflight["missing_dependencies"]),
        )
    else:
        logger.info("Runtime dependency preflight passed.")


def get_bot(session_id: Optional[str] = None):

    global bot

    if session_id is None:

        if bot is None:

            bot = PersonaMoodChatbot()

            logger.info("Chatbot loaded successfully.")

        return bot

    if session_id not in bot_sessions:

        bot_sessions[session_id] = PersonaMoodChatbot(
            session_id=session_id
        )

        logger.info("Session bot loaded successfully for %s", session_id)

    return bot_sessions[session_id]


# ====================================================
# Request Models
# ====================================================

class ChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        description="User message to send to the chatbot"
    )
    session_id: Optional[str] = Field(
        default=None,
        description="Optional session identifier to persist conversation state"
    )


# ====================================================
# Response Models
# ====================================================

class ChatResponse(BaseModel):

    personality: dict

    mood: str

    response: str


# ====================================================
# Routes
# ====================================================

@app.get("/")
def root():

    return {

        "project": "PersonaMood-AI",

        "version": "1.0.0",

        "status": "Running"

    }


@app.get("/health")
def health():

    bot_ready = False
    bot_error = None
    preflight = get_preflight_status()
    missing_dependencies = preflight["missing_dependencies"]
    session_store_ready = preflight["session_store_ready"]
    session_store_error = preflight["session_store_error"]

    try:
        if missing_dependencies:
            raise ModuleNotFoundError(
                f"Missing dependency '{missing_dependencies[0]}'. "
                "Install the project requirements before starting the chatbot."
            )

        get_bot()
        bot_ready = True
    except ModuleNotFoundError as exc:
        bot_error = str(exc)
        logger.exception("Bot readiness check failed.")
    except Exception as exc:
        bot_error = str(exc)
        logger.exception("Bot readiness check failed.")

    status_value = "healthy" if session_store_ready and bot_ready else "degraded"

    return {

        "status": status_value,

        "model": OPENAI_MODEL,
        "bot_ready": bot_ready,
        "session_store_ready": session_store_ready,
        "bot_error": bot_error,
        "session_store_error": session_store_error,
        "missing_dependencies": missing_dependencies

    }


@app.post(
    "/chat",
    response_model=ChatResponse
)
def chat(request: ChatRequest):

    if not request.message or not request.message.strip():

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Message must not be empty."
        )

    try:

        logger.info("Incoming chat request.")

        result = get_bot(session_id=request.session_id).chat(request.message)

        logger.info("Chat completed.")

        return ChatResponse(**result)

    except Exception as e:

        logger.exception("Chat failed.")

        raise HTTPException(

            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,

            detail="Chat service error. Please try again later."

        ) from e


class ClearRequest(BaseModel):
    session_id: Optional[str] = Field(
        default=None,
        description="Optional session identifier to clear a stored conversation"
    )


@app.post("/clear")
def clear(request: ClearRequest):

    try:
        if request.session_id:
            session_store.clear_session(request.session_id)
            cached_bot = bot_sessions.pop(request.session_id, None)
            if cached_bot is not None:
                cached_bot.clear_memory()

        else:
            get_bot().clear_memory()

        logger.info("Conversation memory cleared.")

        return {
            "message": "Conversation cleared successfully."
        }

    except Exception as e:
        logger.exception("Clear failed.")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Chat service unavailable. Please try again later."
        ) from e