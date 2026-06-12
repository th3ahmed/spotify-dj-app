from datetime import date, datetime

from pydantic import BaseModel


class BudgetCreate(BaseModel):
    category_id: int
    monthly_limit: float
    effective_from: date


class BudgetUpdate(BaseModel):
    monthly_limit: float | None = None
    effective_from: date | None = None


class BudgetOut(BaseModel):
    id: int
    category_id: int
    monthly_limit: float
    effective_from: date
    created_at: datetime

    class Config:
        from_attributes = True


class RuleCreate(BaseModel):
    rule_type: str
    match_field: str
    match_pattern: str
    category_id: int | None = None
    budget_amount: float | None = None
    alert_config: dict | None = None
    is_active: bool = True
    priority: int = 100


class RuleUpdate(BaseModel):
    match_field: str | None = None
    match_pattern: str | None = None
    category_id: int | None = None
    budget_amount: float | None = None
    alert_config: dict | None = None
    is_active: bool | None = None
    priority: int | None = None


class RuleOut(BaseModel):
    id: int
    rule_type: str
    match_field: str
    match_pattern: str
    category_id: int | None
    budget_amount: float | None
    alert_config: dict | None
    is_active: bool
    priority: int
    created_at: datetime

    class Config:
        from_attributes = True
