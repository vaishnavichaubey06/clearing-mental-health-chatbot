from pydantic import BaseModel, EmailStr, Field, field_validator
from app.models.user import User

class SignupRequest(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Name is required.")
        return value

    @field_validator("email")
    @classmethod
    def _lower_email(cls, value: str) -> str:
        return value.strip().lower()


class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def _lower_email(cls, value: str) -> str:
        return value.strip().lower()
class NotificationPrefsUpdate(BaseModel):
    dailyCheckIn: bool | None = None
    weeklySummary: bool | None = None


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    notifications: NotificationPrefsUpdate | None = None

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return value

        value = value.strip()
        if not value:
            raise ValueError("Name is required.")
        return value

    @field_validator("email")
    @classmethod
    def _lower_email(cls, value: str | None) -> str | None:
        return value.strip().lower() if value else value


class NotificationPrefs(BaseModel):
    dailyCheckIn: bool
    weeklySummary: bool


class UserOut(BaseModel):
    id: str
    name: str
    email: str
    avatarInitials: str
    theme: str
    notifications: NotificationPrefs
    createdAt: str


class AuthResponse(BaseModel):
    user: UserOut
    token: str


class MeResponse(BaseModel):
    user: UserOut


def user_to_out(user: User) -> UserOut:
    return UserOut(
        id=user.id,
        name=user.name,
        email=user.email,
        avatarInitials=(user.name.strip()[:1] or "U").upper(),
        theme=user.theme,
        notifications=NotificationPrefs(
            dailyCheckIn=user.daily_check_in,
            weeklySummary=user.weekly_summary,
        ),
        createdAt=user.created_at.date().isoformat(),
    )
class NotificationPrefsUpdate(BaseModel):
    dailyCheckIn: bool | None = None
    weeklySummary: bool | None = None


class ProfileUpdateRequest(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    email: EmailStr | None = None
    notifications: NotificationPrefsUpdate | None = None

    @field_validator("name")
    @classmethod
    def _strip_name(cls, value: str | None) -> str | None:
        if value is None:
            return value

        value = value.strip()
        if not value:
            raise ValueError("Name is required.")
        return value

    @field_validator("email")
    @classmethod
    def _lower_email(cls, value: EmailStr | None) -> EmailStr | None:
        return value.strip().lower() if value else value
