from datetime import date
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

app = FastAPI(title="Manage tracker")

class ExpenseCreate(BaseModel):
    amount: float
    category: str
    date: date
    comment: str | None=None

class Expense(ExpenseCreate):
    id: int

expenses: list[Expense] = []
next_id = 1

@app.get("/")
def root():
    return {"Message": "Expense Tracker API Works"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/expenses", response_model=Expense, status_code=201)
def create_expense(data: ExpenseCreate):
    global next_id
    expense = Expense(id=next_id, **data.model_dump())
    next_id += 1
    expenses.append(expense)
    return expense

@app.get("/expenses", response_model=list[Expense])
def list_expenses():
    return expenses

@app.get("/expenses/{expense_id}", response_model=Expense)
def get_expense(expense_id: int):
    for expense in expenses:
        if expense.id == expense_id:
            return expense
    raise HTTPException(status_code=404, detail="Expense not found")