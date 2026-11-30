
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.security import create_access_token
from app.db.session import get_db
from app.models.user import User
from app.schemas.auth import (
    AuthResponse,
    LoginRequest,
    MeResponse,
    ProfileUpdateRequest,
    SignupRequest,
    user_to_out,
)
from app.services.auth_service import (
    EmailAlreadyRegistered,
    InvalidCredentials,
    authenticate_user,
    register_user,
)


router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post(
    "/signup",
    response_model=AuthResponse,
    status_code=status.HTTP_201_CREATED,
)
def signup(
    payload: SignupRequest,
    db: Session = Depends(get_db),
):
    try:
        user = register_user(
            db=db,
            name=payload.name,
            email=str(payload.email),
            password=payload.password,
        )
    except EmailAlreadyRegistered:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists.",
        )

    token = create_access_token(user.id)

    return AuthResponse(user=user_to_out(user), token=token)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    db: Session = Depends(get_db),
):
    try:
        user = authenticate_user(
            db=db,
            email=str(payload.email),
            password=payload.password,
        )
    except InvalidCredentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = create_access_token(user.id)

    return AuthResponse(user=user_to_out(user), token=token)


@router.get("/me", response_model=MeResponse)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return MeResponse(user=user_to_out(current_user))

@router.patch("/me", response_model=MeResponse)
def update_me(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.name is not None:
        current_user.name = payload.name

    if payload.email is not None:
        existing_user = db.scalar(
            select(User).where(
                User.email == str(payload.email),
                User.id != current_user.id,
            )
        )

        if existing_user:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="An account with this email already exists.",
            )

        current_user.email = str(payload.email)

    if payload.notifications is not None:
        if payload.notifications.dailyCheckIn is not None:
            current_user.daily_check_in = payload.notifications.dailyCheckIn

        if payload.notifications.weeklySummary is not None:
            current_user.weekly_summary = payload.notifications.weeklySummary

    db.commit()
    db.refresh(current_user)

    return MeResponse(user=user_to_out(current_user))