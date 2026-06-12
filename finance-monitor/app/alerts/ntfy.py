"""Push notifications via ntfy.sh."""
import logging

import requests

from app.config import get_settings

logger = logging.getLogger(__name__)


def send_ntfy(title: str, message: str, priority: str = "default", tags: list[str] | None = None) -> bool:
    """Send a push notification via ntfy.sh.

    Returns True if the request was sent successfully (2xx response), False otherwise.
    Never raises - failures are logged and swallowed so alert generation isn't blocked
    by notification delivery issues.
    """
    settings = get_settings()
    if not settings.NTFY_TOPIC:
        logger.warning("NTFY_TOPIC not configured; skipping push notification: %s", title)
        return False

    url = f"{settings.NTFY_BASE_URL.rstrip('/')}/{settings.NTFY_TOPIC}"
    headers = {
        "Title": title,
        "Priority": priority,
    }
    if tags:
        headers["Tags"] = ",".join(tags)

    try:
        response = requests.post(url, data=message.encode("utf-8"), headers=headers, timeout=10)
        response.raise_for_status()
        return True
    except requests.RequestException:
        logger.exception("Failed to send ntfy notification: %s", title)
        return False
