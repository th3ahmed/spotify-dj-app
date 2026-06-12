"""
TEMPLATE PARSER — Example Bank B.

Another working example/template, this time for a credit-card style alert with
a slightly different layout and a "Bal:" suffix without "Avail", e.g.:

    "ALERT: Card ending 5566 used for purchase of EUR 12.99 at NETFLIX.COM on 2024-06-12. Bal: EUR 980.10"

Replace with real bank formats once you have sample messages. The registry
(app/parsing/registry.py) tries parsers in order, so make `matches()`
reasonably specific to avoid collisions with other parsers.
"""
import re
from datetime import datetime
from decimal import Decimal

from app.parsing.base import BankParser, ParseError, ParsedTransaction

_PURCHASE_RE = re.compile(
    r"Card ending\s+(?P<account>\w+)\s+used for purchase of\s+"
    r"(?P<currency>[A-Z]{3})\s+(?P<amount>[\d,]+\.\d{2})\s+at\s+(?P<merchant>.+?)\s+on\s+"
    r"(?P<date>\d{4}-\d{2}-\d{2})"
    r"(?:\.\s*Bal:\s*[A-Z]{3}\s*(?P<balance>[\d,]+\.\d{2}))?",
    re.IGNORECASE,
)


class ExampleBankBParser(BankParser):
    """Template parser for 'Example Bank B' style card purchase alerts."""

    key = "example_bank_b"

    SENDER_HINTS = ("EXBANKB", "EXAMPLEBANKB")

    def matches(self, sender: str, body: str) -> bool:
        sender_match = any(hint in (sender or "").upper() for hint in self.SENDER_HINTS)
        body_match = "used for purchase of" in body.lower()
        return sender_match or body_match

    def parse(self, sender: str, body: str) -> ParsedTransaction:
        match = _PURCHASE_RE.search(body)
        if not match:
            raise ParseError(f"{self.key}: body did not match expected pattern")

        groups = match.groupdict()
        amount = Decimal(groups["amount"].replace(",", ""))
        balance_after = (
            Decimal(groups["balance"].replace(",", "")) if groups["balance"] else None
        )

        try:
            tx_date = datetime.strptime(groups["date"], "%Y-%m-%d")
        except ValueError:
            tx_date = datetime.now()

        return ParsedTransaction(
            amount=amount,
            direction="debit",  # this template only covers purchases
            currency=groups["currency"].upper(),
            merchant=groups["merchant"].strip(),
            transaction_date=tx_date,
            balance_after=balance_after,
            account_hint=groups["account"],
            confidence=0.95,
            raw_fields=groups,
        )
