
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.models.journal import JournalEntry
from app.schemas.journal import (
    JournalCreate,
    JournalUpdate,
    JournalMigrationRequest,
)
from app.services.journal_emotion_service import (
    analyse_journal_emotion,
    delete_journal_emotion,
)

router = APIRouter(prefix="/journal", tags=["Journal"])


def serialize_entry(entry: JournalEntry) -> dict:
    return {
        "id": entry.id,
        "date": entry.date.isoformat(),
        "moodId": entry.mood_id,
        "body": entry.body,
        "category": entry.category,
        "tags": entry.tags or [],
        "createdAt": entry.created_at.isoformat() if entry.created_at else None,
        "updatedAt": entry.updated_at.isoformat() if entry.updated_at else None,
    }


def get_user_entry(
    entry_id: str,
    user_id: str,
    db: Session,
) -> JournalEntry:
    entry = db.scalar(
        select(JournalEntry).where(
            JournalEntry.id == entry_id,
            JournalEntry.user_id == user_id,
        )
    )

    if entry is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Journal entry not found.",
        )

    return entry


@router.get("")
def get_journal_entries(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entries = db.scalars(
        select(JournalEntry)
        .where(JournalEntry.user_id == current_user.id)
        .order_by(
            JournalEntry.date.desc(),
            JournalEntry.created_at.desc(),
        )
    ).all()

    return {"entries": [serialize_entry(entry) for entry in entries]}


@router.post("", status_code=status.HTTP_201_CREATED)
def create_journal_entry(
    payload: JournalCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entry = JournalEntry(
        user_id=current_user.id,
        date=payload.date,
        mood_id=payload.mood_id,
        body=payload.body,
        category=payload.category,
        tags=payload.tags,
    )

    db.add(entry)
    db.commit()
    db.refresh(entry)

    # Best-effort emotion analysis after the journal entry is saved.
    # The service checks the user's wellbeing consent.
    analyse_journal_emotion(db, entry, current_user.id)

    return {"entry": serialize_entry(entry)}


@router.patch("/{entry_id}")
def update_journal_entry(
    entry_id: str,
    payload: JournalUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entry = get_user_entry(entry_id, current_user.id, db)
    updates = payload.model_dump(exclude_unset=True)

    if "date" in updates and updates["date"] is None:
        raise HTTPException(
            status_code=422,
            detail="Entry date cannot be empty.",
        )

    if "body" in updates and not updates["body"]:
        raise HTTPException(
            status_code=422,
            detail="Journal entry cannot be empty.",
        )

    body_changed = (
        "body" in updates
        and updates["body"] != entry.body
    )

    for field, value in updates.items():
        setattr(entry, field, value)

    db.commit()
    db.refresh(entry)

    if body_changed:
        analyse_journal_emotion(
            db,
            entry,
            current_user.id,
            refresh=True,
        )

    return {"entry": serialize_entry(entry)}


@router.delete("/{entry_id}")
def delete_journal_entry(
    entry_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    entry = get_user_entry(entry_id, current_user.id, db)

    delete_journal_emotion(
        db,
        entry.id,
        current_user.id,
    )

    db.delete(entry)
    db.commit()

    return {
        "success": True,
        "message": "Journal entry deleted.",
    }


@router.post("/migrate")
def migrate_legacy_journal_entries(
    payload: JournalMigrationRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    imported = 0
    skipped = 0

    for old_entry in payload.entries:
        body = old_entry.body.strip()

        if not body:
            skipped += 1
            continue

        existing = db.scalar(
            select(JournalEntry.id).where(
                JournalEntry.user_id == current_user.id,
                JournalEntry.date == old_entry.date,
                JournalEntry.body == body,
            ).limit(1)
        )

        if existing:
            skipped += 1
            continue

        db.add(
            JournalEntry(
                user_id=current_user.id,
                date=old_entry.date,
                mood_id=old_entry.mood_id,
                body=body,
                category=old_entry.category,
                tags=old_entry.tags,
            )
        )

        imported += 1

    db.commit()

    return {
        "message": "Journal migration completed.",
        "imported": imported,
        "skipped": skipped,
    }
