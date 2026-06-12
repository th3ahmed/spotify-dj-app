"""LLM-based categorization for transactions that rules couldn't classify."""
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.llm.client import call_claude_json
from app.models.category import Category
from app.models.transaction import Transaction
from app.redaction import redact

logger = logging.getLogger(__name__)

_SYSTEM_PROMPT = """You are a personal finance categorization assistant. You will be given a \
list of transactions (id, merchant, amount, direction) and a list of available categories \
(id, name). For each transaction, pick the single best-matching category id. Respond with \
ONLY a JSON object (no markdown, no commentary) of this shape:

{"categorizations": [{"transaction_id": 1, "category_id": 3}, ...]}

If nothing fits well, choose the closest general category (e.g. "Other" / "Miscellaneous")."""


def categorize_uncategorized(db: Session, batch_size: int = 25) -> int:
    """Categorize a batch of uncategorized transactions using Claude.

    Returns the number of transactions updated.
    """
    transactions = db.execute(
        select(Transaction)
        .where(Transaction.category_id.is_(None))
        .order_by(Transaction.transaction_date.desc())
        .limit(batch_size)
    ).scalars().all()

    if not transactions:
        return 0

    categories = db.execute(select(Category)).scalars().all()
    if not categories:
        return 0

    tx_payload = [
        {
            "transaction_id": t.id,
            "merchant": redact(t.merchant or t.merchant_raw or ""),
            "amount": str(t.amount),
            "direction": t.direction,
        }
        for t in transactions
    ]
    cat_payload = [{"category_id": c.id, "name": c.name} for c in categories]

    user_message = (
        f"Transactions:\n{tx_payload}\n\nAvailable categories:\n{cat_payload}"
    )

    try:
        data = call_claude_json(_SYSTEM_PROMPT, user_message, max_tokens=1024)
    except Exception:  # noqa: BLE001
        logger.exception("LLM categorization failed")
        return 0

    valid_category_ids = {c.id for c in categories}
    tx_by_id = {t.id: t for t in transactions}
    updated = 0

    for item in data.get("categorizations", []):
        tx_id = item.get("transaction_id")
        cat_id = item.get("category_id")
        tx = tx_by_id.get(tx_id)
        if tx is None or cat_id not in valid_category_ids:
            continue
        tx.category_id = cat_id
        tx.category_source = "llm"
        updated += 1

    if updated:
        db.commit()

    return updated
