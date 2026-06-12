"""Ingestion endpoints: SMS webhook + raw message management."""
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_ingest_token, require_session
from app.categorization.rules import categorize_transaction
from app.ingestion.pipeline import process_raw_message
from app.ingestion.sms_handler import handle_sms
from app.models.raw_message import RawMessage
from app.models.transaction import Transaction
from app.schemas.ingestion import RawMessageOut, RawMessageResolveRequest, SMSIngestRequest

router = APIRouter(prefix="/api/ingest", tags=["ingestion"])


@router.post("/sms", dependencies=[Depends(require_ingest_token)])
def ingest_sms(payload: SMSIngestRequest, db: Session = Depends(get_db)):
    raw_message = handle_sms(db, sender=payload.sender, body=payload.body, received_at=payload.received_at)
    return RawMessageOut.model_validate(raw_message)


@router.get("/raw-messages", dependencies=[Depends(require_session)])
def list_raw_messages(
    page: int = 1,
    page_size: int = 50,
    status_filter: str | None = None,
    db: Session = Depends(get_db),
):
    query = select(RawMessage).order_by(RawMessage.received_at.desc())
    if status_filter:
        query = query.where(RawMessage.parse_status == status_filter)

    total = db.execute(select(func.count()).select_from(query.subquery())).scalar_one()

    items = db.execute(query.offset((page - 1) * page_size).limit(page_size)).scalars().all()
    return {
        "items": [RawMessageOut.model_validate(m) for m in items],
        "total": total,
        "page": page,
        "page_size": page_size,
    }


@router.post("/raw-messages/{message_id}/reprocess", dependencies=[Depends(require_session)])
def reprocess_raw_message(message_id: int, db: Session = Depends(get_db)):
    raw_message = db.get(RawMessage, message_id)
    if not raw_message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Raw message not found")

    # Remove the old dedup hash and resulting transaction so it can be reprocessed cleanly.
    if raw_message.resulting_transaction_id:
        tx = db.get(Transaction, raw_message.resulting_transaction_id)
        if tx:
            db.delete(tx)

    sender = raw_message.sender
    body = raw_message.body
    received_at = raw_message.received_at
    source = raw_message.source

    db.delete(raw_message)
    db.commit()

    new_raw = process_raw_message(db, source=source, sender=sender, body=body, received_at=received_at)
    return RawMessageOut.model_validate(new_raw)


@router.post("/raw-messages/{message_id}/resolve", dependencies=[Depends(require_session)])
def resolve_raw_message(message_id: int, payload: RawMessageResolveRequest, db: Session = Depends(get_db)):
    """Manually create a transaction from a raw message that failed automatic parsing."""
    raw_message = db.get(RawMessage, message_id)
    if not raw_message:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Raw message not found")

    if payload.amount is None or payload.direction is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="amount and direction are required")

    transaction = Transaction(
        account_id=payload.account_id,
        raw_message_id=raw_message.id,
        amount=payload.amount,
        direction=payload.direction,
        currency="USD",
        merchant=payload.merchant,
        merchant_raw=payload.merchant,
        category_id=payload.category_id,
        category_source="manual" if payload.category_id else None,
        transaction_date=payload.transaction_date or datetime.now(timezone.utc),
        status="active",
    )
    db.add(transaction)
    db.flush()

    if transaction.category_id is None:
        categorize_transaction(db, transaction)

    raw_message.resulting_transaction_id = transaction.id
    raw_message.parse_status = "success"
    raw_message.parser_used = "manual"
    raw_message.processed_at = datetime.now(timezone.utc)

    db.commit()
    return RawMessageOut.model_validate(raw_message)
