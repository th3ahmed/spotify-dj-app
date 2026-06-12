"""LLM-based fallback parser for bank SMS/email messages that don't match a
known regex-based BankParser."""
import logging
from datetime import datetime
from decimal import Decimal, InvalidOperation

from app.llm.client import call_claude_json
from app.parsing.base import ParseError, ParsedTransaction
from app.redaction import redact

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are a financial message parser. You will be given the text of an SMS \
or email notification from a bank. Extract transaction details and respond with ONLY a JSON \
object (no markdown, no commentary) with this exact shape:

{
  "parseable": true|false,
  "amount": "12.34",
  "direction": "debit"|"credit",
  "currency": "USD",
  "merchant": "string or null",
  "transaction_date": "YYYY-MM-DD" or "YYYY-MM-DDTHH:MM:SS" or null,
  "balance_after": "12.34" or null,
  "account_hint": "string or null (last digits of account/card if present)"
}

If the message is not a transaction notification (e.g. marketing, OTP, statement reminder),
set "parseable" to false and leave other fields null. Amounts must be plain decimal strings
without currency symbols or thousands separators. If no date is given, use null."""


def parse_with_llm(sender: str, body: str) -> ParsedTransaction:
    """Use Claude to extract transaction fields from a raw message.

    Raises ParseError if Claude reports the message is not parseable, or if the
    response is missing required fields.
    """
    redacted_body = redact(body)
    user_message = f"Sender: {sender}\n\nMessage body:\n{redacted_body}"

    try:
        data = call_claude_json(_SYSTEM_PROMPT, user_message, max_tokens=512)
    except Exception as exc:  # noqa: BLE001
        logger.exception("LLM fallback parser failed")
        raise ParseError(f"llm_fallback: Claude call failed: {exc}") from exc

    if not data.get("parseable"):
        raise ParseError("llm_fallback: Claude reported message is not a transaction")

    try:
        amount = Decimal(str(data["amount"]))
    except (KeyError, InvalidOperation, TypeError) as exc:
        raise ParseError(f"llm_fallback: invalid amount in LLM response: {exc}") from exc

    direction = data.get("direction")
    if direction not in ("debit", "credit"):
        raise ParseError(f"llm_fallback: invalid direction '{direction}'")

    tx_date_str = data.get("transaction_date")
    if tx_date_str:
        try:
            if "T" in tx_date_str:
                tx_date = datetime.fromisoformat(tx_date_str)
            else:
                tx_date = datetime.strptime(tx_date_str, "%Y-%m-%d")
        except ValueError:
            tx_date = datetime.now()
    else:
        tx_date = datetime.now()

    balance_after = None
    if data.get("balance_after"):
        try:
            balance_after = Decimal(str(data["balance_after"]))
        except InvalidOperation:
            balance_after = None

    return ParsedTransaction(
        amount=amount,
        direction=direction,
        currency=(data.get("currency") or "USD").upper(),
        merchant=data.get("merchant"),
        transaction_date=tx_date,
        balance_after=balance_after,
        account_hint=data.get("account_hint"),
        confidence=0.6,
        raw_fields=data,
    )
