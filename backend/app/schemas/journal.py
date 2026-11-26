from datetime import date as Date

from pydantic import BaseModel, ConfigDict, Field, field_validator


class JournalCreate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    date: Date = Field(default_factory=Date.today)
    body: str = Field(min_length=1, max_length=50000)
    mood_id: str | None = Field(default=None, alias="moodId")
    category: str | None = None
    tags: list[str] = Field(default_factory=list)

    @field_validator("body")
    @classmethod
    def validate_body(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Journal entry cannot be empty.")
        return value


class JournalUpdate(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    date: Date | None = None
    body: str | None = Field(default=None, min_length=1, max_length=50000)
    mood_id: str | None = Field(default=None, alias="moodId")
    category: str | None = None
    tags: list[str] | None = None

    @field_validator("body")
    @classmethod
    def validate_body(cls, value: str | None) -> str | None:
        if value is None:
            return value
        value = value.strip()
        if not value:
            raise ValueError("Journal entry cannot be empty.")
        return value


class LegacyJournalEntry(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    date: Date
    body: str = Field(min_length=1, max_length=50000)
    mood_id: str | None = Field(default=None, alias="moodId")
    category: str | None = None
    tags: list[str] = Field(default_factory=list)


class JournalMigrationRequest(BaseModel):
    entries: list[LegacyJournalEntry] = Field(default_factory=list)
