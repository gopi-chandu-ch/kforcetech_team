from enum import StrEnum

from fastapi import Depends, HTTPException, status


class Role(StrEnum):
    ADMIN = "ADMIN"
    RECRUITER = "RECRUITER"
    VIEWER = "VIEWER"


def require_roles(*roles: Role):
    """TODO: Replace with an authorization dependency after auth is implemented."""

    async def dependency() -> None:
        raise HTTPException(
            status_code=status.HTTP_501_NOT_IMPLEMENTED,
            detail=f"Role authorization is not implemented. Required roles: {roles}",
        )

    return Depends(dependency)
