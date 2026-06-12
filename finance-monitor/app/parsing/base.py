from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal


@dataclass
class ParsedTransaction:
    amount: Decimal
    direction: str  # 'debit' or 'credit'
    currency: str
    merchant: str | None
    transaction_date: datetime
    balance_after: Decimal | None = None
    account_hint: str | None = None
    confidence: float = 1.0
    raw_fields: dict = field(default_factory=dict)


class ParseError(Exception):
    """Raised when a parser cannot extract a transaction from a message."""


class BankParser(ABC):
    """Base class for bank-specific SMS/email parsers."""

    key: str = "base"

    @abstractmethod
    def matches(self, sender: str, body: str) -> bool:
        """Return True if this parser is likely able to handle the message."""
        raise NotImplementedError

    @abstractmethod
    def parse(self, sender: str, body: str) -> ParsedTransaction:
        """Parse the message body into a ParsedTransaction. Raise ParseError on failure."""
        raise NotImplementedError
