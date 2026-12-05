import asyncio
import unittest
from unittest.mock import patch
from uuid import UUID

import httpx
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import SecretStr

from core.config import settings
from core.permissions import Role, require_roles
from core.security import get_current_employee, get_employee_for_auth_user
from schemas.auth import EmployeeIdentity
from services.supabase_auth import (
    get_authenticated_user,
    refresh_session,
    sign_in_with_password,
    sign_out,
)


AUTH_USER_ID = UUID("3e3a8b7b-8a2c-4aaa-8c8c-000000000001")
EMPLOYEE_ID = UUID("3e3a8b7b-8a2c-4aaa-8c8c-000000000002")


class FakeAuthClient:
    def __init__(self, response):
        self.response = response
        self.request_args = None

    async def __aenter__(self):
        return self

    async def __aexit__(self, *_):
        return None

    async def request(self, method, url, *, headers, json):
        self.request_args = (method, str(url), headers, json)
        return self.response


class FakeDatabaseResult:
    def __init__(self, row):
        self.row = row

    def mappings(self):
        return self

    def one_or_none(self):
        return self.row


class FakeDatabase:
    def __init__(self, row):
        self.row = row
        self.statement = None
        self.params = None

    def execute(self, statement, params):
        self.statement = str(statement)
        self.params = params
        return FakeDatabaseResult(self.row)


class SupabaseAuthTests(unittest.TestCase):
    def setUp(self):
        self.url_patch = patch.object(
            settings,
            "supabase_url",
            "https://project.example.supabase.co",
        )
        self.key_patch = patch.object(
            settings,
            "supabase_publishable_key",
            SecretStr("test-publishable-key"),
        )
        self.url_patch.start()
        self.key_patch.start()
        self.addCleanup(self.url_patch.stop)
        self.addCleanup(self.key_patch.stop)

    def test_password_login_uses_supabase_auth_and_returns_typed_session(self):
        response = httpx.Response(
            200,
            json={
                "access_token": "access-token",
                "refresh_token": "refresh-token",
                "token_type": "bearer",
                "expires_in": 3600,
                "user": {
                    "id": str(AUTH_USER_ID),
                    "email": "recruiter@example.com",
                },
            },
        )
        client = FakeAuthClient(response)

        with patch(
            "services.supabase_auth.httpx.AsyncClient",
            return_value=client,
        ):
            session = asyncio.run(
                sign_in_with_password("recruiter@example.com", "password")
            )

        self.assertEqual(session.user.id, AUTH_USER_ID)
        self.assertEqual(session.access_token, "access-token")
        method, url, headers, body = client.request_args
        self.assertEqual(method, "POST")
        self.assertIn("/auth/v1/token?grant_type=password", url)
        self.assertEqual(headers["apikey"], "test-publishable-key")
        self.assertEqual(body["email"], "recruiter@example.com")

    def test_invalid_supabase_credentials_return_generic_unauthorized(self):
        response = httpx.Response(
            400,
            json={"message": "Invalid login credentials"},
        )
        client = FakeAuthClient(response)

        with patch(
            "services.supabase_auth.httpx.AsyncClient",
            return_value=client,
        ):
            with self.assertRaises(HTTPException) as raised:
                asyncio.run(
                    sign_in_with_password(
                        "recruiter@example.com",
                        "do-not-return-this-password",
                    )
                )

        self.assertEqual(raised.exception.status_code, 401)
        self.assertNotIn(
            "do-not-return-this-password",
            raised.exception.detail,
        )

    def test_auth_rejects_non_https_project_url(self):
        with patch.object(settings, "supabase_url", "http://localhost:54321"):
            with self.assertRaises(HTTPException) as raised:
                asyncio.run(get_authenticated_user("access-token"))

        self.assertEqual(raised.exception.status_code, 503)

    def test_refresh_and_get_user_send_bearer_token(self):
        refresh_client = FakeAuthClient(
            httpx.Response(
                200,
                json={
                    "access_token": "new-access",
                    "refresh_token": "new-refresh",
                    "token_type": "bearer",
                    "expires_in": 3600,
                    "user": {"id": str(AUTH_USER_ID)},
                },
            )
        )
        user_client = FakeAuthClient(
            httpx.Response(
                200,
                json={"id": str(AUTH_USER_ID), "email": "user@example.com"},
            )
        )

        with patch(
            "services.supabase_auth.httpx.AsyncClient",
            return_value=refresh_client,
        ):
            session = asyncio.run(refresh_session("old-refresh"))
        with patch(
            "services.supabase_auth.httpx.AsyncClient",
            return_value=user_client,
        ):
            user = asyncio.run(get_authenticated_user("access-token"))

        self.assertEqual(session.refresh_token, "new-refresh")
        self.assertEqual(user.id, AUTH_USER_ID)
        self.assertEqual(
            refresh_client.request_args[3],
            {"refresh_token": "old-refresh"},
        )
        self.assertEqual(
            user_client.request_args[2]["Authorization"],
            "Bearer access-token",
        )

    def test_get_current_employee_maps_supabase_user_to_active_employee(self):
        db = FakeDatabase({
            "id": EMPLOYEE_ID,
            "auth_user_id": AUTH_USER_ID,
            "full_name": "Test Recruiter",
            "email": "recruiter@example.com",
            "role": "RECRUITER",
        })
        credentials = HTTPAuthorizationCredentials(
            scheme="Bearer",
            credentials="access-token",
        )

        with patch(
            "core.security.get_authenticated_user",
            return_value=type("User", (), {"id": AUTH_USER_ID})(),
        ):
            employee = asyncio.run(
                get_current_employee(credentials=credentials, db=db)
            )

        self.assertEqual(employee.id, EMPLOYEE_ID)
        self.assertIn("is_active = TRUE", db.statement)
        self.assertEqual(db.params["auth_user_id"], str(AUTH_USER_ID))

    def test_missing_employee_link_is_forbidden(self):
        db = FakeDatabase(None)

        with self.assertRaises(HTTPException) as raised:
            get_employee_for_auth_user(db, AUTH_USER_ID)

        self.assertEqual(raised.exception.status_code, 403)

    def test_role_dependency_allows_recruiters_and_rejects_viewers(self):
        dependency = require_roles(Role.ADMIN, Role.RECRUITER)
        recruiter = EmployeeIdentity(
            id=EMPLOYEE_ID,
            auth_user_id=AUTH_USER_ID,
            full_name="Test Recruiter",
            email="recruiter@example.com",
            role="RECRUITER",
        )
        viewer = recruiter.model_copy(update={"role": "VIEWER"})

        allowed = asyncio.run(dependency(employee=recruiter))
        self.assertEqual(allowed, recruiter)

        with self.assertRaises(HTTPException) as raised:
            asyncio.run(dependency(employee=viewer))
        self.assertEqual(raised.exception.status_code, 403)

    def test_logout_revokes_supabase_session(self):
        client = FakeAuthClient(httpx.Response(204))

        with patch(
            "services.supabase_auth.httpx.AsyncClient",
            return_value=client,
        ):
            asyncio.run(sign_out("access-token"))

        self.assertEqual(client.request_args[0], "POST")
        self.assertTrue(client.request_args[1].endswith("/auth/v1/logout"))
        self.assertEqual(
            client.request_args[2]["Authorization"],
            "Bearer access-token",
        )


if __name__ == "__main__":
    unittest.main()
