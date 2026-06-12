"""Detect anomalous spending using rolling per-category statistics."""
import logging
import statistics
from collections import defaultdict
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.alerts.ntfy import send_ntfy
from app.models.alert import Alert
from app.models.category import Category
from app.models.transaction import Transaction

logger = logging.getLogger(__name__)

LOOKBACK_WEEKS = 8
STDDEV_THRESHOLD = 2.5


def detect_anomalies(db: Session) -> list[int]:
    """Flag transactions in the most recent week that deviate >2.5 stddev from the
    per-category weekly spending average over the prior 8 weeks.

    Creates 'unusual_spending' alerts for flagged transactions.

    Returns a list of transaction ids flagged.
    """
    now = datetime.now(timezone.utc)
    lookback_start = now - timedelta(weeks=LOOKBACK_WEEKS)
    current_week_start = now - timedelta(weeks=1)

    transactions = db.execute(
        select(Transaction)
        .where(
            Transaction.direction == "debit",
            Transaction.transaction_date >= lookback_start,
            Transaction.category_id.is_not(None),
        )
        .order_by(Transaction.transaction_date.asc())
    ).scalars().all()

    # Group historical (prior to current week) weekly totals per category.
    weekly_totals: dict[int, dict[int, float]] = defaultdict(lambda: defaultdict(float))
    current_week_txs: dict[int, list[Transaction]] = defaultdict(list)

    for tx in transactions:
        tx_date = tx.transaction_date
        if tx_date.tzinfo is None:
            tx_date = tx_date.replace(tzinfo=timezone.utc)

        week_index = (now - tx_date).days // 7

        if tx_date >= current_week_start:
            current_week_txs[tx.category_id].append(tx)
        else:
            weekly_totals[tx.category_id][week_index] += float(tx.amount)

    flagged_ids = []
    categories = {c.id: c for c in db.execute(select(Category)).scalars().all()}

    for category_id, txs in current_week_txs.items():
        history = list(weekly_totals.get(category_id, {}).values())
        if len(history) < 3:
            continue

        mean = statistics.mean(history)
        try:
            stdev = statistics.stdev(history)
        except statistics.StatisticsError:
            stdev = 0.0

        if stdev == 0:
            continue

        current_total = sum(float(t.amount) for t in txs)
        z_score = (current_total - mean) / stdev

        if z_score > STDDEV_THRESHOLD:
            category_name = categories.get(category_id).name if categories.get(category_id) else "Unknown"
            largest_tx = max(txs, key=lambda t: float(t.amount))

            title = "Unusual spending detected"
            message = (
                f"{category_name}: spent {largest_tx.currency} {current_total:.2f} this week, "
                f"vs avg {mean:.2f} (+{z_score:.1f} stddev)"
            )
            alert = Alert(
                alert_type="unusual_spending",
                severity="warning",
                title=title,
                message=message,
                related_transaction_id=largest_tx.id,
                related_account_id=largest_tx.account_id,
            )
            db.add(alert)
            db.flush()
            if send_ntfy(title, message, priority="high", tags=["chart_with_upwards_trend"]):
                alert.sent_at = datetime.now(timezone.utc)

            flagged_ids.extend(t.id for t in txs)

    db.commit()
    return flagged_ids
