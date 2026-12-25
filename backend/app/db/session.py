from sqlalchemy import URL, create_engine, event
from sqlalchemy.orm import sessionmaker

from app.config import settings


engine = create_engine(
    settings.database_url
    or URL.create(
        "postgresql+psycopg", username="pulse", password=settings.postgres_password,
        host="db", database="pulse",
    ),
    pool_pre_ping=True,
)

if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def enable_foreign_keys(connection, _record):
        connection.execute("PRAGMA foreign_keys=ON")

SessionLocal = sessionmaker(engine, expire_on_commit=False)


def get_db():
    with SessionLocal() as session:
        yield session
