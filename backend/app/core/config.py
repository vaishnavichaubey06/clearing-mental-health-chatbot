
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Application
    app_name: str = "Clearing API"
    app_env: str = "development"

    # Database
    database_url: str = "sqlite:///./clearing_dev.db"

    # Frontend access
    cors_origins: str = (
        "http://localhost:5500,"
        "http://127.0.0.1:5500,"
        "http://localhost:3002,"
        "http://127.0.0.1:3002"

    )

    # Authentication — preserve existing settings
    secret_key: str = Field(min_length=32)
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 1440
    geoapify_api_key: str = ""

    # AI / LLM provider
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""
    llm_timeout_seconds: int = 45
    llm_max_tokens: int = 600

    # Chat history
    chat_history_limit: int = 12

    # Local emotion ensemble directory (defaults to ./V4_25_Emotion_Model)
    emotion_model_dir: str = ""

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def is_sqlite(self) -> bool:
        return self.database_url.startswith("sqlite")


@lru_cache
def get_settings() -> Settings:
    return Settings()
