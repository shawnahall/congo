from fastapi import FastAPI
from sqlalchemy import text

from app.auth.router import router as auth_router
from app.catalog.router import router as catalog_router
from app.db import DbSession

app = FastAPI(title="Congo Core API")
app.include_router(catalog_router)
app.include_router(auth_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def health_db(db: DbSession) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
