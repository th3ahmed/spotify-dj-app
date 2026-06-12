"""IMAP polling for bank transaction notification emails."""
import email
import logging
from email.header import decode_header
from email.utils import parsedate_to_datetime
from imaplib import IMAP4_SSL

from app.config import get_settings
from app.db import SessionLocal
from app.ingestion.pipeline import process_raw_message

logger = logging.getLogger(__name__)


def _decode_str(value: str | None) -> str:
    if not value:
        return ""
    parts = decode_header(value)
    decoded = []
    for text, encoding in parts:
        if isinstance(text, bytes):
            decoded.append(text.decode(encoding or "utf-8", errors="replace"))
        else:
            decoded.append(text)
    return "".join(decoded)


def _extract_body(msg: email.message.Message) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            content_type = part.get_content_type()
            disposition = part.get("Content-Disposition", "")
            if content_type == "text/plain" and "attachment" not in disposition:
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    return payload.decode(charset, errors="replace")
        # Fall back to first text/html part if no plain text found.
        for part in msg.walk():
            if part.get_content_type() == "text/html":
                payload = part.get_payload(decode=True)
                if payload:
                    charset = part.get_content_charset() or "utf-8"
                    return payload.decode(charset, errors="replace")
        return ""
    else:
        payload = msg.get_payload(decode=True)
        if payload:
            charset = msg.get_content_charset() or "utf-8"
            return payload.decode(charset, errors="replace")
        return str(msg.get_payload())


def poll_imap() -> int:
    """Poll the configured IMAP mailbox for new bank notification emails.

    Skips gracefully (returns 0) if IMAP env vars are not configured.
    Returns the number of messages processed.
    """
    settings = get_settings()
    if not settings.IMAP_HOST or not settings.IMAP_USER or not settings.IMAP_PASSWORD:
        logger.debug("IMAP not configured; skipping poll")
        return 0

    processed = 0
    db = SessionLocal()
    try:
        with IMAP4_SSL(settings.IMAP_HOST, settings.IMAP_PORT) as imap:
            imap.login(settings.IMAP_USER, settings.IMAP_PASSWORD)
            imap.select(settings.IMAP_FOLDER)

            status, data = imap.search(None, "UNSEEN")
            if status != "OK":
                logger.warning("IMAP search failed: %s", status)
                return 0

            message_ids = data[0].split()
            for msg_id in message_ids:
                status, msg_data = imap.fetch(msg_id, "(RFC822)")
                if status != "OK" or not msg_data or not msg_data[0]:
                    continue

                raw_email = msg_data[0][1]
                msg = email.message_from_bytes(raw_email)

                sender = _decode_str(msg.get("From"))
                subject = _decode_str(msg.get("Subject"))
                body = _extract_body(msg)
                full_body = f"Subject: {subject}\n\n{body}"

                date_header = msg.get("Date")
                try:
                    received_at = parsedate_to_datetime(date_header) if date_header else None
                except (TypeError, ValueError):
                    received_at = None

                process_raw_message(
                    db,
                    source="email",
                    sender=sender,
                    body=full_body,
                    received_at=received_at,
                )
                processed += 1

                # Mark as seen so we don't reprocess it.
                imap.store(msg_id, "+FLAGS", "\\Seen")
    except Exception:  # noqa: BLE001
        logger.exception("IMAP polling failed")
    finally:
        db.close()

    return processed
