"""Tests run against a separate database (<name>_test), rebuilt once per session.
Each test runs inside a transaction that is rolled back."""

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.crypto import hash_mobile
from app.core.db import get_db
from app.core.passwords import hash_password
from app.core.security import create_access_token
from app.main import app
from app.models import Base, User, UserScope
from app.models.enums import Role

URL = make_url(get_settings().database_url)
TEST_URL = URL.set(database=f"{URL.database}_test")


@pytest.fixture(scope="session")
def engine():
    admin = create_engine(URL.set(database="postgres"), isolation_level="AUTOCOMMIT")
    with admin.connect() as c:
        if not c.scalar(text("SELECT 1 FROM pg_database WHERE datname=:n"),
                        {"n": TEST_URL.database}):
            c.execute(text(f'CREATE DATABASE "{TEST_URL.database}"'))
    admin.dispose()
    eng = create_engine(TEST_URL)
    Base.metadata.drop_all(eng)
    Base.metadata.create_all(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def db(engine):
    conn = engine.connect()
    trans = conn.begin()
    session = Session(bind=conn, join_transaction_mode="create_savepoint", expire_on_commit=False)
    yield session
    session.close()
    trans.rollback()
    conn.close()


@pytest.fixture
def client(db):
    app.dependency_overrides[get_db] = lambda: db
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def make_user(db):
    def _make(role: Role, mobile: str, scopes=(), password: str | None = None) -> User:
        u = User(mobile=mobile, mobile_hash=hash_mobile(mobile), name="Test", role=role,
                 password_hash=hash_password(password) if password else None)
        db.add(u)
        db.flush()
        for st, sid in scopes:
            db.add(UserScope(user_id=u.id, scope_type=st, scope_id=sid))
        db.flush()
        return u

    return _make


@pytest.fixture
def auth():
    def _h(user: User) -> dict:
        return {"Authorization": f"Bearer {create_access_token(user)}"}

    return _h
