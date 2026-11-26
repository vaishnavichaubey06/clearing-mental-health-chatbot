
"""Consent-aware emotion analysis for journal entries."""

import logging

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.emotion_log import EmotionLog
from app.models.journal import JournalEntry
from app.models.user import User
from app.services.emotion_service import analyze_emotion

logger = logging.getLogger(__name__)

VALID_EMOTIONS = {
    "sadness",
    "joy",
    "love",
    "anger",
    "fear",
    "surprise",
}


def analyse_journal_emotion(
    db: Session,
    entry: JournalEntry,
    user_id: str,
    refresh: bool = False,
) -> bool:
    """
    Analyse a journal entry only with the owner's consent.

    When refresh=True, remove the previous prediction first,
    because the journal entry may have been edited.

    Returns True when a new prediction is saved.
    """

    try:
        user = db.scalar(
            select(User).where(User.id == user_id)
        )

        if user is None or entry.user_id != user_id:
            return False

        existing_records = db.scalars(
            select(EmotionLog).where(
                EmotionLog.user_id == user_id,
                EmotionLog.source_type == "journal",
                EmotionLog.source_id == entry.id,
            )
        ).all()

        if refresh:
            for record in existing_records:
                db.delete(record)
            db.commit()

        elif existing_records:
            return False

        # Check consent before processing journal text.
        if not user.wellbeing_analysis_enabled:
            return False

        text = (entry.body or "").strip()

        if not text:
            return False

        result = analyze_emotion(text)

        emotion = result.get("emotion")
        confidence = result.get("confidence")
        model_name = result.get("model", "emotion_model_v2")

        if (
            emotion not in VALID_EMOTIONS
            or not isinstance(confidence, (int, float))
            or not 0.0 <= confidence <= 1.0
        ):
            return False

        db.add(
            EmotionLog(
                user_id=user_id,
                source_type="journal",
                source_id=entry.id,
                message_id=None,
                emotion=emotion,
                confidence=float(confidence),
                model_name=model_name,
            )
        )

        db.commit()
        return True

    except Exception:
        db.rollback()
        logger.exception(
            "Journal emotion analysis failed for entry %s",
            entry.id,
        )
        return False


def delete_journal_emotion(
    db: Session,
    entry_id: str,
    user_id: str,
) -> None:
    """Delete emotion records associated with an owned journal entry."""

    db.execute(
        delete(EmotionLog).where(
            EmotionLog.user_id == user_id,
            EmotionLog.source_type == "journal",
            EmotionLog.source_id == entry_id,
        )
    )
