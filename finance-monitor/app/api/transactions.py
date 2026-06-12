from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_session
from app.models.transaction import Transaction
from app.schemas.transaction import TransactionListOut, TransactionOut, TransactionUpdate

router = APIRouter(prefix="/api/transactions", tags=["transactions"], dependencies=[Depends(require_session)])


@router.get("", response_model=TransactionListOut)
def list_transactions(
    from_: datetime | None = None,
    to: datetime | None = None,
    account_id: int | None = None,
    category_id: int | None = None,
    page: int = 1,
    page_size: int = 50,
    db: Session = Depends(get_db),
):
    query = select(Transaction)

    if from_:
        query = query.where(Transaction.transaction_date >= from_)
    if to:
        query = query.where(Transaction.transaction_date <= to)
    if account_id:
        query = query.where(Transaction.account_id == account_id)
    if category_id:
        query = query.where(Transaction.category_id == category_id)

    total = db.execute(select(func.count()).select_from(query.subquery())).scalar_one()

    query = query.order_by(Transaction.transaction_date.desc())
    items = db.execute(query.offset((page - 1) * page_size).limit(page_size)).scalars().all()

    return TransactionListOut(
        items=[TransactionOut.model_validate(t) for t in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get("/{transaction_id}", response_model=TransactionOut)
def get_transaction(transaction_id: int, db: Session = Depends(get_db)):
    tx = db.get(Transaction, transaction_id)
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")
    return tx


@router.patch("/{transaction_id}", response_model=TransactionOut)
def update_transaction(transaction_id: int, payload: TransactionUpdate, db: Session = Depends(get_db)):
    tx = db.get(Transaction, transaction_id)
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")

    data = payload.model_dump(exclude_unset=True)
    if "category_id" in data:
        tx.category_source = "manual"
    for field, value in data.items():
        setattr(tx, field, value)

    db.commit()
    return tx


@router.delete("/{transaction_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_transaction(transaction_id: int, db: Session = Depends(get_db)):
    tx = db.get(Transaction, transaction_id)
    if not tx:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Transaction not found")

    db.delete(tx)
    db.commit()
    return None
