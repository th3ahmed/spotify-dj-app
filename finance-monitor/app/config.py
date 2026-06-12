from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # Core security
    SECRET_KEY: str = "dev-secret-key-change-me"
    INGEST_TOKEN: str = "dev-ingest-token-change-me"

    # Dashboard auth (single user)
    DASHBOARD_USERNAME: str = "admin"
    DASHBOARD_PASSWORD_HASH: str = ""

    # Anthropic / Claude
    ANTHROPIC_API_KEY: str = ""
    CLAUDE_MODEL: str = "claude-sonnet-4-5"

    # ntfy.sh
    NTFY_TOPIC: str = ""
    NTFY_BASE_URL: str = "https://ntfy.sh"

    # IMAP polling
    IMAP_HOST: str = ""
    IMAP_PORT: int = 993
    IMAP_USER: str = ""
    IMAP_PASSWORD: str = ""
    IMAP_FOLDER: str = "INBOX"

    # Database
    DATABASE_URL: str = "sqlite:///./data/finance.db"

    # Session
    SESSION_COOKIE_NAME: str = "fm_session"
    SESSION_MAX_AGE: int = 60 * 60 * 24 * 30  # 30 days

    # Alert thresholds
    LARGE_TRANSACTION_THRESHOLD: float = 200.0
    LOW_BALANCE_THRESHOLD: float = 100.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
