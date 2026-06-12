"""Budget tracking and alerts."""
import logging
from datetime import date, datetime, timezone
from calendar import monthrange

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.alerts.ntfy import send_ntfy
from app.models.alert import Alert
from app.models.budget import Budget
from app.models.category import Category
from app.models.transaction import Transaction

logger = logging.getLogger(__name__)

# Trigger an alert once spending crosses this fraction of the monthly limit.
WARNING_THRESHOLD = 0.9


def _month_bounds(today: date) -> tuple[datetime, datetime]:
    start = datetime(today.year, today.month, 1, tzinfo=timezone.utc)
    last_day = monthrange(today.year, today.month)[1]
    end = datetime(today.year, today.month, last_day, 23, 59, 59, tzinfo=timezone.utc)
    return start, end


def get_budget_status(db: Session) -> list[dict]:
    """Return current-month spending vs budget for each category with an active budget."""
    today = date.today()
    month_start, month_end = _month_bounds(today)

    budgets = db.execute(
        select(Budget).where(Budget.effective_from <= today)
    ).scalars().all()

    # Use the latest budget per category (highest effective_from <= today).
    latest_by_category: dict[int, Budget] = {}
    for b in budgets:
        existing = latest_by_category.get(b.category_id)
        if existing is None or b.effective_from > existing.effective_from:
            latest_by_category[b.category_id] = b

    categories = {c.id: c for c in db.execute(select(Category)).scalars().all()}
    results = []

    for category_id, budget in latest_by_category.items():
        spent = db.execute(
            select(Transaction).where(
                Transaction.category_id == category_id,
                Transaction.direction == "debit",
                Transaction.transaction_date >= month_start,
                Transaction.transaction_date <= month_end,
            )
        ).scalars().all()

        total_spent = sum(float(t.amount) for t in spent)
        limit = float(budget.monthly_limit)
        results.append({
            "category_id": category_id,
            "category_name": categories.get(category_id).name if categories.get(category_id) else "Unknown",
            "monthly_limit": limit,
            "spent": total_spent,
            "remaining": limit - total_spent,
            "percent_used": (total_spent / limit * 100) if limit else 0,
        })

    return results


def run_budget_check(db: Session) -> list[Alert]:
    """Check budget status for each category and create alerts when over/near limit."""
    statuses = get_budget_status(db)
    created_alerts = []

    month_start, _ = _month_bounds(date.today())

    for status in statuses:
        if status["percent_used"] < WARNING_THRESHOLD * 100:
            continue

        over_budget = status["percent_used"] >= 100
        alert_type = "budget_exceeded" if over_budget else "budget_warning"
        title = "Budget exceeded" if over_budget else "Approaching budget limit"
        message = (
            f"{status['category_name']}: spent {status['spent']:.2f} of "
            f"{status['monthly_limit']:.2f} ({status['percent_used']:.0f}%)"
        )

        # Avoid re-alerting for the same category/type within the same month.
        existing = db.execute(
            select(Alert).where(
                Alert.alert_type == alert_type,
                Alert.title.contains(status["category_name"]),
                Alert.created_at >= month_start,
            )
        ).first()
        if existing:
            continue

        alert = Alert(
            alert_type=alert_type,
            severity="critical" if over_budget else "warning",
            title=f"{title}: {status['category_name']}",
            message=message,
            related_account_id=None,
        )
        db.add(alert)
        db.flush()
        if send_ntfy(title, message, priority="high" if over_budget else "default", tags=["moneybag"]):
            alert.sent_at = datetime.now(timezone.utc)

        created_alerts.append(alert)

    db.commit()
    return created_alerts
