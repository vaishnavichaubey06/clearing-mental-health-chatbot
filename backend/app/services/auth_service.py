
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import (
    burn_verify_time,
    hash_password,
    verify_password,
)
from app.models.user import User


class EmailAlreadyRegistered(Exception):
    pass


class InvalidCredentials(Exception):
    pass


def register_user(
    db: Session,
    name: str,
    email: str,
    password: str,
) -> User:
    existing_user = db.scalar(
        select(User).where(User.email == email)
    )

    if existing_user is not None:
        raise EmailAlreadyRegistered

    user = User(
        name=name,
        email=email,
        password_hash=hash_password(password),
    )
    db.add(user)

    try:
        db.commit()
        db.refresh(user)
    except IntegrityError as exc:
        db.rollback()
        raise EmailAlreadyRegistered from exc

    return user


def authenticate_user(
    db: Session,
    email: str,
    password: str,
) -> User:
    user = db.scalar(
        select(User).where(User.email == email)
    )

    if user is None:
        burn_verify_time(password)
        raise InvalidCredentials

    if not verify_password(password, user.password_hash):
        raise InvalidCredentials

    return user
