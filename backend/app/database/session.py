from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, DeclarativeBase, Session
from typing import Generator

from app.core.config import get_settings

settings = get_settings()
DATABASE_URL = settings.sqlalchemy_database_url()
if not DATABASE_URL:
    raise RuntimeError(
        "PostgreSQL configuration is missing. Set DATABASE_URL or "
        "SUPABASE_DB_HOST, SUPABASE_DB_USER, and SUPABASE_DB_PASSWORD."
    )
if not (
    DATABASE_URL.startswith("postgresql://")
    or DATABASE_URL.startswith("postgresql+")
):
    raise RuntimeError("DATABASE_URL must use PostgreSQL. SQLite and JSON storage are not supported.")

connect_args = {}
ca_path = settings.resolved_ssl_ca_path()
if ca_path and ca_path.is_file():
    connect_args["sslmode"] = "verify-full"
    connect_args["sslrootcert"] = str(ca_path)
elif "supabase" in (settings.SUPABASE_DB_HOST or ""):
    connect_args["sslmode"] = "require"

engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
    connect_args=connect_args,
)

SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False, expire_on_commit=False, class_=Session)


class Base(DeclarativeBase):
    pass


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
