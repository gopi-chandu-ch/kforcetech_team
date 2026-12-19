from fastapi import Depends, HTTPException, status
from app.dependencies.authentication import get_current_active_user
from app.models.entities import Employee
from app.core.permissions import normalize_role

class RoleChecker:
    def __init__(self, allowed_roles: set[str]):
        self.allowed_roles = {normalize_role(r) for r in allowed_roles}

    def __call__(self, user: Employee = Depends(get_current_active_user)) -> Employee:
        role = normalize_role(user.role)
        if role not in self.allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions.")
        return user

def require_roles(*roles: str):
    return RoleChecker(set(roles))
