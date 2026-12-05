from urllib.parse import urlsplit

import httpx
from fastapi import HTTPException, status
from pydantic import ValidationError

from core.config import settings
from schemas.auth import SupabaseSession, SupabaseUser


def _auth_configuration() -> tuple[str, str]:
    url = settings.supabase_url
    key = settings.supabase_publishable_key
    if not url or not url.strip() or key is None or not key.get_secret_value():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Auth is not configured.",
        )
    parsed_url = urlsplit(url)
    if parsed_url.scheme != "https" or not parsed_url.netloc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Auth must use an HTTPS project URL.",
        )
    return url.rstrip("/"), key.get_secret_value()


async def _request(
    method: str,
    endpoint: str,
    *,
    payload: dict[str, str] | None = None,
    access_token: str | None = None,
    expect_json: bool = True,
) -> dict[str, object] | None:
    base_url, publishable_key = _auth_configuration()
    headers = {"apikey": publishable_key}
    if access_token:
        headers["Authorization"] = f"Bearer {access_token}"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.request(
                method,
                f"{base_url}/auth/v1/{endpoint}",
                headers=headers,
                json=payload,
            )
    except httpx.TimeoutException as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Auth request timed out.",
        ) from exc
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Auth is unavailable.",
        ) from exc

    if response.status_code in {400, 401, 403}:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid credentials or authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if response.status_code == 429 or response.status_code >= 500:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Supabase Auth is temporarily unavailable.",
        )
    if not response.is_success:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase Auth rejected the request.",
        )
    if not expect_json:
        return None

    try:
        data = response.json()
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase Auth returned an invalid response.",
        ) from exc
    if not isinstance(data, dict):
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase Auth returned an invalid response.",
        )
    return data


async def sign_in_with_password(email: str, password: str) -> SupabaseSession:
    data = await _request(
        "POST",
        "token?grant_type=password",
        payload={"email": email, "password": password},
    )
    try:
        return SupabaseSession.model_validate(data)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase Auth returned an invalid session.",
        ) from exc


async def refresh_session(refresh_token: str) -> SupabaseSession:
    data = await _request(
        "POST",
        "token?grant_type=refresh_token",
        payload={"refresh_token": refresh_token},
    )
    try:
        return SupabaseSession.model_validate(data)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase Auth returned an invalid session.",
        ) from exc


async def get_authenticated_user(access_token: str) -> SupabaseUser:
    data = await _request("GET", "user", access_token=access_token)
    try:
        return SupabaseUser.model_validate(data)
    except ValidationError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Supabase Auth returned an invalid user.",
        ) from exc


async def sign_out(access_token: str) -> None:
    await _request(
        "POST",
        "logout",
        access_token=access_token,
        expect_json=False,
    )
