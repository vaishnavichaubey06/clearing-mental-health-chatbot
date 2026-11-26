
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class YogaSimilarityLog(Base):
    __tablename__ = "yoga_similarity_logs"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=_uuid,
    )

    session_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("yoga_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    pose_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    # Stored as a fraction between 0.0 and 1.0.
    similarity: Mapped[float] = mapped_column(
        Float,
        nullable=False,
    )

    elapsed_seconds: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_now,
        nullable=False,
        index=True,
    )
