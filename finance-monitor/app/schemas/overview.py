from datetime import datetime

from pydantic import BaseModel


class OverviewSubmitRequest(BaseModel):
    text: str


class OverviewOut(BaseModel):
    raw_overview_text: str | None
    structured_summary: dict | None
    updated_at: datetime | None

    class Config:
        from_attributes = True


class OverviewConfirmRequest(BaseModel):
    structured_summary: dict
