from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.authentication import get_current_active_user
from app.models.entities import Employee
from app.schemas.auth import LoginRequest, RefreshRequest, ChangePasswordRequest, TokenResponse, MessageResponse, EmployeeOut
from app.services import auth_service
from app.core.permissions import normalize_role

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


def _to_out(user: Employee) -> EmployeeOut:
    return EmployeeOut(
        id=user.id,
        full_name=user.full_name,
        username=user.username,
        email=user.email,
        phone=user.phone,
        role=normalize_role(user.role),
        is_active=user.is_active,
        must_change_password=user.must_change_password,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
        updated_at=user.updated_at,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)):
    return auth_service.login_user(
        db,
        login_type=payload.login_type,
        username=payload.username,
        email=str(payload.email) if payload.email else None,
        password=payload.password,
        client_ip=request.client.host if request.client else "unknown",
    )


@router.post("/refresh", response_model=TokenResponse)
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    return auth_service.refresh_tokens(db, refresh_token=payload.refresh_token)


@router.post("/logout", response_model=MessageResponse)
def logout(payload: RefreshRequest, db: Session = Depends(get_db), current_user: Employee = Depends(get_current_active_user)):
    auth_service.logout_user(db, refresh_token=payload.refresh_token, actor=current_user)
    return {"message": "Logged out."}


@router.get("/me", response_model=EmployeeOut)
def me(current_user: Employee = Depends(get_current_active_user)):
    return _to_out(current_user)


@router.post("/change-password", response_model=MessageResponse)
def change_password(payload: ChangePasswordRequest, db: Session = Depends(get_db), current_user: Employee = Depends(get_current_active_user)):
    auth_service.change_password(db, user=current_user, current_password=payload.current_password, new_password=payload.new_password)
    return {"message": "Password updated."}
