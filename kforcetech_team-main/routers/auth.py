from fastapi import APIRouter

from schemas.common import PlaceholderResponse

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/register", response_model=PlaceholderResponse, status_code=501)
async def register() -> PlaceholderResponse:
    """TODO: Validate registration, check duplicates, and assign a default role."""
    return PlaceholderResponse(message="TODO: Implement user registration.")


@router.post("/login", response_model=PlaceholderResponse, status_code=501)
async def login() -> PlaceholderResponse:
    """TODO: Authenticate credentials and issue access/refresh tokens."""
    return PlaceholderResponse(message="TODO: Implement user login.")


@router.post("/logout", response_model=PlaceholderResponse, status_code=501)
async def logout() -> PlaceholderResponse:
    """TODO: Invalidate the current token or session."""
    return PlaceholderResponse(message="TODO: Implement user logout.")


@router.get("/me", response_model=PlaceholderResponse, status_code=501)
async def read_current_user() -> PlaceholderResponse:
    """TODO: Return the authenticated user's details."""
    return PlaceholderResponse(message="TODO: Implement current-user lookup.")


@router.post("/refresh", response_model=PlaceholderResponse, status_code=501)
async def refresh_token() -> PlaceholderResponse:
    """TODO: Validate a refresh token and issue a new access token."""
    return PlaceholderResponse(message="TODO: Implement token refresh.")


@router.post("/change-password", response_model=PlaceholderResponse, status_code=501)
async def change_password() -> PlaceholderResponse:
    """TODO: Securely change the authenticated user's password."""
    return PlaceholderResponse(message="TODO: Implement password change.")
