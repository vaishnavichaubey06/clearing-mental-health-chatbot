
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from app.services.emotion_service import analyze_emotion
from app.services.risk_analysis_service import assess_emotion_distress

router = APIRouter(prefix="/emotion", tags=["Emotion"])


class EmotionRequest(BaseModel):
    text: str = Field(min_length=1, max_length=5000)


@router.post("/analyze")
def analyze_emotion_endpoint(payload: EmotionRequest):
    try:
        result = analyze_emotion(payload.text)
        result["risk"] = assess_emotion_distress(result)
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except Exception as exc:
        # Keep internal paths and implementation details out of API responses.
        raise HTTPException(
            status_code=503,
            detail="Emotion analysis is temporarily unavailable.",
        ) from exc
