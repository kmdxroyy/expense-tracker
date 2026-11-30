from datetime import date
from fastapi import FastAPI, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select
from sqlalchemy.orm import Session
from database import Base, engine, get_db
from models import ExpenseDB

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Expense Tracker")

class ExpenseCreate(BaseModel):
    amount: float
    category: str
    date: date
    comment: str | None = None

class Expense(ExpenseCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int

@app.get("/")
def root():
    return {"Message": "Expense Tracker API Works"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/expenses", response_model=Expense, status_code=201)
def create_expense(data: ExpenseCreate, db: Session = Depends(get_db)):
    expense = ExpenseDB(**data.model_dump())
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense

@app.get("/expenses", response_model=list[Expense])
def list_expenses(db: Session = Depends(get_db)):
    return db.scalars(select(ExpenseDB)).all()

@app.get("/expenses/{expense_id}", response_model=Expense)
def get_expense(expense_id: int, db: Session = Depends(get_db)):
    expense = db.get(ExpenseDB, expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    return expense

@app.put("/expenses/{expense_id}", response_model=Expense)
def update_expense(expense_id: int, data: ExpenseCreate, db: Session = Depends(get_db)):
    expense = db.get(ExpenseDB, expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    for field, value in data.model_dump().items():
        setattr(expense, field, value)
    db.commit()
    db.refresh(expense)
    return expense

@app.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int, db: Session = Depends(get_db)):
    expense = db.get(ExpenseDB, expense_id)
    if expense is None:
        raise HTTPException(status_code=404, detail="Expense not found")
    db.delete(expense)
    db.commit()
    return Response(status_code=204)