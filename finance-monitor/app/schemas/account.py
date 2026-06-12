from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel


class AccountCreate(BaseModel):
    name: str
    bank: str | None = None
    account_type: str | None = None
    currency: str = "USD"
    current_balance: Decimal | None = None


class AccountUpdate(BaseModel):
    name: str | None = None
    bank: str | None = None
    account_type: str | None = None
    currency: str | None = None
    current_balance: Decimal | None = None
    is_active: bool | None = None


class AccountOut(BaseModel):
    id: int
    name: str
    bank: str | None
    account_type: str | None
    currency: str
    current_balance: Decimal | None
    balance_updated_at: datetime | None
    is_active: bool
    created_at: datetime

    class Config:
        from_attributes = True
