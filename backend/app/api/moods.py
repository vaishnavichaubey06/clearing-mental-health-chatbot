
from datetime import date, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.mood import MoodEntry
from app.models.user import User


router = APIRouter(prefix="/moods", tags=["Mood"])

VALID_MOODS = {"great", "good", "okay", "low", "verylow"}


# --------------------------------------------------
# REQUEST SCHEMAS
# --------------------------------------------------

class MoodPayload(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    date: date
    mood: str = Field(min_length=1, max_length=20)
    note: str | None = Field(default="", max_length=5000)

    stress_score: int | None = Field(
        default=None, alias="stressScore", ge=1, le=10
    )
    anxiety_score: int | None = Field(
        default=None, alias="anxietyScore", ge=1, le=10
    )
    energy_score: int | None = Field(
        default=None, alias="energyScore", ge=1, le=10
    )
    sleep_score: int | None = Field(
        default=None, alias="sleepQuality", ge=1, le=10
    )
    motivation_score: int | None = Field(
        default=None, alias="motivationScore", ge=1, le=10
    )

    triggers: list[str] | None = None


class LegacyMood(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    date: date
    mood_id: str = Field(alias="moodId")
    note: str | None = Field(default="", max_length=5000)


class MoodMigrationPayload(BaseModel):
    moods: list[LegacyMood] = Field(
        default_factory=list,
        max_length=5000
    )


# --------------------------------------------------
# RESPONSE HELPER
# --------------------------------------------------

def serialize_mood(entry: MoodEntry) -> dict[str, Any]:
    return {
        "id": entry.id,
        "date": entry.date.isoformat(),
        "moodId": entry.mood_id,
        "note": entry.note or "",
        "stressScore": entry.stress_score,
        "anxietyScore": entry.anxiety_score,
        "energyScore": entry.energy_score,
        "sleepQuality": entry.sleep_score,
        "motivationScore": entry.motivation_score,
        "triggers": entry.triggers or [],
    }


def validate_mood(mood: str) -> None:
    if mood not in VALID_MOODS:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Invalid mood value.",
        )


# --------------------------------------------------
# GET: RETRIEVE MOOD HISTORY
# --------------------------------------------------

@router.get("")
def get_moods(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entries = db.scalars(
        select(MoodEntry)
        .where(MoodEntry.user_id == current_user.id)
        .order_by(MoodEntry.date.desc())
    ).all()

    return {"moods": [serialize_mood(entry) for entry in entries]}


# --------------------------------------------------
# POST: CREATE OR UPDATE DAILY MOOD
# --------------------------------------------------

@router.post("", status_code=status.HTTP_200_OK)
def save_mood(
    payload: MoodPayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    validate_mood(payload.mood)

    entry = db.scalar(
        select(MoodEntry).where(
            MoodEntry.user_id == current_user.id,
            MoodEntry.date == payload.date,
        )
    )

    if entry is None:
        entry = MoodEntry(
            user_id=current_user.id,
            date=payload.date,
            mood_id=payload.mood,
        )
        db.add(entry)

    entry.mood_id = payload.mood
    entry.note = payload.note or ""
    entry.stress_score = payload.stress_score
    entry.anxiety_score = payload.anxiety_score
    entry.energy_score = payload.energy_score
    entry.sleep_score = payload.sleep_score
    entry.motivation_score = payload.motivation_score
    entry.triggers = payload.triggers or []

    try:
        db.commit()
        db.refresh(entry)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Mood entry could not be saved. Please retry.",
        )

    return {"mood": serialize_mood(entry)}


# --------------------------------------------------
# DELETE: DELETE A MOOD ENTRY
# --------------------------------------------------

@router.delete("/{entry_date}")
def delete_mood(
    entry_date: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entry = db.scalar(
        select(MoodEntry).where(
            MoodEntry.user_id == current_user.id,
            MoodEntry.date == entry_date,
        )
    )

    if entry is None:
        raise HTTPException(
            status_code=404,
            detail="Mood entry not found.",
        )

    db.delete(entry)
    db.commit()

    return {"message": "Mood entry deleted successfully."}


# --------------------------------------------------
# POST: MIGRATE LEGACY MOOD ENTRIES
# --------------------------------------------------

@router.post("/migrate")
def migrate_legacy_moods(
    payload: MoodMigrationPayload,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    imported = 0
    skipped = 0

    for old_entry in payload.moods:
        validate_mood(old_entry.mood_id)

        existing = db.scalar(
            select(MoodEntry).where(
                MoodEntry.user_id == current_user.id,
                MoodEntry.date == old_entry.date,
            )
        )

        if existing is not None:
            skipped += 1
            continue

        db.add(
            MoodEntry(
                user_id=current_user.id,
                date=old_entry.date,
                mood_id=old_entry.mood_id,
                note=old_entry.note or "",
                triggers=[],
            )
        )
        imported += 1

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="Mood migration encountered a database conflict. Please retry.",
        )

    return {
        "message": "Mood migration completed.",
        "imported": imported,
        "skipped": skipped,
        "received": len(payload.moods),
    }


# --------------------------------------------------
# GET: MOOD ANALYTICS
# --------------------------------------------------

@router.get("/analytics")
def get_mood_analytics(
    days: int = Query(default=30, ge=7, le=90),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    end_date = date.today()
    start_date = end_date - timedelta(days=days - 1)

    entries = db.scalars(
        select(MoodEntry)
        .where(
            MoodEntry.user_id == current_user.id,
            MoodEntry.date >= start_date,
            MoodEntry.date <= end_date,
        )
        .order_by(MoodEntry.date.asc())
    ).all()

    mood_distribution = {
        "great": 0,
        "good": 0,
        "okay": 0,
        "low": 0,
        "verylow": 0,
    }

    score_fields = {
        "stress": "stress_score",
        "anxiety": "anxiety_score",
        "energy": "energy_score",
        "sleep": "sleep_score",
        "motivation": "motivation_score",
    }

    score_values = {key: [] for key in score_fields}
    trigger_counts = {}
    timeline = []
    assessment_entries = 0

    for entry in entries:
        if entry.mood_id in mood_distribution:
            mood_distribution[entry.mood_id] += 1

        has_assessment = False

        for label, attribute in score_fields.items():
            value = getattr(entry, attribute)

            if value is not None:
                score_values[label].append(value)
                has_assessment = True

        if has_assessment:
            assessment_entries += 1

        for trigger in (entry.triggers or []):
            trigger_counts[trigger] = (
                trigger_counts.get(trigger, 0) + 1
            )

        timeline.append({
            "date": entry.date.isoformat(),
            "moodId": entry.mood_id,
            "stressScore": entry.stress_score,
            "anxietyScore": entry.anxiety_score,
            "energyScore": entry.energy_score,
            "sleepQuality": entry.sleep_score,
            "motivationScore": entry.motivation_score,
        })

    averages = {}

    for label, values in score_values.items():
        averages[label] = (
            round(sum(values) / len(values), 2)
            if values else None
        )

    ranked_triggers = sorted(
        [
            {"trigger": trigger, "count": count}
            for trigger, count in trigger_counts.items()
        ],
        key=lambda item: item["count"],
        reverse=True,
    )

    return {
        "periodDays": days,
        "startDate": start_date.isoformat(),
        "endDate": end_date.isoformat(),
        "totalEntries": len(entries),
        "assessmentEntries": assessment_entries,
        "moodDistribution": mood_distribution,
        "assessmentAverages": averages,
        "triggerFrequency": ranked_triggers,
        "timeline": timeline,
    }
