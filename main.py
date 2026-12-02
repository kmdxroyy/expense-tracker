from datetime import date
from fastapi import FastAPI, Depends, HTTPException, Response
from pydantic import BaseModel, ConfigDict
from sqlalchemy import select, func
from sqlalchemy.orm import Session
from database import Base, engine, get_db
from models import ExpenseDB, UserDB
from security import hash_password, verify_password, create_access_token, decode_access_token
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer

Base.metadata.create_all(bind=engine)
app = FastAPI(title="Expense Tracker")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

class ExpenseCreate(BaseModel):
    amount: float
    category: str
    date: date
    comment: str | None = None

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

def get_current_user(
        token: str = Depends(oauth2_scheme),
        db: Session = Depends(get_db),
) -> UserDB:
    user_id = decode_access_token(token)
    user = db.get(UserDB, user_id) if user_id is not None else None
    if user is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user

def get_own_expense(db: Session, expense_id: int, user: UserDB) -> ExpenseDB:
    expense = db.get(ExpenseDB, expense_id)
    if expense is None or expense.user_id != user.id:
        raise HTTPException(status_code=404, detail = "Expense not found")
    return expense

@app.get("/")
def root():
    return {"Message": "Expense Tracker API Works"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/register", response_model=UserOut, status_code=201)
def register(data: UserCreate, db: Session = Depends(get_db)):
    existing = db.scalar(select(UserDB).where(UserDB.email == data.email))
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")
    user = UserDB(email=data.email, hashed_password=hash_password(data.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return user

@app.post("/login")
def login(
        form: OAuth2PasswordRequestForm = Depends(),
        db: Session = Depends(get_db),
):
    user = db.scalar(select(UserDB).where(UserDB.email == form.username))
    if user is None or not verify_password(form.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    return {"access_token": create_access_token(user.id), "token_type": "bearer"}

@app.post("/expenses", response_model=Expense, status_code=201)
def create_expense(data: ExpenseCreate, db: Session = Depends(get_db), user: UserDB = Depends(get_current_user)):
    expense = ExpenseDB(**data.model_dump(), user_id=user.id)
    db.add(expense)
    db.commit()
    db.refresh(expense)
    return expense

@app.get("/expenses/stats")
def expenses_stats(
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
    rows = db.execute(category_query).all()
    by_category = [
        {"category": category, "total": round(total, 2), "count": count}
        for category, total, count in rows
    ]
    by_month = [
        {"month": m, "total": round(total, 2), "count": count}
        for m, total, count in db.execute(month_query).all()
    ]
    total=round(sum(item["total"] for item in by_category), 2)
    return {"total": total, "by_category": by_category, "by_month": by_month}

@app.get("/expenses", response_model=list[Expense])
def list_expenses(
        category: str | None=None,
        date_from: date | None=None,
        date_to: date | None = None,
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


@app.get("/expenses/{expense_id}", response_model=Expense)
def get_expense(expense_id: int, db: Session = Depends(get_db), user: UserDB = Depends(get_current_user)):
    return get_own_expense(db, expense_id, user)

@app.put("/expenses/{expense_id}", response_model=Expense)
def update_expense(expense_id: int, data: ExpenseCreate, db: Session = Depends(get_db), user: UserDB = Depends(get_current_user)):
    expense = get_own_expense(db, expense_id, user)
    for field, value in data.model_dump().items():
        setattr(expense, field, value)
    db.commit()
    db.refresh(expense)
    return expense

@app.delete("/expenses/{expense_id}", status_code=204)
def delete_expense(expense_id: int, db: Session = Depends(get_db), user: UserDB = Depends(get_current_user)):
    expense = get_own_expense(db, expense_id, user)
    db.delete(expense)
    db.commit()
    return Response(status_code=204)