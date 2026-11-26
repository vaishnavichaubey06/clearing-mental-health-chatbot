
from fastapi import FastAPI

from app.api import auth, support, doctors
from app.core.errors import register_exception_handlers

app = FastAPI(title="Clearing Support API Test")

register_exception_handlers(app)

app.include_router(auth.router, prefix="/api")
app.include_router(support.router, prefix="/api")
app.include_router(doctors.router, prefix="/api")


@app.get("/health")
def health():
    return {"status": "Support API is running"}
