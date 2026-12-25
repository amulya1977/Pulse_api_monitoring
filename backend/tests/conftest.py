import os
from pathlib import Path
from tempfile import TemporaryDirectory

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete


# Only an explicitly designated test database can override the temporary database.
test_directory = TemporaryDirectory()
os.environ["DATABASE_URL"] = os.environ.get("TEST_DATABASE_URL") or (
    "sqlite:///" + (Path(test_directory.name) / "pulse.sqlite3").as_posix()
)

from app.db.models import Base, User
from app.db.session import SessionLocal, engine
from app.main import app


@pytest.fixture(scope="session", autouse=True)
def prepare_database():
    if engine.dialect.name == "sqlite":
        Base.metadata.create_all(engine)
    yield
    engine.dispose()
    test_directory.cleanup()


@pytest.fixture
def client():
    with TestClient(app) as http:
        http.test_accounts = []
        yield http
        with SessionLocal.begin() as db:
            db.execute(delete(User).where(User.id.in_(http.test_accounts)))
