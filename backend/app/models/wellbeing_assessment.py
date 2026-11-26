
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


class WellbeingAssessment(Base):
    __tablename__ = "wellbeing_assessments"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=_uuid,
    )

    user_id: Mapped[str] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
        nullable=False,
    )

    start_date: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    end_date: Mapped[str] = mapped_column(
        String(10),
        nullable=False,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        default="completed",
        nullable=False,
    )

    source_coverage: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )

    findings: Mapped[list] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    recommendations: Mapped[list] = mapped_column(
        JSON,
        default=list,
        nullable=False,
    )

    summary: Mapped[str] = mapped_column(
        Text,
        default="",
        nullable=False,
    )

    # Stores chart-ready assessment data for historical reports.
    visual_breakdown: Mapped[dict] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_now,
        nullable=False,
    )
