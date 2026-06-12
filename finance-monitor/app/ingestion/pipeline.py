"""Core ingestion pipeline: turn a raw SMS/email message into a transaction."""
import hashlib
import logging
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.alerts.triggers import check_large_transaction, check_low_balance
from app.categorization.rules import categorize_transaction
from app.models.account import Account
from app.models.raw_message import RawMessage
from app.models.transaction import Transaction
from app.parsing.base import ParseError
from app.parsing.registry import find_parser

logger = logging.getLogger(__name__)


def _dedup_hash(source: str, sender: str, body: str, received_at: datetime) -> str:
    # Round received_at to the minute so near-duplicate webhook retries dedupe correctly,
    # while distinct messages with identical bodies at different times don't collide forever.
    bucket = received_at.strftime("%Y-%m-%d %H:%M")
    raw = f"{source}|{sender}|{body}|{bucket}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


def _resolve_account(db: Session, account_hint: str | None, sender: str | None) -> Account | None:
    """Try to resolve the account a transaction belongs to.

    Matches account_hint or sender against accounts.bank (case-insensitive substring),
    or against account name. Returns None if no confident match is found - the
    transaction is still recorded, just without an account link.
    """
    candidates = db.execute(select(Account).where(Account.is_active.is_(True))).scalars().all()
    if not candidates:
        return None

    for needle in (account_hint, sender):
        if not needle:
            continue
        needle_lower = needle.lower()
        for account in candidates:
            if account.bank and account.bank.lower() in needle_lower:
                return account
            if account.name and account.name.lower() in needle_lower:
                return account

    # If there's exactly one active account, default to it.
    if len(candidates) == 1:
        return candidates[0]

    return None


def process_raw_message(
    db: Session,
    source: str,
    sender: str,
    body: str,
    received_at: datetime | None = None,
) -> RawMessage:
    """Process an incoming SMS/email message end-to-end.

    1. Dedup check via hash of (source, sender, body, minute).
    2. Insert raw_message row.
    3. Find a parser and extract a ParsedTransaction.
    4. Resolve the account.
    5. Insert the transaction, update account balance.
    6. Categorize the transaction.
    7. Run immediate alert checks.
    8. Update raw_message status.

    Returns the RawMessage row (existing one if this was a duplicate).
    """
    received_at = received_at or datetime.now(timezone.utc)
    if received_at.tzinfo is None:
        received_at = received_at.replace(tzinfo=timezone.utc)

    dedup_hash = _dedup_hash(source, sender, body, received_at)

    existing = db.execute(
        select(RawMessage).where(RawMessage.dedup_hash == dedup_hash)
    ).scalar_one_or_none()
    if existing:
        logger.info("Duplicate message ignored (raw_message id=%s)", existing.id)
        return existing

    raw_message = RawMessage(
        source=source,
        sender=sender,
        body=body,
        received_at=received_at,
        dedup_hash=dedup_hash,
        parse_status="pending",
    )
    db.add(raw_message)
    db.flush()

    try:
        parser_key, parsed = find_parser(sender, body)
    except ParseError as exc:
        raw_message.parse_status = "failed"
        raw_message.parse_error = str(exc)
        raw_message.processed_at = datetime.now(timezone.utc)
        db.commit()
        return raw_message
    except Exception as exc:  # noqa: BLE001
        logger.exception("Unexpected error parsing raw_message id=%s", raw_message.id)
        raw_message.parse_status = "failed"
        raw_message.parse_error = f"unexpected error: {exc}"
        raw_message.processed_at = datetime.now(timezone.utc)
        db.commit()
        return raw_message

    raw_message.parser_used = parser_key

    account = _resolve_account(db, parsed.account_hint, sender)

    transaction = Transaction(
        account_id=account.id if account else None,
        raw_message_id=raw_message.id,
        amount=parsed.amount,
        direction=parsed.direction,
        currency=parsed.currency,
        merchant=parsed.merchant,
        merchant_raw=parsed.merchant,
        transaction_date=parsed.transaction_date,
        balance_after=parsed.balance_after,
        category_source=None,
        status="active",
    )
    db.add(transaction)
    db.flush()

    if account and parsed.balance_after is not None:
        account.current_balance = parsed.balance_after
        account.balance_updated_at = datetime.now(timezone.utc)

    categorize_transaction(db, transaction)

    raw_message.resulting_transaction_id = transaction.id
    raw_message.parse_status = "success" if parsed.confidence >= 0.6 else "low_confidence"
    raw_message.processed_at = datetime.now(timezone.utc)

    db.commit()

    # Immediate alert checks (after commit so transaction/account have ids and are persisted).
    try:
        check_large_transaction(db, transaction)
    except Exception:  # noqa: BLE001
        logger.exception("check_large_transaction failed for transaction id=%s", transaction.id)

    if account:
        try:
            check_low_balance(db, account)
        except Exception:  # noqa: BLE001
            logger.exception("check_low_balance failed for account id=%s", account.id)

    return raw_message
