from pathlib import Path
from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_DIR = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):

    TMS_BASE_URL: str = "https://d2fx6o52qv8n2b.cloudfront.net"

    TMS_API_KEY: SecretStr

    DATABASE_URL: SecretStr

    LLM_PROVIDER: str = "gemini"

    GEMINI_API_KEY: SecretStr = SecretStr("")

    GEMINI_MODEL: str = "gemini-3.1-flash-lite"
    
    LLM_TIMEOUT_SECONDS: int = 30

    TMS_RATE_LIMIT: int = 30

    TMS_MAX_RETRIES: int = 5

    TMS_TIMEOUT_SECONDS: int = 30

    EVAL_MODE: bool = False

    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
