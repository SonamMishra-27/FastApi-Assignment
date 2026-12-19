"""Database configuration and session management (SQLite + SQLAlchemy)."""
import os

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool

# The database location comes from the environment so tests can use an isolated
# (in-memory) database and never touch the real application database.
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./support_tickets.db")

_engine_kwargs = {}
if DATABASE_URL.startswith("sqlite"):
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
    if DATABASE_URL in ("sqlite://", "sqlite:///:memory:"):
        # One shared connection so every session sees the same in-memory DB.
        _engine_kwargs["poolclass"] = StaticPool

engine = create_engine(DATABASE_URL, **_engine_kwargs)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency: yields a database session and always closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
