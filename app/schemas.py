from datetime import date
from pydantic import BaseModel, ConfigDict

class ExpenseCreate(BaseModel):
    amount: float
    category: str
    date: date
    comment: str | None=None

class Expense(ExpenseCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int

class UserCreate(BaseModel):
    email: str
    password: str

class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    email: str

class Token(BaseModel):
    access_token: str
    token_type: str