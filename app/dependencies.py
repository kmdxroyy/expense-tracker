from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session
from app.database import get_db
from app.models import ExpenseDB, UserDB
from app.security import decode_access_token

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> UserDB:
    user_id = decode_access_token(token)
    user = db.get(UserDB, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(
            status_code = 401,
            detail = "Invalid or expired token",
            headers = {"WWW-Authenticate": "Bearer"},
        )
    return user

def get_own_expense(db: Session, expense_id: int, user: UserDB) -> ExpenseDB:
    expense = db.get(ExpenseDB, expense_id)
    if expense is None or expense.user_id != user.id:
        raise HTTPException(status_code=404, detail="Expense not found")
    return expense