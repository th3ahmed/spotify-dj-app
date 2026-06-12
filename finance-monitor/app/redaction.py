import re

# Matches sequences of 12-19 digits, optionally separated by spaces or dashes
# (covers card numbers, account numbers, IBANs, etc.)
_DIGIT_SEQ_RE = re.compile(r"\b(?:\d[ -]?){12,19}\b")


def _mask(match: re.Match) -> str:
    digits = re.sub(r"[ -]", "", match.group(0))
    if len(digits) <= 4:
        return "*" * len(digits)
    return "*" * (len(digits) - 4) + digits[-4:]


def redact(text: str) -> str:
    """Strip long digit sequences (card/account numbers) from text before sending to an LLM."""
    if not text:
        return text
    return _DIGIT_SEQ_RE.sub(_mask, text)
