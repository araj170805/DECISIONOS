from contextlib import asynccontextmanager
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api import analyst, auth, dashboard, data_sources, forecast, inventory, logistics, memory, orders
from app.core.config import get_settings
from app.core.database import SessionLocal, engine, get_db
from app.core.middleware import RateLimitMiddleware, SecurityHeadersMiddleware
from app.services.seed_service import ensure_default_roles

settings = get_settings()


@asynccontextmanager
async def lifespan(_app: FastAPI):
    settings.log_safe_startup_status()
    db = SessionLocal()
    try:
        ensure_default_roles(db)
    finally:
        db.close()
    yield


app = FastAPI(
    title="DecisionOS API",
    description="AI-powered business intelligence, forecasting, logistics optimization, approval workflows, and persistent agent memory.",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

app.add_middleware(SecurityHeadersMiddleware)
app.add_middleware(RateLimitMiddleware)
allowed_origins = {settings.FRONTEND_URL}
if settings.ENVIRONMENT == "development":
    allowed_origins.update({"http://localhost:3000", "http://127.0.0.1:3000"})

app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(allowed_origins),
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)

app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(inventory.router)
app.include_router(data_sources.router)
app.include_router(analyst.router)
app.include_router(forecast.router)
app.include_router(logistics.router)
app.include_router(orders.router)
app.include_router(memory.router)


@app.get("/health", tags=["Health"])
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="Database unavailable") from None
    return {
        "status": "ok",
        "database": "connected",
        "service": settings.APP_NAME,
        "version": settings.APP_VERSION,
        "ai_provider": settings.active_ai_provider or "not_configured",
        "database_engine": "postgresql" if settings.is_postgres else "sqlite",
    }
