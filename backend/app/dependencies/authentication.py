from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.permissions import ROLE_ADMIN, ROLE_RECRUITER, VALID_ROLES, normalize_role
from app.core.security import decode_token
from app.database.session import get_db
from app.models.entities import Employee

bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
) -> Employee:
    if credentials is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required.")
    try:
        payload = decode_token(credentials.credentials, expected_type="access")
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token.") from None

    user = db.get(Employee, str(payload["sub"]))
    if (
        user is None
        or not user.is_active
        or normalize_role(user.role) not in VALID_ROLES
        or int(payload.get("ver", -1)) != user.token_version
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token.")
    user.role = normalize_role(user.role)
    return user


def get_current_active_user(current_user: Employee = Depends(get_current_user)) -> Employee:
    if not current_user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Inactive user.")
    return current_user


def require_admin(current_user: Employee = Depends(get_current_active_user)) -> Employee:
    if normalize_role(current_user.role) != ROLE_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="ADMIN access is required.")
    return current_user


def require_recruiter(current_user: Employee = Depends(get_current_active_user)) -> Employee:
    if normalize_role(current_user.role) != ROLE_RECRUITER:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="RECRUITER access is required.")
    return current_user
