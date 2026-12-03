from fastapi import FastAPI
from app.database import Base, engine
from app.routers import auth, expenses

Base.metadata.create_all(bind=engine)

app=FastAPI(title="Expense Tracker")
app.include_router(auth.router)
app.include_router(expenses.router)

@app.get("/", tags=["System"])
def root():
    return {"message": "Expense Tracker API Works"}

@app.get("/health", tags=["System"])
def health():
    return {"status": "ok"}