
from datetime import datetime, timezone
import uuid

from sqlalchemy import (
    DateTime,
    ForeignKey,
    JSON,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


def _uuid():
    return str(uuid.uuid4())


def _now():
    return datetime.now(timezone.utc)


class RiskAnalysis(Base):
    __tablename__ = "risk_analysis_history"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=_uuid
    )

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    assessment_id: Mapped[str] = mapped_column(
        ForeignKey("wellbeing_assessments.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    risk_level: Mapped[str] = mapped_column(
        String(30), nullable=False
    )

    contributing_factors: Mapped[list] = mapped_column(
    JSON, default=list, nullable=False
)

    safety_flags: Mapped[list] = mapped_column(
        JSON, default=list, nullable=False
    )

    explanation: Mapped[str] = mapped_column(
        Text, default="", nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_now, nullable=False
    )
