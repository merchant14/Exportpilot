from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

ENV_FILE = Path(__file__).resolve().parents[3] / ".env"


class Settings(BaseSettings):
    app_name: str = "ExportPilot"
    app_env: str = "development"
    debug: bool = True

    openai_api_key: str = ""
    google_api_key: str = ""
    gemini_model: str = "gemini-3.1-flash-lite"
    tavily_api_key: str = ""
    firecrawl_api_key: str = ""

    database_url: str = ""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @field_validator("gemini_model", mode="before")
    @classmethod
    def use_default_gemini_model(cls, value: object) -> str:
        if isinstance(value, str) and value.strip():
            return value.strip()
        return "gemini-3.1-flash-lite"


settings = Settings()