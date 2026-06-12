from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Rule(Base):
    __tablename__ = "rules"

    id: Mapped[int] = mapped_column(primary_key=True)
    rule_type: Mapped[str] = mapped_column(String(30), nullable=False)  # 'categorization'|'alert'|'budget'
    match_field: Mapped[str] = mapped_column(String(30), nullable=False)  # 'merchant'|'merchant_raw'|...
    match_pattern: Mapped[str] = mapped_column(String(255), nullable=False)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), nullable=True)
    budget_amount: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    alert_config: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON-encoded
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    priority: Mapped[int] = mapped_column(Integer, default=100, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
