from collections.abc import Generator
from functools import lru_cache

from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session, sessionmaker

from core.config import settings


@lru_cache
def get_engine() -> Engine:
    """Create the engine on demand; SQLAlchemy connects only when used."""
    if not settings.database_url:
        raise RuntimeError(
            "DATABASE_URL is not configured. Set it before enabling database use."
        )
    return create_engine(settings.database_url, pool_pre_ping=True)


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Yield a session for future FastAPI dependencies."""
    with get_session_factory()() as session:
        yield session
