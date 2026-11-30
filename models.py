import datetime
from sqlalchemy.orm import Mapped, mapped_column
from database import Base

class ExpenseDB(Base):
    __tablename__ = "Expenses"

    id: Mapped[int] = mapped_column(primary_key=True)
    amount: Mapped[float]
    category: Mapped[str]
    date: Mapped[datetime.date]
    comment: Mapped[str | None]

class UserDB(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    hashed_password: Mapped[str]
