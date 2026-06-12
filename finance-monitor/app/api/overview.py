import json

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_session
from app.models.financial_profile import FinancialProfile
from app.onboarding.overview_parser import merge_overview, parse_overview
from app.schemas.overview import OverviewConfirmRequest, OverviewOut, OverviewSubmitRequest

router = APIRouter(prefix="/api/overview", tags=["overview"], dependencies=[Depends(require_session)])


def _get_profile(db: Session) -> FinancialProfile | None:
    return db.execute(select(FinancialProfile).where(FinancialProfile.id == 1)).scalar_one_or_none()


@router.get("", response_model=OverviewOut)
def get_overview(db: Session = Depends(get_db)):
    profile = _get_profile(db)
    if not profile:
        return OverviewOut(raw_overview_text=None, structured_summary=None, updated_at=None)

    structured = json.loads(profile.structured_summary) if profile.structured_summary else None
    return OverviewOut(
        raw_overview_text=profile.raw_overview_text,
        structured_summary=structured,
        updated_at=profile.updated_at,
    )


@router.post("", response_model=OverviewOut)
def submit_overview(payload: OverviewSubmitRequest, db: Session = Depends(get_db)):
    """Parse free-text financial overview into a structured proposal (not yet saved)."""
    profile = _get_profile(db)

    if profile and profile.structured_summary:
        existing = json.loads(profile.structured_summary)
        structured = merge_overview(existing, payload.text)
    else:
        structured = parse_overview(payload.text)

    return OverviewOut(
        raw_overview_text=payload.text,
        structured_summary=structured,
        updated_at=profile.updated_at if profile else None,
    )


@router.post("/confirm", response_model=OverviewOut)
def confirm_overview(payload: OverviewConfirmRequest, db: Session = Depends(get_db)):
    """Save the (possibly edited) structured profile proposal."""
    profile = _get_profile(db)

    if not profile:
        profile = FinancialProfile(id=1)
        db.add(profile)

    profile.structured_summary = json.dumps(payload.structured_summary)

    db.commit()
    db.refresh(profile)

    return OverviewOut(
        raw_overview_text=profile.raw_overview_text,
        structured_summary=payload.structured_summary,
        updated_at=profile.updated_at,
    )
