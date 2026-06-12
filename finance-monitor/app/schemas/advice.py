from datetime import datetime

from pydantic import BaseModel


class AdviceAskRequest(BaseModel):
    question: str


class AdviceOut(BaseModel):
    advice_text: str
    advice_type: str


class AdviceLogOut(BaseModel):
    id: int
    advice_text: str
    advice_type: str
    created_at: datetime

    class Config:
        from_attributes = True
