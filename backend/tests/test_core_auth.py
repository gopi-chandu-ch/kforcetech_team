from types import SimpleNamespace
from uuid import uuid4

import pytest
from pydantic import ValidationError

import app.core.security as security
from app.core.permissions import (
    ROLE_ADMIN,
    ROLE_RECRUITER,
)
from app.schemas.auth import ChangePasswordRequest, LoginRequest, RecruiterCreate, ResetPasswordRequest
from app.schemas.user import UserCreate
from app.core.permissions import normalize_role
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)


def test_password_hash_round_trip():
    digest = hash_password("StrongPassword123!")
    assert verify_password("StrongPassword123!", digest)
    assert not verify_password("WrongPassword123!", digest)


def test_access_and_refresh_tokens_are_typed_and_decode():
    subject = str(uuid4())
    access = create_access_token(subject, {"role": "manager"})
    refresh = create_refresh_token(subject)

    access_payload = decode_token(access, expected_type="access")
    refresh_payload = decode_token(refresh, expected_type="refresh")

    assert access_payload["sub"] == subject
    assert access_payload["role"] == "manager"
    assert refresh_payload["sub"] == subject


def test_refresh_token_rejected_as_access_token():
    refresh = create_refresh_token(str(uuid4()))
    with pytest.raises(ValueError, match="Invalid token type"):
        decode_token(refresh, expected_type="access")


def test_expired_access_tokens_are_rejected(monkeypatch):
    settings = SimpleNamespace(
        JWT_SECRET_KEY="test-secret-key-that-is-at-least-thirty-two-bytes",
        JWT_ALGORITHM="HS256",
        ACCESS_TOKEN_EXPIRE_MINUTES=-1,
    )
    monkeypatch.setattr(security, "get_settings", lambda: settings)
    token = security.create_access_token(str(uuid4()))
    with pytest.raises(ValueError, match="Invalid or expired token"):
        security.decode_token(token, expected_type="access")


def test_login_request_requires_exactly_one_identifier_and_supported_type():
    assert LoginRequest(
        login_type="ADMIN",
        username="Admin.User",
        password="password",
    ).username == "admin.user"
    with pytest.raises(ValidationError):
        LoginRequest(login_type="ADMIN", password="password")
    with pytest.raises(ValidationError):
        LoginRequest(
            login_type="MANAGER",
            username="manager.user",
            password="password",
        )


def test_password_schemas_accept_short_passwords():
    assert RecruiterCreate(
        full_name="Short Password",
        username="short.password",
        email="short@example.com",
        password="x",
    ).password == "x"
    assert UserCreate(
        full_name="Short Password",
        email="short2@example.com",
        password="x",
    ).password == "x"
    assert ChangePasswordRequest(
        current_password="old",
        new_password="y",
    ).new_password == "y"
    assert ResetPasswordRequest(new_password="z").new_password == "z"


def test_frontend_role_names_are_normalized():
    assert normalize_role("super_admin") == ROLE_ADMIN
    assert normalize_role("Super Admin") == ROLE_ADMIN
    assert normalize_role("manager") == ROLE_ADMIN
    assert normalize_role("Hiring Manager") == ROLE_ADMIN
    assert normalize_role("Recruiter") == ROLE_RECRUITER
