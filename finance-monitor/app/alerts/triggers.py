"""Alert trigger checks: large transactions and low balances."""
import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.alerts.ntfy import send_ntfy
from app.config import get_settings
from app.models.account import Account
from app.models.alert import Alert
from app.models.transaction import Transaction

logger = logging.getLogger(__name__)


def check_large_transaction(db: Session, transaction: Transaction) -> Alert | None:
    """Create + send an alert if a transaction exceeds the large-transaction threshold."""
    settings = get_settings()
    if transaction.direction != "debit":
        return None
    if float(transaction.amount) < settings.LARGE_TRANSACTION_THRESHOLD:
        return None

    merchant = transaction.merchant or transaction.merchant_raw or "Unknown merchant"
    title = "Large transaction"
    message = f"{transaction.currency} {transaction.amount} at {merchant}"

    alert = Alert(
        alert_type="large_transaction",
        severity="warning",
        title=title,
        message=message,
        related_transaction_id=transaction.id,
        related_account_id=transaction.account_id,
    )
    db.add(alert)
    db.flush()

    sent = send_ntfy(title, message, priority="high", tags=["money_with_wings", "warning"])
    if sent:
        alert.sent_at = datetime.now(timezone.utc)
    db.commit()
    return alert


def check_low_balance(db: Session, account: Account) -> Alert | None:
    """Create + send an alert if an account's balance drops below the low-balance threshold."""
    settings = get_settings()
    if account.current_balance is None:
        return None
    if float(account.current_balance) >= settings.LOW_BALANCE_THRESHOLD:
        return None

    title = "Low balance"
    message = f"{account.name} balance is {account.currency} {account.current_balance}"

    alert = Alert(
        alert_type="low_balance",
        severity="critical",
        title=title,
        message=message,
        related_account_id=account.id,
    )
    db.add(alert)
    db.flush()

    sent = send_ntfy(title, message, priority="urgent", tags=["rotating_light"])
    if sent:
        alert.sent_at = datetime.now(timezone.utc)
    db.commit()
    return alert
