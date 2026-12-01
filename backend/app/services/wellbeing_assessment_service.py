
from collections import Counter
from datetime import date, datetime, timedelta
from statistics import mean

from sqlalchemy.orm import Session

from app.models.conversation import Conversation, Message
from app.models.emotion_log import EmotionLog
from app.models.message_analysis import MessageAnalysis
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.user import User


def _to_date(value):
    if value is None:
        return None

    if isinstance(value, datetime):
        return value.date()

    if isinstance(value, date):
        return value

    if isinstance(value, str):
        try:
            return date.fromisoformat(value[:10])
        except ValueError:
            return None

    return None


def _within_period(value, start_date, end_date):
    record_date = _to_date(value)

    return (
        record_date is not None
        and start_date <= record_date <= end_date
    )


def _average(values):
    valid_values = [
        float(value)
        for value in values
        if value is not None
    ]

    if not valid_values:
        return None

    return round(mean(valid_values), 2)


def _empty_emotion_summary():
    return {
        "total_records": 0,
        "emotion_distribution": {},
        "average_confidence": None,
    }


def _empty_risk_history_summary():
    return {
        "total_records": 0,
        "source_distribution": {
            "chat": 0,
            "journal": 0
        },
        "risk_distribution": {
            "low": 0,
            "moderate": 0,
            "elevated": 0,
            "high": 0
        },
        "elevated_records": 0,
        "risk_flag_distribution": {},
        "average_distress_score": None,
        "maximum_distress_score": None
    }


def _collect_stored_risk_history(db, user_id, start_date, end_date):
    summary = _empty_risk_history_summary()
    distress_scores = []

    # Retrieve chat analyses belonging to this user.
    chat_rows = (
        db.query(MessageAnalysis, Message.created_at)
        .join(Message, MessageAnalysis.message_id == Message.id)
        .join(Conversation, Message.conversation_id == Conversation.id)
        .filter(
            MessageAnalysis.source_type == "chat",
            Conversation.user_id == user_id
        )
        .all()
    )

    # Retrieve journal analyses belonging to this user.
    journal_rows = (
        db.query(MessageAnalysis, JournalEntry.date)
        .join(
            JournalEntry,
            MessageAnalysis.source_id == JournalEntry.id
        )
        .filter(
            MessageAnalysis.source_type == "journal",
            JournalEntry.user_id == user_id
        )
        .all()
    )

    records = []

    for analysis, record_date in chat_rows + journal_rows:
        if not _within_period(record_date, start_date, end_date):
            continue

        records.append(analysis)

    for analysis in records:
        source = analysis.source_type
        risk_level = (analysis.risk_level or "").lower()

        summary["total_records"] += 1

        if source in summary["source_distribution"]:
            summary["source_distribution"][source] += 1

        if risk_level in summary["risk_distribution"]:
            summary["risk_distribution"][risk_level] += 1

        if analysis.elevated:
            summary["elevated_records"] += 1

        for flag in (analysis.risk_flags or []):
            summary["risk_flag_distribution"][flag] = (
                summary["risk_flag_distribution"].get(flag, 0) + 1
            )

        if analysis.distress_score is not None:
            distress_scores.append(float(analysis.distress_score))

    if distress_scores:
        summary["average_distress_score"] = round(
            sum(distress_scores) / len(distress_scores), 4
        )
        summary["maximum_distress_score"] = round(
            max(distress_scores), 4
        )

    return summary




def _empty_sentiment_summary():
    return {
        "total_analyzed": 0,
        "sentiment_distribution": {
            "positive": 0,
            "neutral": 0,
            "negative": 0,
        },
        "sentiment_percentages": {
            "positive": 0.0,
            "neutral": 0.0,
            "negative": 0.0,
        },
        "average_confidence": None,
    }


def _safe_score_values(entries, field_name):
    """Return valid numeric scores from mood records."""
    values = []

    for entry in entries:
        value = getattr(entry, field_name, None)

        if value is None:
            continue

        try:
            values.append(float(value))
        except (TypeError, ValueError):
            continue

    return values


def _build_score_breakdown(entries, field_name, signal_type):
    """
    Build a chart-ready summary for one mood score.

    High values are counted for stress/anxiety.
    Low values are counted for energy/sleep/motivation.
    """

    values = _safe_score_values(entries, field_name)

    high_count = 0
    low_count = 0

    if signal_type == "high":
        high_count = sum(1 for value in values if value >= 7)

    elif signal_type == "low":
        low_count = sum(1 for value in values if value <= 3)

    return {
        "average": _average(values),
        "records_count": len(values),
        "high_score_records": high_count,
        "low_score_records": low_count,
        "available": len(values) > 0,
    }


def _distribution_items(distribution):
    """Convert a frequency dictionary into chart-friendly items."""

    return [
        {
            "label": str(label),
            "count": count,
        }
        for label, count in sorted(
            distribution.items(),
            key=lambda item: str(item[0]),
        )
    ]


def _build_visual_breakdown(
    moods,
    emotion_signal,
    sentiment_signal,
    wellbeing_consent,
):
    """
    Build privacy-safe visual summaries from collected records.

    No raw journal or chat text is returned.
    No combined risk score is calculated.
    """

    mood_distribution = Counter(
        entry.mood_id
        for entry in moods
        if entry.mood_id
    )

    mood_scores = {
        "stress": _build_score_breakdown(
            moods, "stress_score", "high"
        ),
        "anxiety": _build_score_breakdown(
            moods, "anxiety_score", "high"
        ),
        "energy": _build_score_breakdown(
            moods, "energy_score", "low"
        ),
        "sleep": _build_score_breakdown(
            moods, "sleep_score", "low"
        ),
        "motivation": _build_score_breakdown(
            moods, "motivation_score", "low"
        ),
    }

    emotion_distribution = (
        emotion_signal.get("emotion_distribution", {})
        if wellbeing_consent else {}
    )

    def sentiment_chart(source):
        summary = sentiment_signal.get(source, {})

        distribution = summary.get(
            "sentiment_distribution",
            {},
        )

        percentages = summary.get(
            "sentiment_percentages",
            {},
        )

        return {
            "available": (
                wellbeing_consent
                and summary.get("total_analyzed", 0) > 0
            ),
            "records_count": summary.get("total_analyzed", 0),
            "distribution": {
                "positive": distribution.get("positive", 0),
                "neutral": distribution.get("neutral", 0),
                "negative": distribution.get("negative", 0),
            },
            "percentages": {
                "positive": percentages.get("positive", 0.0),
                "neutral": percentages.get("neutral", 0.0),
                "negative": percentages.get("negative", 0.0),
            },
        }

    return {
        "mood": {
            "available": len(moods) > 0,
            "records_count": len(moods),
            "distribution": _distribution_items(
                mood_distribution
            ),
        },
        "scores": mood_scores,
        "emotions": {
            "available": (
                wellbeing_consent
                and emotion_signal.get("total_records", 0) > 0
            ),
            "records_count": (
                emotion_signal.get("total_records", 0)
                if wellbeing_consent else 0
            ),
            "distribution": _distribution_items(
                emotion_distribution
            ),
        },
        "sentiment": {
            "consent_enabled": wellbeing_consent,
            "status": sentiment_signal.get("status"),
            "journal": sentiment_chart("journal"),
            "chat": sentiment_chart("chat"),
        },
    }



def _sentiment_summary(results):
    valid_results = [
        result
        for result in results
        if (
            isinstance(result, dict)
            and result.get("sentiment")
            in ("positive", "neutral", "negative")
        )
    ]

    distribution = Counter(
        result["sentiment"]
        for result in valid_results
    )

    total = len(valid_results)

    percentages = {
        label: round(
            distribution.get(label, 0) / total * 100,
            2,
        ) if total else 0.0
        for label in ("positive", "neutral", "negative")
    }

    return {
        "total_analyzed": total,
        "sentiment_distribution": {
            label: distribution.get(label, 0)
            for label in ("positive", "neutral", "negative")
        },
        "sentiment_percentages": percentages,
        "average_confidence": _average(
            result.get("confidence")
            for result in valid_results
        ),
    }


def _analyse_sentiment(journal_texts, chat_texts):
    """
    Analyse text only after explicit wellbeing consent.

    Raw text is not included in the returned summaries.
    """

    all_texts = journal_texts + chat_texts

    if not all_texts:
        empty = _empty_sentiment_summary()

        return {
            "status": "not_run_no_text",
            "journal": empty,
            "chat": empty,
            "overall": empty,
        }

    try:
        from app.services.sentiment_service import (
            analyze_sentiment_batch,
        )

        results = analyze_sentiment_batch(all_texts)

        if not isinstance(results, list):
            raise ValueError(
                "Unexpected sentiment batch response"
            )

        journal_results = results[:len(journal_texts)]
        chat_results = results[len(journal_texts):]

        journal_summary = _sentiment_summary(journal_results)
        chat_summary = _sentiment_summary(chat_results)
        overall_summary = _sentiment_summary(results)

        expected = len(all_texts)
        actual = overall_summary["total_analyzed"]

        return {
            "status": (
                "completed"
                if actual == expected
                else "partially_completed"
            ),
            "journal": journal_summary,
            "chat": chat_summary,
            "overall": overall_summary,
        }

    except Exception:
        empty = _empty_sentiment_summary()

        return {
            "status": "unavailable",
            "journal": empty,
            "chat": empty,
            "overall": empty,
        }


def collect_assessment_data(
    db: Session,
    user_id: str,
    start_date: date = None,
    end_date: date = None,
):
    """
    Collect authenticated user's Clearing data.

    Journal and chat text analysis is permitted only when
    the user has enabled wellbeing analysis.

    Raw journal and chat text is never returned.
    """

    if end_date is None:
        end_date = date.today()

    if start_date is None:
        start_date = end_date - timedelta(days=29)

    if start_date > end_date:
        raise ValueError(
            "start_date cannot be after end_date"
        )

    # -------------------------------------------------
    # 1. CHECK WELLBEING CONSENT
    # -------------------------------------------------

    user = db.query(User).filter(
        User.id == user_id
    ).first()

    if user is None:
        raise ValueError("User not found.")

    wellbeing_consent = bool(
        user.wellbeing_analysis_enabled
    )

    # -------------------------------------------------
    # 2. MOOD DATA
    # -------------------------------------------------

    all_moods = (
        db.query(MoodEntry)
        .filter(MoodEntry.user_id == user_id)
        .all()
    )

    moods = [
        entry for entry in all_moods
        if _within_period(
            entry.date,
            start_date,
            end_date,
        )
    ]

    mood_distribution = Counter(
        entry.mood_id
        for entry in moods
        if entry.mood_id
    )

    mood_scores = {
        "stress": _average(
            entry.stress_score for entry in moods
        ),
        "anxiety": _average(
            entry.anxiety_score for entry in moods
        ),
        "energy": _average(
            entry.energy_score for entry in moods
        ),
        "sleep": _average(
            entry.sleep_score for entry in moods
        ),
        "motivation": _average(
            entry.motivation_score for entry in moods
        ),
    }

    mood_signal = {
        "total_checkins": len(moods),
        "mood_distribution": dict(mood_distribution),
        "average_scores": mood_scores,
    }

    # -------------------------------------------------
    # 3. EMOTION DATA
    # -------------------------------------------------

    emotion_signal = _empty_emotion_summary()

    if wellbeing_consent:
        all_emotions = (
            db.query(EmotionLog)
            .filter(EmotionLog.user_id == user_id)
            .all()
        )

        emotions = [
            entry for entry in all_emotions
            if _within_period(
                entry.created_at,
                start_date,
                end_date,
            )
        ]

        emotion_distribution = Counter(
            entry.emotion
            for entry in emotions
            if entry.emotion
        )

        emotion_signal = {
            "total_records": len(emotions),
            "emotion_distribution": dict(
                emotion_distribution
            ),
            "average_confidence": _average(
                entry.confidence for entry in emotions
            ),
        }


        # -------------------------------------------------
    # 3A. STORED RISK HISTORY
    # -------------------------------------------------

    risk_history = _empty_risk_history_summary()

    if wellbeing_consent:
        risk_history = _collect_stored_risk_history(
            db,
            user_id,
            start_date,
            end_date,
        )    

    # -------------------------------------------------
    # 4. JOURNAL DATA
    # -------------------------------------------------

    all_journals = (
        db.query(JournalEntry)
        .filter(JournalEntry.user_id == user_id)
        .all()
    )

    journals = [
        entry for entry in all_journals
        if _within_period(
            entry.date,
            start_date,
            end_date,
        )
    ]

    journal_categories = Counter(
        entry.category
        for entry in journals
        if entry.category
    )

    journal_moods = Counter(
        entry.mood_id
        for entry in journals
        if entry.mood_id
    )

    journal_texts = (
        [
            entry.body.strip()
            for entry in journals
            if isinstance(entry.body, str)
            and entry.body.strip()
        ]
        if wellbeing_consent
        else []
    )

    journal_signal = {
        "total_entries": len(journals),
        "category_distribution": dict(
            journal_categories
        ),
        "mood_distribution": dict(journal_moods),
        "tagged_entries": sum(
            1 for entry in journals if entry.tags
        ),
        "text_entries_available": (
            len(journal_texts)
            if wellbeing_consent else 0
        ),
        "text_analysis_available": False,
    }

    # -------------------------------------------------
    # 5. CHAT DATA
    # -------------------------------------------------

    all_messages = (
        db.query(Message)
        .join(
            Conversation,
            Message.conversation_id == Conversation.id,
        )
        .filter(Conversation.user_id == user_id)
        .all()
    )

    messages = [
        message for message in all_messages
        if _within_period(
            message.created_at,
            start_date,
            end_date,
        )
    ]

    message_roles = Counter(
        message.role
        for message in messages
        if message.role
    )

    conversation_ids = {
        message.conversation_id
        for message in messages
    }

    user_chat_messages = (
        [
            message.content.strip()
            for message in messages
            if (
                message.role == "user"
                and isinstance(message.content, str)
                and message.content.strip()
            )
        ]
        if wellbeing_consent
        else []
    )

    chat_signal = {
        "total_messages": len(messages),
        "user_messages": message_roles.get("user", 0),
        "assistant_messages": message_roles.get(
            "assistant", 0
        ),
        "active_conversations": len(conversation_ids),
        "text_messages_available": (
            len(user_chat_messages)
            if wellbeing_consent else 0
        ),
        "text_analysis_available": False,
    }

    # -------------------------------------------------
    # 6. SENTIMENT ANALYSIS
    # -------------------------------------------------

    if wellbeing_consent:
        sentiment_signal = _analyse_sentiment(
            journal_texts,
            user_chat_messages,
        )
    else:
        empty = _empty_sentiment_summary()

        sentiment_signal = {
            "status": "disabled_by_user",
            "journal": empty,
            "chat": empty,
            "overall": empty,
        }

    successful_statuses = {
        "completed",
        "partially_completed",
    }

    journal_signal["text_analysis_available"] = (
        sentiment_signal["status"] in successful_statuses
        and sentiment_signal["journal"]["total_analyzed"] > 0
    )

    chat_signal["text_analysis_available"] = (
        sentiment_signal["status"] in successful_statuses
        and sentiment_signal["chat"]["total_analyzed"] > 0
    )

    # -------------------------------------------------
    # 7. SOURCE COVERAGE
    # -------------------------------------------------

    source_coverage = {
        "mood": {
            "available": len(moods) > 0,
            "records": len(moods),
        },
        "emotion": {
            "available": (
                wellbeing_consent
                and emotion_signal["total_records"] > 0
            ),
            "records": emotion_signal["total_records"],
            "consent_enabled": wellbeing_consent,
        },
        "journal": {
            "available": len(journals) > 0,
            "records": len(journals),
            "text_records": len(journal_texts),
            "text_analysis_available": (
                journal_signal["text_analysis_available"]
            ),
        },
        "chat": {
            "available": len(messages) > 0,
            "records": len(messages),
            "user_text_records": len(user_chat_messages),
            "text_analysis_available": (
                chat_signal["text_analysis_available"]
            ),
        },
        "sentiment": {
            "available": (
                sentiment_signal["overall"]["total_analyzed"] > 0
            ),
            "status": sentiment_signal["status"],
            "records_analyzed": (
                sentiment_signal["overall"]["total_analyzed"]
            ),
        },
        "risk_history": {
    "available": risk_history["total_records"] > 0,
    "records": risk_history["total_records"],
    "consent_enabled": wellbeing_consent,
},
    }

    # -------------------------------------------------
    # 8. LIMITATIONS
    # -------------------------------------------------

    limitations = [
        "This assessment is not a clinical diagnosis.",
        "Missing records do not indicate good wellbeing.",
        "Emotion predictions may be inaccurate.",
        "Sentiment classification measures text polarity "
        "and does not independently establish mental health status.",
        "Only user-authored chat messages are considered.",
    ]

    if not wellbeing_consent:
        limitations.append(
            "Background wellbeing text analysis is disabled "
            "because the user has not enabled it."
        )

    elif sentiment_signal["status"] == "unavailable":
        limitations.append(
            "Sentiment analysis could not be completed."
        )

    elif sentiment_signal["status"] == "not_run_no_text":
        limitations.append(
            "No non-empty journal or user chat text was "
            "available for sentiment analysis."
        )

    elif sentiment_signal["status"] == "partially_completed":
        limitations.append(
            "Some text records did not produce valid "
            "sentiment results."
        )


    visual_breakdown = _build_visual_breakdown(
        moods=moods,
        emotion_signal=emotion_signal,
        sentiment_signal=sentiment_signal,
        wellbeing_consent=wellbeing_consent,
    )

    return {
        "period": {
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "total_days": (
                (end_date - start_date).days + 1
            ),
        },
        "source_coverage": source_coverage,
               "signals": {
            "mood": mood_signal,
            "emotion": emotion_signal,
            "journal": journal_signal,
            "chat": chat_signal,
            "sentiment": sentiment_signal,
            "risk_history": risk_history,
        },
        "visual_breakdown": visual_breakdown,
        "limitations": limitations,
    }
