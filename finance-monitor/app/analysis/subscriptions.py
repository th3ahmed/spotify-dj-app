"""Detect recurring subscriptions from transaction history."""
import logging
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.alerts.ntfy import send_ntfy
from app.models.alert import Alert
from app.models.transaction import Transaction

logger = logging.getLogger(__name__)

LOOKBACK_DAYS = 90
MIN_OCCURRENCES = 3
AMOUNT_TOLERANCE = 0.05  # 5% variation allowed
INTERVAL_TOLERANCE_DAYS = 5


def detect_subscriptions(db: Session) -> list[str]:
    """Detect recurring merchants over the last 90 days.

    Marks matching transactions as is_recurring=True and creates 'new_subscription'
    alerts for merchants not previously flagged as recurring.

    Returns a list of merchant names newly detected as subscriptions.
    """
    cutoff = datetime.now(timezone.utc) - timedelta(days=LOOKBACK_DAYS)

    transactions = db.execute(
        select(Transaction)
        .where(
            Transaction.direction == "debit",
            Transaction.transaction_date >= cutoff,
            Transaction.merchant.is_not(None),
        )
        .order_by(Transaction.transaction_date.asc())
    ).scalars().all()

    by_merchant: dict[str, list[Transaction]] = defaultdict(list)
    for tx in transactions:
        by_merchant[tx.merchant.strip().lower()].append(tx)

    newly_detected = []

    for merchant, txs in by_merchant.items():
        if len(txs) < MIN_OCCURRENCES:
            continue

        amounts = [float(t.amount) for t in txs]
        avg_amount = sum(amounts) / len(amounts)
        if avg_amount == 0:
            continue
        if any(abs(a - avg_amount) / avg_amount > AMOUNT_TOLERANCE for a in amounts):
            continue

        # Check intervals between consecutive transactions are roughly regular.
        dates = sorted(t.transaction_date for t in txs)
        intervals = [(dates[i + 1] - dates[i]).days for i in range(len(dates) - 1)]
        if not intervals:
            continue
        avg_interval = sum(intervals) / len(intervals)
        if avg_interval <= 0:
            continue
        if any(abs(i - avg_interval) > INTERVAL_TOLERANCE_DAYS for i in intervals):
            continue

        already_recurring = all(t.is_recurring for t in txs)

        for t in txs:
            t.is_recurring = True

        if not already_recurring:
            newly_detected.append(txs[-1].merchant)
            title = "New subscription detected"
            message = (
                f"{txs[-1].merchant}: {txs[-1].currency} {avg_amount:.2f} "
                f"every ~{int(round(avg_interval))} days"
            )
            alert = Alert(
                alert_type="new_subscription",
                severity="info",
                title=title,
                message=message,
                related_transaction_id=txs[-1].id,
                related_account_id=txs[-1].account_id,
            )
            db.add(alert)
            db.flush()
            if send_ntfy(title, message, priority="default", tags=["repeat"]):
                alert.sent_at = datetime.now(timezone.utc)

    db.commit()
    return newly_detected
