from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analysis.advisor import answer_question, generate_weekly_digest
from app.api.deps import get_db, require_session
from app.models.advice_log import AdviceLog
from app.schemas.advice import AdviceAskRequest, AdviceLogOut, AdviceOut

router = APIRouter(prefix="/api/advice", tags=["advice"], dependencies=[Depends(require_session)])


@router.get("/digest", response_model=AdviceOut)
def get_digest(db: Session = Depends(get_db)):
    advice_text = generate_weekly_digest(db)
    return AdviceOut(advice_text=advice_text, advice_type="digest")


@router.post("/ask", response_model=AdviceOut)
def ask_question(payload: AdviceAskRequest, db: Session = Depends(get_db)):
    advice_text = answer_question(db, payload.question)
    return AdviceOut(advice_text=advice_text, advice_type="ask")


@router.get("/history", response_model=list[AdviceLogOut])
def get_history(limit: int = 20, db: Session = Depends(get_db)):
    entries = db.execute(
        select(AdviceLog).order_by(AdviceLog.created_at.desc()).limit(limit)
    ).scalars().all()
    return entries
