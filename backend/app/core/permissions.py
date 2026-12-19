from fastapi import HTTPException, status

ROLE_ADMIN = "ADMIN"
ROLE_RECRUITER = "RECRUITER"

# Legacy elevated roles map to the single, equal-permission ADMIN role.
ROLE_SUPER_ADMIN = ROLE_ADMIN
ROLE_MANAGER = ROLE_ADMIN
ROLE_EMPLOYEE = ROLE_ADMIN
ROLE_MARKETING_MANAGER = ROLE_ADMIN
ROLE_CEO = ROLE_ADMIN

LEGACY_ROLE_MAP = {
    "admin": ROLE_ADMIN,
    "hr admin": ROLE_ADMIN,
    "super admin": ROLE_ADMIN,
    "super_admin": ROLE_ADMIN,
    "employee": ROLE_ADMIN,
    "ceo": ROLE_ADMIN,
    "recruiter": ROLE_RECRUITER,
    "manager": ROLE_ADMIN,
    "hiring manager": ROLE_ADMIN,
    "marketing_manager": ROLE_ADMIN,
    "marketing manager": ROLE_ADMIN,
}

VALID_ROLES = {ROLE_ADMIN, ROLE_RECRUITER}


def normalize_role(role: str | None) -> str:
    if not role:
        return ""
    key = role.strip().lower()
    if key in LEGACY_ROLE_MAP:
        return LEGACY_ROLE_MAP[key]
    return key.upper()


def has_any_role(user_role: str, allowed: set[str]) -> bool:
    return normalize_role(user_role) in {normalize_role(r) for r in allowed}


def require_roles(user_role: str, allowed: set[str], action: str = "perform this action") -> None:
    if not has_any_role(user_role, allowed):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=f"You do not have permission to {action}.",
        )
