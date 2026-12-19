import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from psycopg2.extras import RealDictCursor

from . import config
from .database import get_connection

bearer_scheme = HTTPBearer(auto_error=False)


def require_employee_admin(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> str:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Sign in is required.")

    request = Request(
        f"{config.SUPABASE_URL}/auth/v1/user",
        headers={
            "apikey": config.SUPABASE_PUBLISHABLE_KEY,
            "Authorization": f"Bearer {credentials.credentials}",
        },
    )
    try:
        with urlopen(request, timeout=8) as response:
            user = json.loads(response.read())
    except HTTPError as error:
        if error.code in (401, 403):
            raise HTTPException(
                status_code=401,
                detail="Your session is invalid or expired.",
            ) from None
        raise HTTPException(
            status_code=503,
            detail="Supabase Auth is temporarily unavailable.",
        ) from None
    except (URLError, TimeoutError, json.JSONDecodeError):
        raise HTTPException(
            status_code=503,
            detail="Could not verify the Supabase Auth session.",
        ) from None

    try:
        user_id = UUID(user["id"])
        with get_connection() as connection:
            with connection.cursor(cursor_factory=RealDictCursor) as cursor:
                cursor.execute(
                    """
                    SELECT id
                    FROM public.employees
                    WHERE auth_user_id = %s
                      AND is_active = true
                      AND lower(role) IN ('admin', 'hr admin', 'super admin')
                    LIMIT 1
                    """,
                    (str(user_id),),
                )
                employee = cursor.fetchone()
    except Exception as error:
        code = getattr(error, "pgcode", None)
        print(f"Employee authorization database check failed ({code or type(error).__name__}).")
        raise HTTPException(
            status_code=503,
            detail="Could not verify employee administrator access.",
        ) from None

    if not employee:
        raise HTTPException(
            status_code=403,
            detail="An active employee administrator account is required.",
        )
    return str(user_id)
