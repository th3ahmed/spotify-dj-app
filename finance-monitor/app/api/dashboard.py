from collections import defaultdict
from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_session
from app.models.account import Account
from app.models.alert import Alert
from app.models.category import Category
from app.models.transaction import Transaction
from app.schemas.account import AccountOut
from app.schemas.alert import AlertOut
from app.schemas.transaction import TransactionOut

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"], dependencies=[Depends(require_session)])


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db)):
    accounts = db.execute(select(Account).where(Account.is_active.is_(True))).scalars().all()

    today = date.today()
    month_start = datetime(today.year, today.month, 1, tzinfo=timezone.utc)

    month_transactions = db.execute(
        select(Transaction).where(
            Transaction.direction == "debit",
            Transaction.transaction_date >= month_start,
        )
    ).scalars().all()

    total_spent_this_month = sum(float(t.amount) for t in month_transactions)

    recent_transactions = db.execute(
        select(Transaction).order_by(Transaction.transaction_date.desc()).limit(10)
    ).scalars().all()

    active_alerts = db.execute(
        select(Alert).where(Alert.acknowledged.is_(False)).order_by(Alert.created_at.desc()).limit(20)
    ).scalars().all()

    return {
        "accounts": [AccountOut.model_validate(a) for a in accounts],
        "total_spent_this_month": total_spent_this_month,
        "recent_transactions": [TransactionOut.model_validate(t) for t in recent_transactions],
        "active_alerts": [AlertOut.model_validate(a) for a in active_alerts],
    }


@router.get("/spending-trends")
def spending_trends(days: int = 30, db: Session = Depends(get_db)):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    transactions = db.execute(
        select(Transaction).where(
            Transaction.direction == "debit",
            Transaction.transaction_date >= cutoff,
        )
    ).scalars().all()

    categories = {c.id: c.name for c in db.execute(select(Category)).scalars().all()}

    by_day: dict[str, float] = defaultdict(float)
    by_category: dict[str, float] = defaultdict(float)

    for t in transactions:
        day_key = t.transaction_date.date().isoformat()
        by_day[day_key] += float(t.amount)
        cat_name = categories.get(t.category_id, "Uncategorized")
        by_category[cat_name] += float(t.amount)

    return {
        "by_day": dict(sorted(by_day.items())),
        "by_category": dict(by_category),
    }
