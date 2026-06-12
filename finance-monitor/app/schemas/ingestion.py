from datetime import datetime

from pydantic import BaseModel


class SMSIngestRequest(BaseModel):
    sender: str
    body: str
    received_at: datetime | None = None


class RawMessageOut(BaseModel):
    id: int
    source: str
    sender: str | None
    body: str
    received_at: datetime
    processed_at: datetime | None
    parser_used: str | None
    parse_status: str
    parse_error: str | None
    resulting_transaction_id: int | None

    class Config:
        from_attributes = True


class RawMessageResolveRequest(BaseModel):
    account_id: int | None = None
    category_id: int | None = None
    amount: float | None = None
    direction: str | None = None
    merchant: str | None = None
    transaction_date: datetime | None = None
