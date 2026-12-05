import ssl
from collections.abc import Generator
from functools import lru_cache
from pathlib import Path

from sqlalchemy import Engine, create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import Session, sessionmaker

from core.config import settings


def _create_database_engine() -> Engine:
    pooler_values = {
        "SUPABASE_DB_HOST": settings.supabase_db_host,
        "SUPABASE_DB_PORT": settings.supabase_db_port,
        "SUPABASE_DB_NAME": settings.supabase_db_name,
        "SUPABASE_DB_USER": settings.supabase_db_user,
        "SUPABASE_DB_PASSWORD": settings.supabase_db_password,
        "SUPABASE_DB_SSL_CA_PATH": settings.supabase_db_ssl_ca_path,
    }
    pooler_configured = any(
        value is not None and (not isinstance(value, str) or value.strip())
        for value in pooler_values.values()
    )

    if pooler_configured:
        missing = [
            name
            for name, value in pooler_values.items()
            if value is None
            or (isinstance(value, str) and not value.strip())
        ]
        password = settings.supabase_db_password
        if password is not None and not password.get_secret_value():
            missing.append("SUPABASE_DB_PASSWORD")
        if missing:
            raise RuntimeError(
                "Incomplete Supabase database configuration: "
                + ", ".join(missing)
            )
        if password is None:
            raise RuntimeError("Supabase database password is not configured.")

        ca_path = Path(settings.supabase_db_ssl_ca_path or "")
        if not ca_path.is_absolute():
            ca_path = Path(__file__).resolve().parents[1] / ca_path
        if not ca_path.is_file():
            raise FileNotFoundError(
                "Configured Supabase database CA certificate was not found."
            )
        try:
            ssl.create_default_context(cafile=str(ca_path))
        except (OSError, ssl.SSLError) as exc:
            raise RuntimeError(
                "Configured Supabase database CA certificate is invalid."
            ) from exc

        database_url = URL.create(
            "postgresql+psycopg",
            username=settings.supabase_db_user,
            password=password.get_secret_value(),
            host=settings.supabase_db_host,
            port=settings.supabase_db_port,
            database=settings.supabase_db_name,
        )
        return create_engine(
            database_url,
            pool_pre_ping=True,
            connect_args={
                "sslmode": "verify-full",
                "sslrootcert": str(ca_path),
            },
        )

    if not settings.database_url:
        raise RuntimeError(
            "Database is not configured. Set the Supabase pooler settings "
            "or DATABASE_URL before enabling database use."
        )
    return create_engine(settings.database_url, pool_pre_ping=True)


@lru_cache
def get_engine() -> Engine:
    """Create the engine on demand; SQLAlchemy connects only when used."""
    return _create_database_engine()


@lru_cache
def get_session_factory() -> sessionmaker[Session]:
    return sessionmaker(bind=get_engine(), autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """Yield a session for future FastAPI dependencies."""
    with get_session_factory()() as session:
        yield session
