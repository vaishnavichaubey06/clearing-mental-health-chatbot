
from contextlib import asynccontextmanager
import logging
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api import (
    auth,
    chat,
    conversations,
    emotion,
    yoga,
    settings as user_settings,
    health,
    support,
    moods,
    journal,
    activities,
    reports,
    assessments,
)

from app.core.config import get_settings
from app.core.errors import register_exception_handlers
from app.db.base import Base
from app.db.session import engine
from app.services.emotion_service import load_emotion_model

# Import all models so SQLAlchemy registers their tables.
import app.models


logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    Base.metadata.create_all(bind=engine)
    try:
        load_emotion_model()
    except Exception as exc:
        logger.warning(
            "Emotion ensemble preload skipped or unavailable at startup: %s",
            exc,
        )
    yield


app = FastAPI(
    title="Clearing API",
    lifespan=lifespan,
    swagger_ui_parameters={
        "persistAuthorization": True
    },
)


# --------------------------------------------------
# YOGA STATIC FILES
# --------------------------------------------------

YOGA_POSES_DIR = Path(__file__).resolve().parent / "yoga" / "Poses"

app.mount(
    "/yoga-poses",
    StaticFiles(directory=str(YOGA_POSES_DIR)),
    name="yoga-poses",
)


# --------------------------------------------------
# EXCEPTION HANDLERS
# --------------------------------------------------

register_exception_handlers(app)


# --------------------------------------------------
# CORS CONFIGURATION
# --------------------------------------------------

ALLOWED_ORIGINS = list(set(
    settings.cors_origin_list
    + [
        "http://127.0.0.1:3000",
        "http://localhost:3000",
        "http://127.0.0.1:5500",
        "http://localhost:5500",
    ]
))

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------
# API ROUTERS
# --------------------------------------------------

app.include_router(health.router, prefix="/api")
app.include_router(auth.router, prefix="/api")
app.include_router(chat.router, prefix="/api")
app.include_router(conversations.router, prefix="/api")
app.include_router(emotion.router, prefix="/api")
app.include_router(yoga.router, prefix="/api")
app.include_router(user_settings.router, prefix="/api")
app.include_router(support.router, prefix="/api")
app.include_router(moods.router, prefix="/api")
app.include_router(journal.router, prefix="/api")
app.include_router(activities.router, prefix="/api")
app.include_router(reports.router, prefix="/api")
app.include_router(assessments.router, prefix="/api")
