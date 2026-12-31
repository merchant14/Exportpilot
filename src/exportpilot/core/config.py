from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "ExportPilot"
    app_env: str = "development"
    debug: bool = True

    openai_api_key: str = ""
    tavily_api_key: str = ""
    firecrawl_api_key: str = ""

    database_url: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()