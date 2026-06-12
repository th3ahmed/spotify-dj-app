"""
TEMPLATE PARSER — Example Bank A.

This is a working example/template for a debit-card style SMS alert, e.g.:

    "Your account xxxx1234 was debited USD 45.20 at AMAZON on 12-Jun. Avail bal: USD 1,204.55"

Replace this with parsers that match the actual SMS formats sent by your real
bank(s) once you have collected sample messages. Keep the same BankParser
interface: `matches()` should be cheap and specific (check sender + a
distinctive substring/pattern), and `parse()` should raise ParseError if the
body doesn't actually match the expected format.
"""
import re
from datetime import datetime
from decimal import Decimal

from app.parsing.base import BankParser, ParseError, ParsedTransaction

_DEBIT_RE = re.compile(
    r"account\s+(?P<account>\w+)\s+was\s+(?P<direction>debited|credited)\s+"
    r"(?P<currency>[A-Z]{3})\s+(?P<amount>[\d,]+\.\d{2})\s+at\s+(?P<merchant>.+?)\s+on\s+"
    r"(?P<date>\d{1,2}-[A-Za-z]{3})"
    r"(?:\.\s*Avail bal:\s*[A-Z]{3}\s*(?P<balance>[\d,]+\.\d{2}))?",
    re.IGNORECASE,
)


class ExampleBankAParser(BankParser):
    """Template parser for 'Example Bank A' style transaction alerts."""

    key = "example_bank_a"

    SENDER_HINTS = ("EXBANKA", "EXAMPLEBANKA")

    def matches(self, sender: str, body: str) -> bool:
        sender_match = any(hint in (sender or "").upper() for hint in self.SENDER_HINTS)
        body_match = "was debited" in body.lower() or "was credited" in body.lower()
        return sender_match or body_match

    def parse(self, sender: str, body: str) -> ParsedTransaction:
        match = _DEBIT_RE.search(body)
        if not match:
            raise ParseError(f"{self.key}: body did not match expected pattern")

        groups = match.groupdict()
        amount = Decimal(groups["amount"].replace(",", ""))
        direction = "debit" if groups["direction"].lower() == "debited" else "credit"
        balance_after = (
            Decimal(groups["balance"].replace(",", "")) if groups["balance"] else None
        )

        # Date has no year in this example format; assume current year.
        try:
            tx_date = datetime.strptime(f"{groups['date']}-{datetime.now().year}", "%d-%b-%Y")
        except ValueError:
            tx_date = datetime.now()

        return ParsedTransaction(
            amount=amount,
            direction=direction,
            currency=groups["currency"].upper(),
            merchant=groups["merchant"].strip(),
            transaction_date=tx_date,
            balance_after=balance_after,
            account_hint=groups["account"],
            confidence=0.95,
            raw_fields=groups,
        )
