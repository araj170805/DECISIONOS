from collections.abc import Generator
from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import get_settings

settings = get_settings()

connect_args: dict = {}
if settings.DATABASE_URL.startswith("sqlite"):
    connect_args = {"check_same_thread": False}

engine = create_engine(
    settings.DATABASE_URL,
    connect_args=connect_args,
    pool_pre_ping=True,
    pool_recycle=300,
)

if settings.DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_readonly_db() -> Generator[Session, None, None]:
    """Read-only database session for analyst SQL execution."""
    db = SessionLocal()
    try:
        if settings.is_postgres:
            db.execute(text("SET TRANSACTION READ ONLY"))
            db.execute(
                text(f"SET LOCAL statement_timeout = {int(settings.ANALYST_QUERY_TIMEOUT_SECONDS * 1000)}")
            )
        elif settings.DATABASE_URL.startswith("sqlite"):
            db.execute(text("PRAGMA query_only = ON"))
        yield db
        db.rollback()
    finally:
        if settings.DATABASE_URL.startswith("sqlite"):
            try:
                db.execute(text("PRAGMA query_only = OFF"))
            except Exception:
                pass
        db.close()


def check_pgvector_available() -> bool:
    if not settings.is_postgres or not settings.PGVECTOR_ENABLED:
        return False
    try:
        with engine.connect() as conn:
            res = conn.execute(
                text("SELECT 1 FROM pg_extension WHERE extname = 'vector'")
            ).scalar()
            return bool(res)
    except Exception:
        return False
