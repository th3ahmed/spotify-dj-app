from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_session
from app.models.account import Account
from app.schemas.account import AccountCreate, AccountOut, AccountUpdate

router = APIRouter(prefix="/api/accounts", tags=["accounts"], dependencies=[Depends(require_session)])


@router.get("", response_model=list[AccountOut])
def list_accounts(db: Session = Depends(get_db)):
    accounts = db.execute(select(Account).order_by(Account.name)).scalars().all()
    return accounts


@router.post("", response_model=AccountOut, status_code=status.HTTP_201_CREATED)
def create_account(payload: AccountCreate, db: Session = Depends(get_db)):
    account = Account(**payload.model_dump())
    if account.current_balance is not None:
        account.balance_updated_at = datetime.now(timezone.utc)
    db.add(account)
    db.commit()
    return account


@router.patch("/{account_id}", response_model=AccountOut)
def update_account(account_id: int, payload: AccountUpdate, db: Session = Depends(get_db)):
    account = db.get(Account, account_id)
    if not account:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Account not found")

    data = payload.model_dump(exclude_unset=True)
    if "current_balance" in data and data["current_balance"] is not None:
        account.balance_updated_at = datetime.now(timezone.utc)
    for field, value in data.items():
        setattr(account, field, value)

    db.commit()
    return account
