from fastapi import FastAPI
app = FastAPI(title="Expense-tracker")

@app.get("/")
def root():
    return {"message": "Expense tracker API works"}
@app.get("/health")
def health():
    return {"status": "ok"}