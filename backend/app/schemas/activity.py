
from datetime import date
from pydantic import BaseModel, Field, field_validator


class ActivityCreate(BaseModel):
    label: str = Field(min_length=1, max_length=500)
    recurring: bool = False

    @field_validator("label")
    @classmethod
    def validate_label(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Activity label cannot be empty.")
        return value


class ActivityResponse(BaseModel):
    id: str
    label: str
    date: date
    completed: bool
    recurring: bool
