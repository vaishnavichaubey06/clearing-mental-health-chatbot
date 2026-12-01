
import uuid
from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Index,
    JSON,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class MessageAnalysis(Base):
    __tablename__ = "message_analyses"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=_uuid,
    )

    message_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("messages.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    source_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    source_id: Mapped[str] = mapped_column(
        String(36),
        nullable=False,
    )

    detected_emotions: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    risk_level: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    elevated: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
    )

    risk_flags: Mapped[list] = mapped_column(
        JSON,
        nullable=False,
        default=list,
    )

    distress_score: Mapped[float] = mapped_column(
        Float,
        nullable=False,
        default=0.0,
    )

    model_name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=_now,
    )


Index(
    "uq_message_analysis_source_model",
    MessageAnalysis.source_type,
    MessageAnalysis.source_id,
    MessageAnalysis.model_name,
    unique=True,
)
