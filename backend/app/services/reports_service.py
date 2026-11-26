
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.models.user import User
from app.models.mood import MoodEntry
from app.models.emotion_log import EmotionLog
from app.models.journal import JournalEntry
from app.models.activity import Activity
from app.models.conversation import Conversation, Message
from app.models.yoga_session import YogaSession
from app.models.yoga_similarity_log import YogaSimilarityLog


def get_wellbeing_report(
    db: Session,
    user_id: str,
    start_date: date,
    end_date: date,
):
    start_datetime = datetime.combine(
        start_date,
        time.min,
        tzinfo=timezone.utc,
    )

    end_datetime = datetime.combine(
        end_date + timedelta(days=1),
        time.min,
        tzinfo=timezone.utc,
    )

    # --------------------------------------------------
    # USER PROFILE
    # --------------------------------------------------

    user = db.get(User, user_id)

    if user is None:
        return None

    profile = {
        "name": user.name or "User",
        "email": user.email,
        "account_created_at": user.created_at,
    }

    # --------------------------------------------------
    # MOOD DATA
    # --------------------------------------------------

    moods = list(db.scalars(
        select(MoodEntry).where(
            MoodEntry.user_id == user_id,
            MoodEntry.date >= start_date,
            MoodEntry.date <= end_date,
        ).order_by(MoodEntry.date)
    ))

    mood_distribution = {}

    for mood in moods:
        mood_distribution[mood.mood_id] = (
            mood_distribution.get(mood.mood_id, 0) + 1
        )

    def average_score(field):
        values = [
            getattr(item, field)
            for item in moods
            if getattr(item, field) is not None
        ]

        return (
            round(sum(values) / len(values), 2)
            if values else None
        )

    average_stress = average_score("stress_score")
    average_anxiety = average_score("anxiety_score")
    average_energy = average_score("energy_score")
    average_sleep = average_score("sleep_score")
    average_motivation = average_score("motivation_score")

    # --------------------------------------------------
    # EMOTION DATA
    # --------------------------------------------------

    emotions = list(db.scalars(
        select(EmotionLog).where(
            EmotionLog.user_id == user_id,
            EmotionLog.created_at >= start_datetime,
            EmotionLog.created_at < end_datetime,
        ).order_by(EmotionLog.created_at)
    ))

    emotion_distribution = {}

    for item in emotions:
        emotion_distribution[item.emotion] = (
            emotion_distribution.get(item.emotion, 0) + 1
        )

    # --------------------------------------------------
    # JOURNAL DATA
    # --------------------------------------------------

    journals = list(db.scalars(
        select(JournalEntry).where(
            JournalEntry.user_id == user_id,
            JournalEntry.date >= start_date,
            JournalEntry.date <= end_date,
        ).order_by(JournalEntry.date)
    ))

    # --------------------------------------------------
    # SMALL STEPS DATA
    # --------------------------------------------------

    activities = list(db.scalars(
        select(Activity).where(
            Activity.user_id == user_id,
            Activity.date >= start_date,
            Activity.date <= end_date,
        ).order_by(Activity.date)
    ))

    completed_activities = [
        item for item in activities if item.completed
    ]

    activity_completion_rate = (
        round(
            len(completed_activities) / len(activities) * 100,
            2,
        )
        if activities else None
    )

    # --------------------------------------------------
    # CHATBOT DATA
    # --------------------------------------------------

    conversations = list(db.scalars(
        select(Conversation).where(
            Conversation.user_id == user_id,
            Conversation.created_at < end_datetime,
            Conversation.created_at >= start_datetime,
        )
    ))

    conversation_ids = [item.id for item in conversations]

    message_count = 0
    user_message_count = 0
    assistant_message_count = 0

    if conversation_ids:
        message_count = db.scalar(
            select(func.count(Message.id)).where(
                Message.conversation_id.in_(conversation_ids),
                Message.created_at >= start_datetime,
                Message.created_at < end_datetime,
            )
        ) or 0

        user_message_count = db.scalar(
            select(func.count(Message.id)).where(
                Message.conversation_id.in_(conversation_ids),
                Message.role == "user",
                Message.created_at >= start_datetime,
                Message.created_at < end_datetime,
            )
        ) or 0

        assistant_message_count = db.scalar(
            select(func.count(Message.id)).where(
                Message.conversation_id.in_(conversation_ids),
                Message.role == "assistant",
                Message.created_at >= start_datetime,
                Message.created_at < end_datetime,
            )
        ) or 0

    # --------------------------------------------------
    # YOGA SESSION DATA
    # --------------------------------------------------

    yoga_sessions = list(db.scalars(
        select(YogaSession).where(
            YogaSession.user_id == user_id,
            YogaSession.started_at < end_datetime,
            YogaSession.started_at >= start_datetime,
        ).order_by(YogaSession.started_at)
    ))

    yoga_session_ids = [item.id for item in yoga_sessions]

    yoga_logs = []

    if yoga_session_ids:
        yoga_logs = list(db.scalars(
            select(YogaSimilarityLog).where(
                YogaSimilarityLog.session_id.in_(yoga_session_ids),
                YogaSimilarityLog.recorded_at >= start_datetime,
                YogaSimilarityLog.recorded_at < end_datetime,
            ).order_by(YogaSimilarityLog.recorded_at)
        ))

    yoga_average = (
        round(
            sum(item.similarity for item in yoga_logs)
            / len(yoga_logs) * 100,
            2,
        )
        if yoga_logs else None
    )

    total_yoga_seconds = sum(
        item.duration_seconds or 0
        for item in yoga_sessions
    )

    # --------------------------------------------------
    # WELLBEING SUMMARY
    # --------------------------------------------------

    dominant_mood = (
        max(mood_distribution, key=mood_distribution.get)
        if mood_distribution else None
    )

    dominant_emotion = (
        max(emotion_distribution, key=emotion_distribution.get)
        if emotion_distribution else None
    )

    observations = []

    if moods:
        observations.append(
            f"You recorded {len(moods)} mood check-ins during this period."
        )

        if dominant_mood:
            observations.append(
                f"Your most frequently recorded mood was '{dominant_mood}'."
            )
    else:
        observations.append(
            "No mood check-ins were recorded during this period."
        )

    if average_stress is not None:
        observations.append(
            f"Your average recorded stress score was {average_stress}/10."
        )

    if average_anxiety is not None:
        observations.append(
            f"Your average recorded anxiety score was {average_anxiety}/10."
        )

    if emotions:
        observations.append(
            f"The emotion analysis recorded {len(emotions)} entries."
        )

        if dominant_emotion:
            observations.append(
                f"The most frequently detected emotion was '{dominant_emotion}'."
            )
    else:
        observations.append(
            "No emotion records were available for this period."
        )

    if journals:
        observations.append(
            f"You created {len(journals)} journal entries."
        )

    if activities:
        observations.append(
            f"You completed {len(completed_activities)} out of "
            f"{len(activities)} Small Steps activities."
        )

    if yoga_sessions:
        observations.append(
            f"You completed or recorded {len(yoga_sessions)} Yoga sessions."
        )

    # Overall summary based on data availability
    if not any([moods, emotions, journals, activities, yoga_sessions]):
        overview = (
            "There is not enough recorded activity in this period "
            "to generate a detailed wellbeing overview."
        )
    else:
        overview = (
            f"During {start_date.isoformat()} to {end_date.isoformat()}, "
            f"you recorded {len(moods)} mood check-ins, "
            f"{len(emotions)} emotion records, "
            f"{len(journals)} journal entries, "
            f"{len(activities)} Small Steps activities and "
            f"{len(yoga_sessions)} Yoga sessions. "
            "These records provide a snapshot of your wellbeing-related "
            "activities during the selected period."
        )

    wellbeing_summary = {
        "overview": overview,
        "observations": observations,
        "dominant_mood": dominant_mood,
        "dominant_emotion": dominant_emotion,
        "activity_completion_rate": activity_completion_rate,
        "data_available": {
            "mood": len(moods) > 0,
            "emotion": len(emotions) > 0,
            "journal": len(journals) > 0,
            "activities": len(activities) > 0,
            "chatbot": message_count > 0,
            "yoga": len(yoga_sessions) > 0,
        },
        "disclaimer": (
            "This report summarizes recorded wellbeing-related activity "
            "and self-reported information. It is not a medical diagnosis, "
            "clinical assessment or substitute for professional care."
        ),
    }

    # --------------------------------------------------
    # FINAL REPORT
    # --------------------------------------------------

    return {
        "profile": profile,

        "period": {
            "start_date": start_date,
            "end_date": end_date,
            "total_days": (end_date - start_date).days + 1,
        },

        "wellbeing_summary": wellbeing_summary,

        "summary": {
            "mood_checkins": len(moods),
            "journal_entries": len(journals),
            "emotion_records": len(emotions),
            "conversations": len(conversations),
            "user_messages": user_message_count,
            "assistant_messages": assistant_message_count,
            "total_messages": message_count,
            "activities_created": len(activities),
            "activities_completed": len(completed_activities),
            "activity_completion_rate": activity_completion_rate,
            "yoga_sessions": len(yoga_sessions),
            "yoga_duration_seconds": total_yoga_seconds,
        },

        "mood": {
            "distribution": mood_distribution,
            "average_stress": average_stress,
            "average_anxiety": average_anxiety,
            "average_energy": average_energy,
            "average_sleep": average_sleep,
            "average_motivation": average_motivation,
            "entries": [
                {
                    "date": item.date,
                    "mood_id": item.mood_id,
                    "stress_score": item.stress_score,
                    "anxiety_score": item.anxiety_score,
                    "energy_score": item.energy_score,
                    "sleep_score": item.sleep_score,
                    "motivation_score": item.motivation_score,
                    "triggers": item.triggers,
                }
                for item in moods
            ],
        },

        "emotion": {
            "distribution": emotion_distribution,
            "records": [
                {
                    "emotion": item.emotion,
                    "confidence": item.confidence,
                    "model_name": item.model_name,
                    "created_at": item.created_at,
                }
                for item in emotions
            ],
        },

        "journal": [
            {
                "date": item.date,
                "mood_id": item.mood_id,
                "category": item.category,
                "tags": item.tags,
                "body": item.body,
            }
            for item in journals
        ],

        "activities": [
            {
                "label": item.label,
                "date": item.date,
                "completed": item.completed,
                "recurring": item.recurring,
            }
            for item in activities
        ],

        "chatbot": {
            "conversations": len(conversations),
            "user_messages": user_message_count,
            "assistant_messages": assistant_message_count,
            "total_messages": message_count,
        },

        "yoga": {
            "sessions": [
                {
                    "pose_type": item.pose_type,
                    "started_at": item.started_at,
                    "ended_at": item.ended_at,
                    "duration_seconds": item.duration_seconds,
                    "status": item.status,
                }
                for item in yoga_sessions
            ],
            "similarity_readings": [
                {
                    "pose_type": item.pose_type,
                    "similarity": item.similarity,
                    "similarity_percentage": round(
                        item.similarity * 100, 2
                    ),
                    "elapsed_seconds": item.elapsed_seconds,
                    "recorded_at": item.recorded_at,
                }
                for item in yoga_logs
            ],
            "average_similarity_percentage": yoga_average,
            "total_duration_seconds": total_yoga_seconds,
        },
    }
