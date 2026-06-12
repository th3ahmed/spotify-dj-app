from datetime import datetime, timezone

from sqlalchemy import DateTime, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class FinancialProfile(Base):
    __tablename__ = "financial_profile"

    id: Mapped[int] = mapped_column(primary_key=True)  # always 1, single-row table
    raw_overview_text: Mapped[str | None] = mapped_column(Text, nullable=True)
    structured_summary: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON-encoded
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc),
        nullable=False,
    )
