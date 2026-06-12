"""APScheduler background jobs."""
import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.analysis.anomaly import detect_anomalies
from app.analysis.budgets import run_budget_check
from app.analysis.subscriptions import detect_subscriptions
from app.analysis.advisor import generate_weekly_digest
from app.config import get_settings
from app.db import SessionLocal
from app.ingestion.imap_poller import poll_imap

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


def job_poll_imap():
    settings = get_settings()
    if not settings.IMAP_HOST:
        logger.debug("IMAP not configured; skipping poll_imap job")
        return
    try:
        count = poll_imap()
        if count:
            logger.info("IMAP poll processed %s message(s)", count)
    except Exception:  # noqa: BLE001
        logger.exception("poll_imap job failed")


def job_run_alert_checks():
    """Re-check low balances on all accounts (large-tx alerts are checked at ingest time)."""
    from sqlalchemy import select

    from app.alerts.triggers import check_low_balance
    from app.models.account import Account

    db = SessionLocal()
    try:
        accounts = db.execute(select(Account).where(Account.is_active.is_(True))).scalars().all()
        for account in accounts:
            try:
                check_low_balance(db, account)
            except Exception:  # noqa: BLE001
                logger.exception("check_low_balance failed for account id=%s", account.id)
    finally:
        db.close()


def job_run_subscription_detection():
    db = SessionLocal()
    try:
        detect_subscriptions(db)
    except Exception:  # noqa: BLE001
        logger.exception("subscription detection job failed")
    finally:
        db.close()


def job_run_anomaly_detection():
    db = SessionLocal()
    try:
        detect_anomalies(db)
    except Exception:  # noqa: BLE001
        logger.exception("anomaly detection job failed")
    finally:
        db.close()


def job_run_budget_check():
    db = SessionLocal()
    try:
        run_budget_check(db)
    except Exception:  # noqa: BLE001
        logger.exception("budget check job failed")
    finally:
        db.close()


def job_run_weekly_digest():
    db = SessionLocal()
    try:
        generate_weekly_digest(db)
    except Exception:  # noqa: BLE001
        logger.exception("weekly digest job failed")
    finally:
        db.close()


def start_scheduler() -> BackgroundScheduler:
    """Configure and start the background job scheduler."""
    scheduler.add_job(job_poll_imap, "interval", minutes=10, id="poll_imap", replace_existing=True)
    scheduler.add_job(job_run_alert_checks, "interval", minutes=30, id="run_alert_checks", replace_existing=True)
    scheduler.add_job(job_run_subscription_detection, "cron", hour=2, id="run_subscription_detection", replace_existing=True)
    scheduler.add_job(job_run_anomaly_detection, "cron", hour=3, id="run_anomaly_detection", replace_existing=True)
    scheduler.add_job(job_run_budget_check, "cron", hour=4, id="run_budget_check", replace_existing=True)
    scheduler.add_job(job_run_weekly_digest, "cron", day_of_week="mon", hour=7, id="run_weekly_digest", replace_existing=True)

    scheduler.start()
    return scheduler
