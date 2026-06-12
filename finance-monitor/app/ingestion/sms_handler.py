"""Handler for inbound SMS ingestion (called from the /api/ingest/sms endpoint)."""
from datetime import datetime

from sqlalchemy.orm import Session

from app.ingestion.pipeline import process_raw_message
from app.models.raw_message import RawMessage


def handle_sms(db: Session, sender: str, body: str, received_at: datetime | None = None) -> RawMessage:
    """Process an inbound SMS message forwarded from the iOS Shortcut."""
    return process_raw_message(db, source="sms", sender=sender, body=body, received_at=received_at)
