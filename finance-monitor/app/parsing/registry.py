"""Registry of bank SMS/email parsers, with LLM fallback."""
import logging

from app.parsing.base import BankParser, ParseError, ParsedTransaction
from app.parsing.banks.example_bank_a import ExampleBankAParser
from app.parsing.banks.example_bank_b import ExampleBankBParser
from app.parsing.llm_fallback import parse_with_llm

logger = logging.getLogger(__name__)

# Ordered list of registered parsers. Add new bank parsers here.
PARSERS: list[BankParser] = [
    ExampleBankAParser(),
    ExampleBankBParser(),
]


def find_parser(sender: str, body: str) -> tuple[str, ParsedTransaction]:
    """Find a parser for the given message and parse it.

    Tries each registered parser whose `matches()` returns True, in order.
    If none match (or all matching parsers raise ParseError), falls back to
    the LLM-based parser.

    Returns a tuple of (parser_key, ParsedTransaction).
    Raises ParseError if no parser (including the LLM fallback) succeeds.
    """
    for parser in PARSERS:
        try:
            if parser.matches(sender, body):
                result = parser.parse(sender, body)
                return parser.key, result
        except ParseError as exc:
            logger.info("Parser %s matched but failed to parse: %s", parser.key, exc)
            continue

    # No regex parser matched/succeeded - fall back to LLM.
    result = parse_with_llm(sender, body)
    return "llm_fallback", result
