from datetime import datetime, timedelta, timezone
from hashlib import sha256
from uuid import uuid4

from fastapi import HTTPException, status
from sqlalchemy import case, delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.core.permissions import ROLE_ADMIN, ROLE_RECRUITER, normalize_role
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    pwd_context,
    verify_password,
)
from app.models.entities import Employee, LoginAttempt, RefreshToken
from app.services.common import log_action

LOGIN_FAILURE_LIMIT = 5
LOGIN_WINDOW = timedelta(minutes=15)
LOGIN_LOCKOUT = timedelta(minutes=15)
_DUMMY_PASSWORD_HASH = hash_password("not-a-real-user-password")


def _token_hash(token: str) -> str:
    return sha256(token.encode("utf-8")).hexdigest()


def _employee_to_dict(user: Employee) -> dict:
    return {
        "id": user.id,
        "full_name": user.full_name,
        "username": user.username,
        "email": user.email,
        "phone": user.phone,
        "role": normalize_role(user.role),
        "is_active": user.is_active,
        "must_change_password": user.must_change_password,
        "last_login_at": user.last_login_at,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
    }


def _issue_tokens(db: Session, user: Employee) -> dict:
    claims = {"role": normalize_role(user.role), "ver": user.token_version}
    access = create_access_token(str(user.id), claims)
    refresh = create_refresh_token(str(user.id), {"ver": user.token_version})
    payload = decode_token(refresh, expected_type="refresh")
    exp = datetime.fromtimestamp(int(payload["exp"]), tz=timezone.utc)
    db.add(
        RefreshToken(
            id=str(uuid4()),
            employee_id=str(user.id),
            token_hash=_token_hash(refresh),
            expires_at=exp,
            created_at=datetime.now(timezone.utc),
        )
    )
    db.flush()
    return {
        "access_token": access,
        "refresh_token": refresh,
        "token_type": "bearer",
        "user": _employee_to_dict(user),
    }


def _login_key(login_type: str, identifier: str, client_ip: str) -> str:
    raw_key = f"{login_type}:{identifier.strip().lower()}:{client_ip}"
    return sha256(raw_key.encode("utf-8")).hexdigest()


def _check_login_lock(db: Session, identity_key: str, now: datetime) -> None:
    attempt = db.get(LoginAttempt, identity_key)
    if attempt and attempt.locked_until and attempt.locked_until > now:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many login attempts. Try again later.",
            headers={"Retry-After": str(max(1, int((attempt.locked_until - now).total_seconds())))},
        )


def _record_login_failure(
    db: Session,
    identity_key: str,
    now: datetime,
    *,
    login_type: str,
    client_ip: str,
) -> None:
    window_start = now - LOGIN_WINDOW
    statement = pg_insert(LoginAttempt).values(
        identity_key=identity_key,
        failure_count=1,
        window_started_at=now,
        updated_at=now,
    )
    statement = statement.on_conflict_do_update(
        index_elements=[LoginAttempt.identity_key],
        set_={
            "failure_count": case(
                (LoginAttempt.window_started_at < window_start, 1),
                else_=LoginAttempt.failure_count + 1,
            ),
            "window_started_at": case(
                (LoginAttempt.window_started_at < window_start, now),
                else_=LoginAttempt.window_started_at,
            ),
            "locked_until": case(
                (
                    LoginAttempt.window_started_at < window_start,
                    None,
                ),
                else_=LoginAttempt.locked_until,
            ),
            "updated_at": now,
        },
    )
    db.execute(statement)
    db.expire_all()
    attempt = db.get(LoginAttempt, identity_key)
    if attempt is not None and attempt.failure_count >= LOGIN_FAILURE_LIMIT:
        attempt.locked_until = now + LOGIN_LOCKOUT
        attempt.updated_at = now
    log_action(
        db,
        actor_employee_id=None,
        action="login_failed",
        entity_type="employee",
        metadata={"login_type": login_type, "identity_key": identity_key},
        ip_address=client_ip,
    )
    # Persist failed-attempt state before the route raises its 401 response.
    db.commit()


def _clear_login_failures(db: Session, identity_key: str) -> None:
    db.execute(delete(LoginAttempt).where(LoginAttempt.identity_key == identity_key))


def _find_existing_account(db: Session, username: str, email: str) -> Employee | None:
    return db.execute(
        select(Employee).where(
            (func.lower(Employee.username) == username.lower())
            | (func.lower(Employee.email) == email.lower())
        )
    ).scalar_one_or_none()


def create_recruiter(
    db: Session,
    *,
    full_name: str,
    username: str,
    email: str,
    password: str,
    phone: str | None,
    actor: Employee,
) -> Employee:
    if normalize_role(actor.role) != ROLE_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only ADMIN can create Recruiter accounts.")
    email_n = email.strip().lower()
    username_n = username.strip().lower()
    if _find_existing_account(db, username_n, email_n):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username or email is already in use.")

    now = datetime.now(timezone.utc)
    user = Employee(
        id=str(uuid4()),
        full_name=full_name.strip(),
        username=username_n,
        email=email_n,
        phone=phone.strip() if phone else None,
        role=ROLE_RECRUITER,
        is_active=True,
        must_change_password=True,
        password_hash=hash_password(password),
        metadata_={},
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    db.flush()
    log_action(
        db,
        actor_employee_id=str(actor.id),
        action="recruiter_created",
        entity_type="employee",
        entity_id=str(user.id),
        metadata={"role": ROLE_RECRUITER, "username": username_n},
    )
    return user


def create_admin(
    db: Session,
    *,
    full_name: str,
    username: str,
    email: str,
    password: str,
    phone: str | None = None,
    actor: Employee | None = None,
) -> Employee:
    if actor is not None and normalize_role(actor.role) != ROLE_ADMIN:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only ADMIN can create Admin accounts.")
    email_n = email.strip().lower()
    username_n = username.strip().lower()
    if _find_existing_account(db, username_n, email_n):
        raise ValueError("Username or email is already in use.")
    now = datetime.now(timezone.utc)
    user = Employee(
        id=str(uuid4()),
        full_name=full_name.strip(),
        username=username_n,
        email=email_n,
        phone=phone.strip() if phone else None,
        role=ROLE_ADMIN,
        is_active=True,
        must_change_password=False,
        password_hash=hash_password(password),
        metadata_={},
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    db.flush()
    log_action(
        db,
        actor_employee_id=str(actor.id) if actor is not None else None,
        action="admin_created" if actor is not None else "admin_provisioned",
        entity_type="employee",
        entity_id=str(user.id),
        metadata={"role": ROLE_ADMIN, "username": username_n},
    )
    return user


def login_user(
    db: Session,
    *,
    login_type: str,
    username: str | None,
    email: str | None,
    password: str,
    client_ip: str,
) -> dict:
    normalized_type = normalize_role(login_type)
    identifier = (username or email or "").strip().lower()
    identity_key = _login_key(normalized_type, identifier, client_ip)
    now = datetime.now(timezone.utc)
    _check_login_lock(db, identity_key, now)

    if email:
        user = db.execute(select(Employee).where(func.lower(Employee.email) == email.strip().lower())).scalar_one_or_none()
    else:
        user = db.execute(select(Employee).where(func.lower(Employee.username) == identifier)).scalar_one_or_none()

    password_valid = verify_password(password, user.password_hash) if user and user.password_hash else verify_password(password, _DUMMY_PASSWORD_HASH)
    account_valid = (
        user is not None
        and user.is_active
        and normalize_role(user.role) == normalized_type
        and password_valid
    )
    if not account_valid:
        _record_login_failure(
            db,
            identity_key,
            now,
            login_type=normalized_type,
            client_ip=client_ip,
        )
        attempt = db.get(LoginAttempt, identity_key)
        if attempt and attempt.locked_until and attempt.locked_until > now:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many login attempts. Try again later.",
            )
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid login type or credentials.")

    if user.password_hash and pwd_context.needs_update(user.password_hash):
        user.password_hash = hash_password(password)
    user.last_login_at = now
    user.updated_at = now
    db.add(user)
    _clear_login_failures(db, identity_key)
    db.flush()
    log_action(
        db,
        actor_employee_id=str(user.id),
        action="login",
        entity_type="employee",
        entity_id=str(user.id),
        metadata={"login_type": normalized_type},
        ip_address=client_ip,
    )
    return _issue_tokens(db, user)


def refresh_tokens(db: Session, *, refresh_token: str) -> dict:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired refresh token.") from None
    token_h = _token_hash(refresh_token)
    row = db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_h)).scalar_one_or_none()
    if not row or row.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token is revoked or invalid.")
    if row.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token expired.")
    user = db.get(Employee, str(row.employee_id))
    if (
        not user
        or not user.is_active
        or str(payload.get("sub")) != str(user.id)
        or int(payload.get("ver", -1)) != user.token_version
    ):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token is revoked or invalid.")
    row.revoked_at = datetime.now(timezone.utc)
    db.add(row)
    db.flush()
    return _issue_tokens(db, user)


def logout_user(db: Session, *, refresh_token: str, actor: Employee) -> None:
    try:
        payload = decode_token(refresh_token, expected_type="refresh")
    except ValueError:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid refresh token.") from None
    if str(payload.get("sub")) != str(actor.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Refresh token does not belong to this account.")
    token_h = _token_hash(refresh_token)
    row = db.execute(select(RefreshToken).where(RefreshToken.token_hash == token_h)).scalar_one_or_none()
    if row is None or row.revoked_at is not None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Refresh token is revoked or invalid.")
    now = datetime.now(timezone.utc)
    row.revoked_at = now
    db.add(row)
    # The token version invalidates already-issued access tokens for this account.
    actor.token_version += 1
    actor.updated_at = now
    db.add(actor)
    active_refresh_tokens = db.execute(
        select(RefreshToken).where(
            RefreshToken.employee_id == str(actor.id),
            RefreshToken.revoked_at.is_(None),
        )
    ).scalars().all()
    for token_row in active_refresh_tokens:
        token_row.revoked_at = now
        db.add(token_row)
    log_action(db, actor_employee_id=str(actor.id), action="logout", entity_type="employee", entity_id=str(actor.id))


def change_password(db: Session, *, user: Employee, current_password: str, new_password: str) -> None:
    if not user.password_hash or not verify_password(current_password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect.")
    now = datetime.now(timezone.utc)
    user.password_hash = hash_password(new_password)
    user.must_change_password = False
    user.token_version += 1
    user.updated_at = now
    db.add(user)
    tokens = db.execute(
        select(RefreshToken).where(
            RefreshToken.employee_id == str(user.id),
            RefreshToken.revoked_at.is_(None),
        )
    ).scalars().all()
    for token in tokens:
        token.revoked_at = now
        db.add(token)
    log_action(db, actor_employee_id=str(user.id), action="password_changed", entity_type="employee", entity_id=str(user.id))


def reset_recruiter_password(
    db: Session,
    *,
    recruiter: Employee,
    new_password: str,
    actor: Employee,
) -> None:
    if normalize_role(actor.role) != ROLE_ADMIN or normalize_role(recruiter.role) != ROLE_RECRUITER:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Only ADMIN can reset Recruiter passwords.")
    now = datetime.now(timezone.utc)
    recruiter.password_hash = hash_password(new_password)
    recruiter.must_change_password = True
    recruiter.token_version += 1
    recruiter.updated_at = now
    db.add(recruiter)
    tokens = db.execute(
        select(RefreshToken).where(
            RefreshToken.employee_id == str(recruiter.id),
            RefreshToken.revoked_at.is_(None),
        )
    ).scalars().all()
    for token in tokens:
        token.revoked_at = now
        db.add(token)
    log_action(
        db,
        actor_employee_id=str(actor.id),
        action="recruiter_password_reset",
        entity_type="employee",
        entity_id=str(recruiter.id),
    )
