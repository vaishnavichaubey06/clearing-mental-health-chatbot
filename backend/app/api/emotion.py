
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.emotion_log import EmotionLog
from app.models.user import User
from app.services.emotion_service import analyze_emotion
from app.services.risk_analysis_service import assess_emotion_distress

router = APIRouter(prefix="/emotion", tags=["Emotion"])


class EmotionRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


@router.post("/analyze")
def analyze_emotion_endpoint(payload: EmotionRequest):
    try:
        # Step 1: Run the existing 25-emotion model.
        emotion_result = analyze_emotion(payload.text)

        # Step 2: Adapt the output for the risk-analysis function.
        risk_input = {
            "emotion": emotion_result["emotion"],
            "confidence": emotion_result["confidence"],
            "detected": emotion_result["detected_emotions"],
            "probabilities": emotion_result["probabilities"],
            "low_confidence": emotion_result["low_confidence"],
        }

        # Step 3: Calculate non-clinical distress indicators.
        risk_result = assess_emotion_distress(risk_input)

        # Step 4: Return both results.
        return {
            **emotion_result,
            "risk": risk_result,
        }

    except ValueError as exc:
        raise HTTPException(
            status_code=400,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        raise HTTPException(
            status_code=503,
            detail="Emotion and risk analysis are temporarily unavailable.",
        ) from exc


@router.get("/journal")
def get_journal_emotions(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    records = db.scalars(
        select(EmotionLog)
        .where(
            EmotionLog.user_id == current_user.id,
            EmotionLog.source_type == "journal",
        )
        .order_by(EmotionLog.created_at.desc())
    ).all()

    return {
        "emotions": [
            {
                "entry_id": record.source_id,
                "emotion": record.emotion,
                "confidence": record.confidence,
                "model": record.model_name,
                "created_at": (
                    record.created_at.isoformat()
                    if record.created_at
                    else None
                ),
            }
            for record in records
        ]
    }
