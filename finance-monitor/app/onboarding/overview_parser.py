"""Parse free-text financial overviews into a structured profile via Claude."""
import logging

from app.llm.client import call_claude_json
from app.redaction import redact

logger = logging.getLogger(__name__)

_PARSE_SYSTEM_PROMPT = """You are a financial onboarding assistant. The user will paste a \
free-text description of their financial situation (accounts, recurring expenses, debts, \
goals, etc). Extract this into a structured JSON object with ONLY this shape (no markdown, \
no commentary):

{
  "accounts": [{"name": "string", "type": "checking|savings|credit_card|investment|other", "bank": "string or null", "approx_balance": number or null, "currency": "string or null"}],
  "recurring_expenses": [{"name": "string", "amount": number or null, "frequency": "monthly|weekly|yearly|other", "category": "string or null"}],
  "debts": [{"name": "string", "balance": number or null, "interest_rate": number or null, "minimum_payment": number or null}],
  "goals": [{"description": "string", "target_amount": number or null, "target_date": "string or null"}],
  "notes": "string - anything else relevant that doesn't fit the above"
}

Use null for unknown numeric values. If a section has no information, return an empty list.
Keep names concise."""

_MERGE_SYSTEM_PROMPT = """You are a financial onboarding assistant. The user has an existing \
structured financial profile (JSON) and has provided additional free-text information to \
update it. Merge the new information into the existing profile: add new items, update \
existing items if the new text clearly refers to them (e.g. updated balances), and keep \
items not mentioned in the new text unchanged. Respond with ONLY the updated JSON object, \
using the exact same shape as the existing profile:

{
  "accounts": [...],
  "recurring_expenses": [...],
  "debts": [...],
  "goals": [...],
  "notes": "string"
}"""


def parse_overview(text: str) -> dict:
    """Parse a free-text financial overview into a structured profile dict."""
    redacted_text = redact(text)
    return call_claude_json(_PARSE_SYSTEM_PROMPT, redacted_text, max_tokens=2048)


def merge_overview(existing_profile: dict, new_text: str) -> dict:
    """Merge new free-text information into an existing structured profile."""
    redacted_text = redact(new_text)
    user_message = (
        f"Existing profile:\n{existing_profile}\n\nNew information:\n{redacted_text}"
    )
    return call_claude_json(_MERGE_SYSTEM_PROMPT, user_message, max_tokens=2048)
