from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from sqlalchemy.orm import Session

from core.security import (
    bearer_scheme,
    get_current_employee,
    get_employee_for_auth_user,
)
from database.connection import get_db
from schemas.auth import (
    AuthSessionResponse,
    EmployeeIdentity,
    LoginRequest,
    RefreshRequest,
    SupabaseSession,
)
from schemas.common import PlaceholderResponse
from services.supabase_auth import (
    refresh_session,
    sign_in_with_password,
    sign_out,
)

router = APIRouter(prefix="/auth", tags=["auth"])


def _session_response(
    session: SupabaseSession,
    employee: EmployeeIdentity,
) -> AuthSessionResponse:
    return AuthSessionResponse(
        access_token=session.access_token,
        refresh_token=session.refresh_token,
        token_type=session.token_type,
        expires_in=session.expires_in,
        expires_at=session.expires_at,
        employee=employee,
    )


async def _employee_for_session(
    session: SupabaseSession,
    db: Session,
) -> EmployeeIdentity:
    try:
        return get_employee_for_auth_user(db, session.user.id)
    except HTTPException:
        await sign_out(session.access_token)
        raise


@router.post("/register", response_model=PlaceholderResponse, status_code=501)
async def register() -> PlaceholderResponse:
    """Employee accounts are provisioned by an administrator."""
    return PlaceholderResponse(
        message="Self-registration is disabled. Contact an administrator."
    )


@router.post("/login", response_model=AuthSessionResponse)
async def login(
    request: LoginRequest,
    db: Session = Depends(get_db),
) -> AuthSessionResponse:
    session = await sign_in_with_password(
        request.email,
        request.password.get_secret_value(),
    )
    employee = await _employee_for_session(session, db)
    return _session_response(session, employee)


@router.post("/logout")
async def logout(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
) -> dict[str, str]:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication is required.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    await sign_out(credentials.credentials)
    return {"status": "success", "message": "Logged out."}


@router.get("/me", response_model=EmployeeIdentity)
async def read_current_user(
    employee: EmployeeIdentity = Depends(get_current_employee),
) -> EmployeeIdentity:
    return employee


@router.post("/refresh", response_model=AuthSessionResponse)
async def refresh_token(
    request: RefreshRequest,
    db: Session = Depends(get_db),
) -> AuthSessionResponse:
    session = await refresh_session(request.refresh_token.get_secret_value())
    employee = await _employee_for_session(session, db)
    return _session_response(session, employee)


@router.post(
    "/change-password",
    response_model=PlaceholderResponse,
    status_code=501,
)
async def change_password() -> PlaceholderResponse:
    """TODO: Implement password changes using Supabase Auth."""
    return PlaceholderResponse(message="Password changes are not implemented.")
