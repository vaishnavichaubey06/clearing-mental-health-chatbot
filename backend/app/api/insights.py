
from datetime import date, timedelta

from fastapi import APIRouter, Depends
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.mood import MoodEntry
from app.models.journal import JournalEntry
from app.models.activity import Activity
from app.models.user import User


router = APIRouter(prefix="/insights", tags=["Insights"])


@router.get("")
def get_insights(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    today = date.today()
    start_date = today - timedelta(days=6)

    # Total mood entries
    total_mood_entries = db.scalar(
        select(func.count(MoodEntry.id)).where(
            MoodEntry.user_id == current_user.id
        )
    ) or 0

    # Mood entries from the last 7 days
    check_ins = db.scalar(
        select(func.count(MoodEntry.id)).where(
            MoodEntry.user_id == current_user.id,
            MoodEntry.date >= start_date,
            MoodEntry.date <= today,
        )
    ) or 0

    # Mood distribution across all entries
    mood_rows = db.execute(
        select(MoodEntry.mood_id, func.count(MoodEntry.id))
        .where(MoodEntry.user_id == current_user.id)
        .group_by(MoodEntry.mood_id)
    ).all()

    distribution = {
        "great": 0,
        "good": 0,
        "okay": 0,
        "low": 0,
        "verylow": 0,
    }

    for mood_id, count in mood_rows:
        distribution[mood_id] = count

    # Journal entries from the last 7 days
    journal_count = db.scalar(
        select(func.count(JournalEntry.id)).where(
            JournalEntry.user_id == current_user.id,
            JournalEntry.date >= start_date,
            JournalEntry.date <= today,
        )
    ) or 0

    # Completed activities from the last 7 days
    activity_count = db.scalar(
        select(func.count(Activity.id)).where(
            Activity.user_id == current_user.id,
            Activity.completed.is_(True),
            Activity.date >= start_date,
            Activity.date <= today,
        )
    ) or 0

    # Latest 14 mood entries
    recent_moods = db.scalars(
        select(MoodEntry)
        .where(MoodEntry.user_id == current_user.id)
        .order_by(MoodEntry.date.desc())
        .limit(14)
    ).all()

    mood_timeline = [
        {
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
        for entry in reversed(recent_moods)
    ]

    return {
        "checkInsLast7Days": check_ins,
        "totalMoodEntries": total_mood_entries,
        "distribution": distribution,
        "journalEntriesLast7Days": journal_count,
        "activitiesCompletedLast7Days": activity_count,
        "moodTimeline": mood_timeline,
    }
