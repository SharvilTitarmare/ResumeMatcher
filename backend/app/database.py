from typing import Generator

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


def _build_engine():
    db_url = settings.DATABASE_URL
    connect_args = {}
    if db_url.startswith("sqlite"):
        connect_args = {"check_same_thread": False}
    engine = create_engine(
        db_url,
        connect_args=connect_args,
        pool_pre_ping=True,
        future=True,
    )
    if db_url.startswith("sqlite"):
        @event.listens_for(engine, "connect")
        def _set_sqlite_pragma(dbapi_connection, _connection_record):
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA foreign_keys=ON")
            cursor.close()
    return engine


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _sync_missing_columns_sqlite() -> None:
    """Safely add new nullable/default columns to existing SQLite tables without losing data."""
    if not settings.DATABASE_URL.startswith("sqlite"):
        return
    inspector = inspect(engine)
    existing_tables = set(inspector.get_table_names())

    alter_specs = {
        "users": [
            ("profile_picture", "VARCHAR(500)"),
            ("onboarding_completed", "BOOLEAN NOT NULL DEFAULT 0"),
            ("terms_accepted_at", "DATETIME"),
            ("last_login", "DATETIME"),
        ],
        "resumes": [
            ("content_hash", "VARCHAR(64)"),
            ("processing_status", "VARCHAR(40) NOT NULL DEFAULT 'completed'"),
        ],
    }
    with engine.begin() as conn:
        for table_name, cols in alter_specs.items():
            if table_name not in existing_tables:
                continue
            present = {c["name"] for c in inspector.get_columns(table_name)}
            for col_name, ddl in cols:
                if col_name not in present:
                    conn.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {col_name} {ddl}"))


def init_db() -> None:
    """Ensure all database tables and newly added columns exist."""
    from app import models  # noqa: F401
    Base.metadata.create_all(bind=engine)
    _sync_missing_columns_sqlite()
