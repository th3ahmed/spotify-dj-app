"""Rule-based categorization of transactions."""
import re

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.rule import Rule
from app.models.transaction import Transaction


def _field_value(transaction: Transaction, field_name: str) -> str | None:
    return getattr(transaction, field_name, None)


def _rule_matches(transaction: Transaction, rule: Rule) -> bool:
    value = _field_value(transaction, rule.match_field)
    if value is None:
        return False
    value = value.lower()
    pattern = rule.match_pattern.lower()

    # Treat the pattern as a regex if it looks like one, otherwise substring match.
    try:
        if re.search(pattern, value):
            return True
    except re.error:
        pass
    return pattern in value


def apply_categorization_rules(db: Session, transaction: Transaction) -> bool:
    """Apply active categorization rules (ordered by priority) to a transaction.

    Returns True if a rule matched and the transaction was categorized.
    """
    rules = db.execute(
        select(Rule)
        .where(Rule.rule_type == "categorization", Rule.is_active.is_(True))
        .order_by(Rule.priority.asc())
    ).scalars().all()

    for rule in rules:
        if rule.category_id is None:
            continue
        if _rule_matches(transaction, rule):
            transaction.category_id = rule.category_id
            transaction.category_source = "rule"
            return True

    return False


def categorize_transaction(db: Session, transaction: Transaction) -> bool:
    """Categorize a single transaction using rules. Returns True if categorized."""
    if transaction.category_id is not None:
        return True
    return apply_categorization_rules(db, transaction)
