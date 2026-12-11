from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings


def _build_engine():
    url = make_url(settings.DATABASE_URL)

    if url.get_backend_name() == "sqlite":
        # SQLite needs this when used from multiple threads (FastAPI's worker model).
        return create_engine(url, connect_args={"check_same_thread": False})

    connect_args: dict = {}
    if url.host and url.host not in ("localhost", "127.0.0.1") and "sslmode" not in url.query:
        connect_args["sslmode"] = "require"  # Supabase requires TLS
    if url.port == 6543:
        # Supabase *transaction* pooler does not support server-side prepared statements.
        connect_args["prepare_threshold"] = None

    return create_engine(
        url,
        connect_args=connect_args,
        pool_size=settings.DB_POOL_SIZE,
        max_overflow=settings.DB_MAX_OVERFLOW,
        pool_pre_ping=True,  # drop dead connections instead of failing a request
        pool_recycle=settings.DB_POOL_RECYCLE_SECONDS,
    )


engine = _build_engine()
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
