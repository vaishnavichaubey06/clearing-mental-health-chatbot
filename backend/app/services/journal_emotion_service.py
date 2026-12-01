
"""Consent-aware emotion and risk analysis for journal entries."""

import logging

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models.emotion_log import EmotionLog
from app.models.message_analysis import MessageAnalysis
from app.models.journal import JournalEntry
from app.models.user import User
from app.services.emotion_service import analyze_emotion
from app.services.risk_analysis_service import assess_emotion_distress

logger = logging.getLogger(__name__)

VALID_EMOTIONS = {
    "admiration", "amusement", "anger", "annoyance", "approval",
    "caring", "confusion", "curiosity", "desire", "disappointment",
    "disapproval", "disgust", "embarrassment", "excitement", "fear",
    "gratitude", "joy", "love", "nervousness", "neutral", "optimism",
    "realization", "remorse", "sadness", "surprise",
}


def analyse_journal_emotion(
    db: Session,
    entry: JournalEntry,
    user_id: str,
    refresh: bool = False,
) -> bool:
    """
    Analyse a journal entry only with the owner's consent.

    When refresh=True, replace the previous emotion and risk analysis
    after successfully generating the new prediction.

    Returns True when a new prediction is saved.
    """

    try:
        user = db.scalar(
            select(User).where(User.id == user_id)
        )

        if user is None or entry.user_id != user_id:
            return False

        # Consent must be checked before processing or replacing records.
        if not user.wellbeing_analysis_enabled:
            return False

        text = (entry.body or "").strip()

        if not text:
            return False

        existing_records = db.scalars(
            select(EmotionLog).where(
                EmotionLog.user_id == user_id,
                EmotionLog.source_type == "journal",
                EmotionLog.source_id == entry.id,
            )
        ).all()

        if existing_records and not refresh:
            return False

        # Generate the new analysis before deleting previous records.
        result = analyze_emotion(text)

        emotion = result.get("emotion")
        confidence = result.get("confidence")
        model_name = result.get("model", "emotion_model_25")

        if (
            emotion not in VALID_EMOTIONS
            or not isinstance(confidence, (int, float))
            or not 0.0 <= confidence <= 1.0
        ):
            return False

        detected_emotions = result.get("detected_emotions", [])
        valid_detected_emotions = []

        if isinstance(detected_emotions, list):
            for item in detected_emotions:
                if not isinstance(item, dict):
                    continue

                label = item.get("emotion")
                probability = item.get("probability")

                if (
                    isinstance(label, str)
                    and label in VALID_EMOTIONS
                    and isinstance(probability, (int, float))
                    and 0.0 <= probability <= 1.0
                ):
                    valid_detected_emotions.append({
                        "label": label,
                        "confidence": round(float(probability), 4),
                    })

        if not valid_detected_emotions:
            valid_detected_emotions = [{
                "label": emotion,
                "confidence": round(float(confidence), 4),
            }]

        # Run risk analysis.
        risk_result = None

        try:
            risk_input = {
                "emotion": emotion,
                "confidence": confidence,
                "detected": detected_emotions,
                "probabilities": result.get("probabilities", {}),
                "low_confidence": result.get("low_confidence", True),
            }

            risk_result = assess_emotion_distress(risk_input)

            if not isinstance(risk_result, dict):
                risk_result = None

        except Exception:
            logger.exception(
                "Journal risk analysis failed for entry %s",
                entry.id,
            )

        # Replace old records only after new analysis succeeds.
        if refresh:
            db.execute(
                delete(EmotionLog).where(
                    EmotionLog.user_id == user_id,
                    EmotionLog.source_type == "journal",
                    EmotionLog.source_id == entry.id,
                )
            )

            db.execute(
                delete(MessageAnalysis).where(
                    MessageAnalysis.source_type == "journal",
                    MessageAnalysis.source_id == entry.id,
                )
            )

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

        db.add(
            MessageAnalysis(
                message_id=None,
                source_type="journal",
                source_id=entry.id,
                detected_emotions=valid_detected_emotions,
                risk_level=(
                    risk_result.get("risk_level", "unavailable")
                    if risk_result else "unavailable"
                ),
                elevated=(
                    bool(risk_result.get("elevated", False))
                    if risk_result else False
                ),
                risk_flags=(
                    risk_result.get("risk_flags", [])
                    if risk_result else []
                ),
                distress_score=(
                    float(risk_result.get("distress_score", 0.0))
                    if risk_result else 0.0
                ),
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
    """Delete emotion and analysis records associated with an owned journal entry."""

    db.execute(
        delete(EmotionLog).where(
            EmotionLog.user_id == user_id,
            EmotionLog.source_type == "journal",
            EmotionLog.source_id == entry_id,
        )
    )

    db.execute(
        delete(MessageAnalysis).where(
            MessageAnalysis.source_type == "journal",
            MessageAnalysis.source_id == entry_id,
        )
    )

    db.commit()
