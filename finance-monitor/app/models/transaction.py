from datetime import datetime, timezone

from sqlalchemy import Boolean, DateTime, ForeignKey, Index, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class Transaction(Base):
    __tablename__ = "transactions"
    __table_args__ = (
        Index("ix_transactions_transaction_date", "transaction_date"),
        Index("ix_transactions_account_date", "account_id", "transaction_date"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    account_id: Mapped[int | None] = mapped_column(ForeignKey("accounts.id"), nullable=True)
    raw_message_id: Mapped[int | None] = mapped_column(ForeignKey("raw_messages.id"), nullable=True)
    amount: Mapped[float] = mapped_column(Numeric(14, 2), nullable=False)
    direction: Mapped[str] = mapped_column(String(10), nullable=False)  # 'debit' or 'credit'
    currency: Mapped[str] = mapped_column(String(10), default="USD", nullable=False)
    merchant: Mapped[str | None] = mapped_column(String(255), nullable=True)
    merchant_raw: Mapped[str | None] = mapped_column(String(255), nullable=True)
    category_id: Mapped[int | None] = mapped_column(ForeignKey("categories.id"), nullable=True)
    category_source: Mapped[str | None] = mapped_column(String(20), nullable=True)  # 'rule'|'llm'|'manual'
    transaction_date: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    balance_after: Mapped[float | None] = mapped_column(Numeric(14, 2), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_recurring: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="active", nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc), nullable=False
    )

    account: Mapped["Account | None"] = relationship("Account", back_populates="transactions")
    category: Mapped["Category | None"] = relationship("Category")
    raw_message: Mapped["RawMessage | None"] = relationship(
        "RawMessage", foreign_keys=[raw_message_id], back_populates="transactions"
    )
