import json

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.analysis.budgets import get_budget_status
from app.api.deps import get_db, require_session
from app.models.budget import Budget
from app.models.rule import Rule
from app.schemas.budget import BudgetCreate, BudgetOut, BudgetUpdate, RuleCreate, RuleOut, RuleUpdate

router = APIRouter(prefix="/api", tags=["budgets"], dependencies=[Depends(require_session)])


@router.get("/budgets", response_model=list[BudgetOut])
def list_budgets(db: Session = Depends(get_db)):
    return db.execute(select(Budget).order_by(Budget.category_id)).scalars().all()


@router.get("/budgets/status")
def budgets_status(db: Session = Depends(get_db)):
    return get_budget_status(db)


@router.post("/budgets", response_model=BudgetOut, status_code=status.HTTP_201_CREATED)
def create_budget(payload: BudgetCreate, db: Session = Depends(get_db)):
    budget = Budget(**payload.model_dump())
    db.add(budget)
    db.commit()
    return budget


@router.patch("/budgets/{budget_id}", response_model=BudgetOut)
def update_budget(budget_id: int, payload: BudgetUpdate, db: Session = Depends(get_db)):
    budget = db.get(Budget, budget_id)
    if not budget:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Budget not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(budget, field, value)

    db.commit()
    return budget


def _rule_to_out(rule: Rule) -> RuleOut:
    return RuleOut(
        id=rule.id,
        rule_type=rule.rule_type,
        match_field=rule.match_field,
        match_pattern=rule.match_pattern,
        category_id=rule.category_id,
        budget_amount=rule.budget_amount,
        alert_config=json.loads(rule.alert_config) if rule.alert_config else None,
        is_active=rule.is_active,
        priority=rule.priority,
        created_at=rule.created_at,
    )


@router.get("/rules", response_model=list[RuleOut])
def list_rules(db: Session = Depends(get_db)):
    rules = db.execute(select(Rule).order_by(Rule.priority)).scalars().all()
    return [_rule_to_out(r) for r in rules]


@router.post("/rules", response_model=RuleOut, status_code=status.HTTP_201_CREATED)
def create_rule(payload: RuleCreate, db: Session = Depends(get_db)):
    data = payload.model_dump()
    alert_config = data.pop("alert_config")
    rule = Rule(**data, alert_config=json.dumps(alert_config) if alert_config else None)
    db.add(rule)
    db.commit()
    return _rule_to_out(rule)


@router.patch("/rules/{rule_id}", response_model=RuleOut)
def update_rule(rule_id: int, payload: RuleUpdate, db: Session = Depends(get_db)):
    rule = db.get(Rule, rule_id)
    if not rule:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Rule not found")

    data = payload.model_dump(exclude_unset=True)
    if "alert_config" in data:
        alert_config = data.pop("alert_config")
        rule.alert_config = json.dumps(alert_config) if alert_config else None
    for field, value in data.items():
        setattr(rule, field, value)

    db.commit()
    return _rule_to_out(rule)
