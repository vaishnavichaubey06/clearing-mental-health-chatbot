
from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User

router = APIRouter(prefix="/settings", tags=["Settings"])


class EmotionVisibilityUpdate(BaseModel):
    emotion_detection_enabled: bool


class WellbeingAnalysisUpdate(BaseModel):
    wellbeing_analysis_enabled: bool


@router.get("/emotion-visibility")
def get_emotion_visibility(
    user: User = Depends(get_current_user),
):
    return {
        "emotion_detection_enabled": user.emotion_detection_enabled
    }


@router.patch("/emotion-visibility")
def update_emotion_visibility(
    payload: EmotionVisibilityUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user.emotion_detection_enabled = payload.emotion_detection_enabled
    db.commit()
    db.refresh(user)

    return {
        "emotion_detection_enabled": user.emotion_detection_enabled
    }


@router.get("/wellbeing-analysis")
def get_wellbeing_analysis_setting(
    user: User = Depends(get_current_user),
):
    return {
        "wellbeing_analysis_enabled": user.wellbeing_analysis_enabled
    }


@router.patch("/wellbeing-analysis")
def update_wellbeing_analysis_setting(
    payload: WellbeingAnalysisUpdate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user.wellbeing_analysis_enabled = payload.wellbeing_analysis_enabled
    db.commit()
    db.refresh(user)

    return {
        "wellbeing_analysis_enabled": user.wellbeing_analysis_enabled
    }
