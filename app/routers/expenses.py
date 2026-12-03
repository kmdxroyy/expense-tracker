from datetime import date
from fastapi import APIRouter, Depends, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import get_current_user, get_own_expense
from app.models import ExpenseDB, UserDB
from app.schemas import Expense, ExpenseCreate

router = APIRouter(prefix="/expenses", tags=["expenses"])

@router.post("", response_model=Expense, status_code=201)
def create_expense(
    data: ExpenseCreate,
    db: Session = Depends(get_db),
    user: UserDB = Depends(get_current_user),
):
    expense = ExpenseDB(**data.model_dump(), user_id=user.id)
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense

@router.get("", response_model=list[Expense])
def list_expense(
    category: str | None=None,
    date_from: date | None=None,
    date_to: date | None=None,
    limit: int = 50,
    offset: int = 0,
    db: Session = Depends(get_db),
    user: UserDB = Depends(get_current_user),
):
    query = select(ExpenseDB).where(ExpenseDB.user_id == user.id)
    if category:
        query = query.where(ExpenseDB.category == category)
    if date_from:
        query = query.where(ExpenseDB.date >= date_from)
    if date_to:
        query = query.where(ExpenseDB.date <= date_to)
    query = query.order_by(ExpenseDB.date.desc()).limit(limit).offset(offset)
    return db.scalars(query).all()

@router.get("/stats")
def expense_stats(
    date_from: date | None=None,
    date_to: date | None=None,
    db: Session = Depends(get_db),
    user: UserDB = Depends(get_current_user),
):
    filters = [ExpenseDB.user_id == user.id]
    if date_from:
        filters.append(ExpenseDB.date >= date_from)
    if date_to:
        filters.append(ExpenseDB.date <= date_to)

    category_query = (
        select(ExpenseDB.category, func.sum(ExpenseDB.amount), func.count())
        .where(*filters)
        .group_by(ExpenseDB.category)
    )

    month = func.strftime("%Y-%m", ExpenseDB.date)
    month_query = (
        select(month, func.sum(ExpenseDB.amount), func.count())
        .where(*filters)
        .group_by(month)
        .order_by(month)
    )

    by_category = [
        {"category": category, "total": round(total, 2), "count": count}
        for category, total, count in db.execute(category_query).all()
    ]
    by_month = [
        {"month": m, "total": round(total, 2), "count": count}
        for m, total, count in db.execute(month_query).all()
    ]
    total = round(sum(item["total"] for item in by_category), 2)
    return {"total": total, "by_category": by_category, "by_month": by_month}

@router.get("/{expense_id}", response_model=Expense)
def get_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    user: UserDB = Depends(get_current_user),
):
    return get_own_expense(db, expense_id, user)

@router.put("/{expense_id}", response_model=Expense)
def update_expense(
    expense_id: int,
    data: ExpenseCreate,
    db: Session = Depends(get_db),
    user: UserDB = Depends(get_current_user),
):
    expense = get_own_expense(db, expense_id, user)
    for field, value in data.model_dump().items():
        setattr(expense, field, value)
    db.commit()
    db.refresh(expense)
    return expense

@router.delete("/{expense_id}", status_code=204)
def delete_expense(
    expense_id: int,
    db: Session = Depends(get_db),
    user: UserDB = Depends(get_current_user),
):
    expense = get_own_expense(db, expense_id, user)
    db.delete(expense)
    db.commit()
    return Response(status_code=204)