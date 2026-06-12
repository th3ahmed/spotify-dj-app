from datetime import datetime

from pydantic import BaseModel


class AlertOut(BaseModel):
    id: int
    alert_type: str
    severity: str
    title: str
    message: str
    related_transaction_id: int | None
    related_account_id: int | None
    created_at: datetime
    sent_at: datetime | None
    acknowledged: bool

    class Config:
        from_attributes = True


class AlertTestRequest(BaseModel):
    title: str = "Test Alert"
    message: str = "This is a test alert from Finance Monitor."
