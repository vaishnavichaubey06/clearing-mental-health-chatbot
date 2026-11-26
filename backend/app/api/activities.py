
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.activity import Activity
from app.models.user import User
from app.schemas.activity import ActivityCreate


router = APIRouter(prefix="/activities", tags=["Activities"])


def serialize_activity(activity: Activity) -> dict:
    return {
        "id": activity.id,
        "label": activity.label,
        "date": activity.date.isoformat(),
        "completed": activity.completed,
        "recurring": activity.recurring,
    }


@router.get("")
def get_activities(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    activities = db.scalars(
        select(Activity)
        .where(Activity.user_id == current_user.id)
        .order_by(Activity.date.desc(), Activity.created_at.desc())
    ).all()

    return {
        "activities": [
            serialize_activity(activity)
            for activity in activities
        ]
    }


@router.post("", status_code=status.HTTP_201_CREATED)
def create_activity(
    payload: ActivityCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    activity = Activity(
        user_id=current_user.id,
        label=payload.label,
        date=date.today(),
        completed=False,
        recurring=payload.recurring,
    )

    db.add(activity)
    db.commit()
    db.refresh(activity)

    return {"activity": serialize_activity(activity)}


@router.patch("/{activity_id}")
def toggle_activity(
    activity_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    activity = db.scalar(
        select(Activity).where(
            Activity.id == activity_id,
            Activity.user_id == current_user.id,
        )
    )

    if not activity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activity not found.",
        )

    activity.completed = not activity.completed

    db.commit()
    db.refresh(activity)

    return {"activity": serialize_activity(activity)}


@router.delete("/{activity_id}")
def delete_activity(
    activity_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    activity = db.scalar(
        select(Activity).where(
            Activity.id == activity_id,
            Activity.user_id == current_user.id,
        )
    )

    if not activity:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Activity not found.",
        )

    db.delete(activity)
    db.commit()

    return {"message": "Activity deleted successfully."}
