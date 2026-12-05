from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import text
from sqlalchemy.orm import Session

from database.connection import get_db
from schemas.auth import EmployeeIdentity
from services.supabase_auth import get_authenticated_user

bearer_scheme = HTTPBearer(auto_error=False)


def get_employee_for_auth_user(
    db: Session,
    auth_user_id: UUID,
) -> EmployeeIdentity:
    employee = db.execute(
        text(
            """
            SELECT id, auth_user_id, full_name, email, role
            FROM public.employees
            WHERE auth_user_id = :auth_user_id AND is_active = TRUE
            """
        ),
        {"auth_user_id": str(auth_user_id)},
    ).mappings().one_or_none()

    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No active employee account is linked to this user.",
        )

    return EmployeeIdentity.model_validate(dict(employee))


async def get_current_employee(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> EmployeeIdentity:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    user = await get_authenticated_user(credentials.credentials)
    return get_employee_for_auth_user(db, user.id)
