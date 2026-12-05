from enum import StrEnum

from fastapi import Depends, HTTPException, status

from core.security import get_current_employee
from schemas.auth import EmployeeIdentity


class Role(StrEnum):
    ADMIN = "ADMIN"
    RECRUITER = "RECRUITER"
    VIEWER = "VIEWER"


def require_roles(*roles: Role):
    allowed_roles = {role.value for role in roles}

    async def dependency(
        employee: EmployeeIdentity = Depends(get_current_employee),
    ) -> EmployeeIdentity:
        if employee.role.strip().upper() not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You are not authorized to perform this action.",
            )
        return employee

    return dependency
