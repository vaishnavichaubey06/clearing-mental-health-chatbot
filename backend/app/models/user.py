
import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base


def _uuid() -> str:
    return str(uuid.uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(
        String(36),
        primary_key=True,
        default=_uuid,
    )

    email: Mapped[str] = mapped_column(
        String(255),
        unique=True,
        index=True,
    )

    name: Mapped[str] = mapped_column(
        String(120),
        default="",
    )

    password_hash: Mapped[str] = mapped_column(
        String(255),
    )

    role: Mapped[str] = mapped_column(
        String(20),
        default="user",
        nullable=False,
        server_default="user",
    )

    theme: Mapped[str] = mapped_column(
    String(20),
    default="light",
    server_default="light",
    nullable=False,
)

    daily_check_in: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
    )

    weekly_summary: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
    )

    # Controls emotion detection/display in chatbot.
    emotion_detection_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    # Separate consent for background wellbeing analysis.
    # Disabled by default until the user explicitly opts in.
    wellbeing_analysis_enabled: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default="0",
        nullable=False,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=_now,
    )

    conversations: Mapped[list["Conversation"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
