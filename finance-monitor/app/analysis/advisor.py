"""Generate AI-powered financial advice and weekly digests."""
import json
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analysis.budgets import get_budget_status
from app.llm.client import call_claude
from app.models.account import Account
from app.models.advice_log import AdviceLog
from app.models.category import Category
from app.models.financial_profile import FinancialProfile
from app.models.transaction import Transaction
from app.redaction import redact

logger = logging.getLogger(__name__)

_DIGEST_SYSTEM_PROMPT = """You are a friendly, pragmatic personal finance advisor. You will be \
given a summary of the user's accounts, recent spending by category, budget status, and their \
financial profile/goals. Write a concise weekly digest (plain text, 150-300 words) covering: \
notable spending patterns, progress toward goals/budgets, and 1-3 concrete, actionable \
suggestions. Be direct and specific. Do not repeat raw numbers verbatim in a robotic way -
write naturally."""

_ASK_SYSTEM_PROMPT = """You are a friendly, pragmatic personal finance advisor with access to \
the user's financial summary below. Answer the user's question concisely and concretely, \
referencing relevant numbers from the summary where helpful. If you don't have enough \
information to answer confidently, say so."""


def _build_financial_context(db: Session, days: int = 30) -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    accounts = db.execute(select(Account).where(Account.is_active.is_(True))).scalars().all()
    account_summary = [
        {
            "name": a.name,
            "type": a.account_type,
            "balance": float(a.current_balance) if a.current_balance is not None else None,
            "currency": a.currency,
        }
        for a in accounts
    ]

    transactions = db.execute(
        select(Transaction).where(
            Transaction.direction == "debit",
            Transaction.transaction_date >= cutoff,
        )
    ).scalars().all()

    categories = {c.id: c.name for c in db.execute(select(Category)).scalars().all()}
    spending_by_category: dict[str, float] = {}
    for t in transactions:
        cat_name = categories.get(t.category_id, "Uncategorized")
        spending_by_category[cat_name] = spending_by_category.get(cat_name, 0.0) + float(t.amount)

    budget_status = get_budget_status(db)

    profile = db.execute(select(FinancialProfile).where(FinancialProfile.id == 1)).scalar_one_or_none()
    structured_summary = None
    if profile and profile.structured_summary:
        try:
            structured_summary = json.loads(profile.structured_summary)
        except json.JSONDecodeError:
            structured_summary = None

    return {
        "accounts": account_summary,
        "spending_last_30_days_by_category": spending_by_category,
        "budget_status": budget_status,
        "financial_profile": structured_summary,
    }


def generate_weekly_digest(db: Session) -> str:
    """Aggregate recent spending/budget data, send a redacted summary to Claude, and store
    the resulting advice in advice_log. Returns the advice text."""
    context = _build_financial_context(db)
    context_json = redact(json.dumps(context, default=str))

    advice_text = call_claude(_DIGEST_SYSTEM_PROMPT, context_json, max_tokens=600)

    log_entry = AdviceLog(
        prompt_context=context_json,
        advice_text=advice_text,
        advice_type="digest",
    )
    db.add(log_entry)
    db.commit()

    return advice_text


def answer_question(db: Session, question: str) -> str:
    """Answer an ad-hoc financial question using the user's current financial context."""
    context = _build_financial_context(db)
    context_json = redact(json.dumps(context, default=str))
    redacted_question = redact(question)

    user_message = f"Financial summary:\n{context_json}\n\nQuestion: {redacted_question}"
    advice_text = call_claude(_ASK_SYSTEM_PROMPT, user_message, max_tokens=600)

    log_entry = AdviceLog(
        prompt_context=context_json,
        advice_text=advice_text,
        advice_type="ask",
    )
    db.add(log_entry)
    db.commit()

    return advice_text
