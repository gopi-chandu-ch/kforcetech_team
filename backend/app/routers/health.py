from fastapi import APIRouter, HTTPException
from psycopg2.extras import RealDictCursor

from ..database import get_connection

router = APIRouter(tags=["health"])


@router.get("/api/health")
def health() -> dict[str, object]:
    return {"ok": True, "service": "kforcetech-ats"}


@router.get("/api/health/supabase/database")
def database_health() -> dict[str, object]:
    try:
        with get_connection() as connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute("SELECT 1 AS query_ok, current_setting('ssl') AS ssl")
                result = cursor.fetchone()
    except Exception as error:
        code = getattr(error, "pgcode", None)
        print(f"Supabase database health check failed ({code or type(error).__name__}).")
        raise HTTPException(
            status_code=502,
            detail="Could not connect to Supabase PostgreSQL with verified TLS.",
        ) from None
    return {
        "ok": result["query_ok"] == 1,
        "service": "supabase-database",
        "connected": True,
        "ssl": result["ssl"],
    }
