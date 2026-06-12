from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class TransactionOut(BaseModel):
    id: int
    account_id: int | None
    raw_message_id: int | None
    amount: Decimal
    direction: str
    currency: str
    merchant: str | None
    merchant_raw: str | None
    category_id: int | None
    category_source: str | None
    transaction_date: datetime
    balance_after: Decimal | None
    notes: str | None
    is_recurring: bool
    status: str
    created_at: datetime

    class Config:
        from_attributes = True


class TransactionUpdate(BaseModel):
    category_id: int | None = None
    merchant: str | None = None
    notes: str | None = None
    status: str | None = None
    is_recurring: bool | None = None


class TransactionCreate(BaseModel):
    account_id: int | None = None
    amount: Decimal
    direction: str
    currency: str = "USD"
    merchant: str | None = None
    category_id: int | None = None
    transaction_date: datetime
    balance_after: Decimal | None = None
    notes: str | None = None


class TransactionListOut(BaseModel):
    items: list[TransactionOut]
    total: int
    page: int
    page_size: int
