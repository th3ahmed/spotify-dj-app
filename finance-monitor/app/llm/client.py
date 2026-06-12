"""Thin wrapper around the Anthropic SDK so calls are easy to mock in tests."""
import json
import logging

from anthropic import Anthropic

from app.config import get_settings

logger = logging.getLogger(__name__)

_client: Anthropic | None = None


def get_client() -> Anthropic:
    global _client
    if _client is None:
        settings = get_settings()
        _client = Anthropic(api_key=settings.ANTHROPIC_API_KEY or "missing-key")
    return _client


def call_claude(
    system: str,
    user_message: str,
    max_tokens: int = 1024,
    model: str | None = None,
) -> str:
    """Send a single-turn message to Claude and return the text response."""
    settings = get_settings()
    client = get_client()
    response = client.messages.create(
        model=model or settings.CLAUDE_MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=[{"role": "user", "content": user_message}],
    )
    parts = []
    for block in response.content:
        if getattr(block, "type", None) == "text":
            parts.append(block.text)
    return "".join(parts)


def call_claude_json(
    system: str,
    user_message: str,
    max_tokens: int = 1024,
    model: str | None = None,
) -> dict:
    """Send a message to Claude and parse the response as JSON.

    Expects the system/user prompt to instruct Claude to respond with only JSON.
    Raises ValueError if the response cannot be parsed.
    """
    text = call_claude(system, user_message, max_tokens=max_tokens, model=model)
    text = text.strip()
    # Strip markdown code fences if present
    if text.startswith("```"):
        lines = text.splitlines()
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines)
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        logger.error("Failed to parse Claude JSON response: %s", text)
        raise ValueError(f"Claude returned invalid JSON: {exc}") from exc
