import os
import tempfile
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

_tmp_db = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
_tmp_db.close()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp_db.name.replace(chr(92), '/')}"
os.environ["SECRET_KEY"] = "test-secret-key-at-least-32-chars-long"
os.environ["GOOGLE_API_KEY"] = ""
os.environ["OPENAI_API_KEY"] = ""

from app.core.database import Base, get_db, get_readonly_db  # noqa: E402
import app.models  # noqa: E402, F401
from app.main import app  # noqa: E402
from app.services.seed_service import ensure_default_roles  # noqa: E402

test_engine = create_engine(os.environ["DATABASE_URL"], connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


def override_get_readonly_db():
    db = TestingSessionLocal()
    try:
        yield db
        db.rollback()
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db
app.dependency_overrides[get_readonly_db] = override_get_readonly_db


@pytest.fixture(scope="module")
def client():
    Base.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    ensure_default_roles(db)
    db.close()
    with TestClient(app) as c:
        yield c
    Base.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="module")
def db_session_factory():
    return TestingSessionLocal
