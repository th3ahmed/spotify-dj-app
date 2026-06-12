from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.alerts.ntfy import send_ntfy
from app.api.deps import get_db, require_session
from app.models.alert import Alert
from app.schemas.alert import AlertOut, AlertTestRequest

router = APIRouter(prefix="/api/alerts", tags=["alerts"], dependencies=[Depends(require_session)])


@router.get("", response_model=list[AlertOut])
def list_alerts(acknowledged: bool | None = None, limit: int = 100, db: Session = Depends(get_db)):
    query = select(Alert).order_by(Alert.created_at.desc()).limit(limit)
    if acknowledged is not None:
        query = query.where(Alert.acknowledged == acknowledged)
    alerts = db.execute(query).scalars().all()
    return alerts


@router.post("/{alert_id}/ack", response_model=AlertOut)
def acknowledge_alert(alert_id: int, db: Session = Depends(get_db)):
    alert = db.get(Alert, alert_id)
    if not alert:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Alert not found")

    alert.acknowledged = True
    db.commit()
    return alert


@router.post("/test", response_model=AlertOut)
def test_alert(payload: AlertTestRequest, db: Session = Depends(get_db)):
    alert = Alert(
        alert_type="test",
        severity="info",
        title=payload.title,
        message=payload.message,
    )
    db.add(alert)
    db.flush()

    if send_ntfy(payload.title, payload.message, priority="default", tags=["test_tube"]):
        alert.sent_at = datetime.now(timezone.utc)

    db.commit()
    return alert
