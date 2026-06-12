import hmac

from app.config import get_settings


def verify_ingest_token(token: str | None) -> bool:
    """Constant-time comparison of the bearer token used for SMS ingestion."""
    settings = get_settings()
    if not token or not settings.INGEST_TOKEN:
        return False
    return hmac.compare_digest(token, settings.INGEST_TOKEN)
