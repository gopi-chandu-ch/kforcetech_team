from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.permissions import ROLE_ADMIN, ROLE_RECRUITER, normalize_role
from app.database.session import get_db
from app.dependencies.authentication import require_admin
from app.models.entities import Employee
from app.schemas.auth import (
    AdminCreate,
    EmployeeOut,
    MessageResponse,
    RecruiterCreate,
    RecruiterStatusUpdate,
    RecruiterUpdate,
    ResetPasswordRequest,
)
from app.schemas.user import StatusUpdate, UserCreate, UserOut
from app.services import auth_service
from app.services.common import log_action

router = APIRouter(prefix="/api/v1/users", tags=["users"])


def _out(user: Employee) -> UserOut:
    return UserOut(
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


def _get_recruiter(db: Session, recruiter_id: UUID) -> Employee:
    recruiter = db.get(Employee, str(recruiter_id))
    if recruiter is None or normalize_role(recruiter.role) != ROLE_RECRUITER:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recruiter not found.")
    return recruiter


def _create_recruiter(
    payload: RecruiterCreate,
    db: Session,
    actor: Employee,
) -> Employee:
    try:
        return auth_service.create_recruiter(
            db,
            full_name=payload.full_name,
            username=payload.username,
            email=str(payload.email),
            password=payload.password,
            phone=payload.phone,
            actor=actor,
        )
    except IntegrityError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username or email is already in use.") from error


@router.post("/recruiters", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_recruiter(
    payload: RecruiterCreate,
    db: Session = Depends(get_db),
    actor: Employee = Depends(require_admin),
):
    return _out(_create_recruiter(payload, db, actor))


@router.get("/recruiters", response_model=list[UserOut])
def list_recruiters(
    q: str | None = Query(default=None, max_length=120),
    is_active: bool | None = None,
    db: Session = Depends(get_db),
    _actor: Employee = Depends(require_admin),
):
    statement = select(Employee).where(func.upper(Employee.role) == ROLE_RECRUITER)
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(
            Employee.full_name.ilike(pattern)
            | Employee.username.ilike(pattern)
            | Employee.email.ilike(pattern)
        )
    if is_active is not None:
        statement = statement.where(Employee.is_active == is_active)
    users = db.execute(statement.order_by(Employee.full_name, Employee.id)).scalars().all()
    return [_out(user) for user in users]


@router.get("/recruiters/{recruiter_id}", response_model=UserOut)
def get_recruiter(
    recruiter_id: UUID,
    db: Session = Depends(get_db),
    _actor: Employee = Depends(require_admin),
):
    return _out(_get_recruiter(db, recruiter_id))


@router.put("/recruiters/{recruiter_id}", response_model=UserOut)
def update_recruiter(
    recruiter_id: UUID,
    payload: RecruiterUpdate,
    db: Session = Depends(get_db),
    actor: Employee = Depends(require_admin),
):
    recruiter = _get_recruiter(db, recruiter_id)
    values = payload.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provide at least one recruiter field to update.")
    for field, value in values.items():
        setattr(recruiter, field, str(value).strip().lower() if field == "email" else value)
    recruiter.updated_at = datetime.now(timezone.utc)
    db.add(recruiter)
    try:
        db.flush()
    except IntegrityError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username or email is already in use.") from error
    log_action(
        db,
        actor_employee_id=str(actor.id),
        action="recruiter_updated",
        entity_type="employee",
        entity_id=str(recruiter.id),
        metadata={"fields": sorted(values)},
    )
    return _out(recruiter)


@router.patch("/recruiters/{recruiter_id}/status", response_model=UserOut)
def update_recruiter_status(
    recruiter_id: UUID,
    payload: RecruiterStatusUpdate,
    db: Session = Depends(get_db),
    actor: Employee = Depends(require_admin),
):
    recruiter = _get_recruiter(db, recruiter_id)
    recruiter.is_active = payload.is_active
    recruiter.updated_at = datetime.now(timezone.utc)
    db.add(recruiter)
    if not payload.is_active:
        now = datetime.now(timezone.utc)
        recruiter.token_version += 1
        for token in recruiter.refresh_tokens:
            if token.revoked_at is None:
                token.revoked_at = now
                db.add(token)
    log_action(
        db,
        actor_employee_id=str(actor.id),
        action="recruiter_status_changed",
        entity_type="employee",
        entity_id=str(recruiter.id),
        metadata={"is_active": payload.is_active},
    )
    return _out(recruiter)


@router.post("/recruiters/{recruiter_id}/reset-password", response_model=MessageResponse)
def reset_recruiter_password(
    recruiter_id: UUID,
    payload: ResetPasswordRequest,
    db: Session = Depends(get_db),
    actor: Employee = Depends(require_admin),
):
    recruiter = _get_recruiter(db, recruiter_id)
    auth_service.reset_recruiter_password(
        db,
        recruiter=recruiter,
        new_password=payload.new_password,
        actor=actor,
    )
    return {"message": "Recruiter password reset. The recruiter must change it after signing in."}


@router.post("/admins", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_admin_account(
    payload: AdminCreate,
    db: Session = Depends(get_db),
    actor: Employee = Depends(require_admin),
):
    try:
        admin = auth_service.create_admin(
            db,
            full_name=payload.full_name,
            username=payload.username,
            email=str(payload.email),
            password=payload.password,
            phone=payload.phone,
            actor=actor,
        )
    except ValueError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    except IntegrityError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username or email is already in use.") from error
    return _out(admin)


# Compatibility routes retained for the existing API client. Account creation here is
# still restricted to authenticated Admins.
@router.post("", response_model=UserOut, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    actor: Employee = Depends(require_admin),
):
    if normalize_role(payload.role) != ROLE_RECRUITER:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only Recruiter accounts can be created through this endpoint.")
    if not payload.is_active:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="New Recruiter accounts must be active.")
    username = payload.username or str(payload.email).split("@", 1)[0].lower()
    recruiter_payload = RecruiterCreate(
        full_name=payload.full_name,
        username=username,
        email=payload.email,
        phone=payload.phone,
        password=payload.password,
    )
    return _out(_create_recruiter(recruiter_payload, db, actor))


@router.get("", response_model=list[UserOut])
def list_users(
    q: str | None = Query(default=None, max_length=120),
    is_active: bool | None = None,
    role: str | None = None,
    db: Session = Depends(get_db),
    _actor: Employee = Depends(require_admin),
):
    statement = select(Employee)
    if q:
        pattern = f"%{q.strip()}%"
        statement = statement.where(Employee.full_name.ilike(pattern) | Employee.email.ilike(pattern))
    if is_active is not None:
        statement = statement.where(Employee.is_active == is_active)
    if role:
        normalized = normalize_role(role)
        if normalized not in {ROLE_ADMIN, ROLE_RECRUITER}:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="Unsupported role.")
        statement = statement.where(func.upper(Employee.role) == normalized)
    users = db.execute(statement.order_by(Employee.full_name, Employee.id)).scalars().all()
    return [_out(user) for user in users]


@router.get("/{user_id}", response_model=EmployeeOut)
def get_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    _actor: Employee = Depends(require_admin),
):
    user = db.get(Employee, str(user_id))
    if user is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="User not found.")
    return EmployeeOut.model_validate(_out(user).model_dump())


@router.put("/{user_id}", response_model=UserOut)
def update_user(
    user_id: UUID,
    payload: RecruiterUpdate,
    db: Session = Depends(get_db),
    actor: Employee = Depends(require_admin),
):
    user = _get_recruiter(db, user_id)
    values = payload.model_dump(exclude_unset=True)
    if not values:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Provide at least one field to update.")
    for field, value in values.items():
        setattr(user, field, str(value).strip().lower() if field == "email" else value)
    user.updated_at = datetime.now(timezone.utc)
    db.add(user)
    try:
        db.flush()
    except IntegrityError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username or email is already in use.") from error
    log_action(db, actor_employee_id=str(actor.id), action="recruiter_updated", entity_type="employee", entity_id=str(user.id), metadata={"fields": sorted(values)})
    return _out(user)


@router.patch("/{user_id}/status", response_model=UserOut)
def update_status(
    user_id: UUID,
    payload: StatusUpdate,
    db: Session = Depends(get_db),
    actor: Employee = Depends(require_admin),
):
    recruiter = _get_recruiter(db, user_id)
    recruiter.is_active = payload.is_active
    recruiter.updated_at = datetime.now(timezone.utc)
    if not payload.is_active:
        recruiter.token_version += 1
        now = datetime.now(timezone.utc)
        for token in recruiter.refresh_tokens:
            if token.revoked_at is None:
                token.revoked_at = now
                db.add(token)
    db.add(recruiter)
    log_action(db, actor_employee_id=str(actor.id), action="recruiter_status_changed", entity_type="employee", entity_id=str(recruiter.id), metadata={"is_active": payload.is_active})
    return _out(recruiter)
