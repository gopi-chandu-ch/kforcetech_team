from contextlib import contextmanager
from typing import Any, Iterator

import psycopg2
from psycopg2.extras import Json, RealDictCursor

from app.core.config import get_settings

_settings = get_settings()


@contextmanager
def get_connection() -> Iterator[Any]:
    ca = _settings.resolved_ssl_ca_path()
    connection = psycopg2.connect(
        host=_settings.SUPABASE_DB_HOST,
        port=_settings.SUPABASE_DB_PORT,
        dbname=_settings.SUPABASE_DB_NAME,
        user=_settings.SUPABASE_DB_USER,
        password=_settings.SUPABASE_DB_PASSWORD,
        sslmode="verify-full" if ca and ca.is_file() else "require",
        sslrootcert=str(ca) if ca and ca.is_file() else None,
        connect_timeout=10,
        cursor_factory=RealDictCursor,
    )
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def json_value(value: dict[str, Any]) -> Json:
    return Json(value)
