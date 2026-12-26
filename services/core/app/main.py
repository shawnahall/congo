from fastapi import FastAPI
from sqlalchemy import text

from app.addresses.router import router as addresses_router
from app.auth.router import router as auth_router
from app.cart.router import router as cart_router
from app.catalog.router import router as catalog_router
from app.config import settings
from app.db import DbSession
from app.orders.router import router as orders_router

app = FastAPI(
    title="Congo Core API",
    openapi_url="/openapi.json" if settings.docs_enabled else None,
    swagger_ui_init_oauth={
        "clientId": "congo-docs",
        "usePkceWithAuthorizationCodeGrant": True,
        "scopes": "openid profile email",
    },
)
app.include_router(auth_router)
app.include_router(catalog_router)
app.include_router(orders_router)
app.include_router(cart_router)
app.include_router(addresses_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/health/db")
def health_db(db: DbSession) -> dict[str, str]:
    db.execute(text("SELECT 1"))
    return {"status": "ok"}
