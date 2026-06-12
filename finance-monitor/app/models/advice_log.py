from datetime import datetime, timezone

from sqlalchemy import DateTime, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class AdviceLog(Base):
    __tablename__ = "advice_log"

    id: Mapped[int] = mapped_column(primary_key=True)
    prompt_context: Mapped[str | None] = mapped_column(Text, nullable=True)  # JSON-encoded
    advice_text: Mapped[str] = mapped_column(Text, nullable=False)
    advice_type: Mapped[str] = mapped_column(String(30), nullable=False)  # 'digest'|'ask'
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )
