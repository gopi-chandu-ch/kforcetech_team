from fastapi import APIRouter

from schemas.common import PlaceholderResponse

router = APIRouter(prefix="/activity", tags=["activity"])


@router.get("/", response_model=PlaceholderResponse, status_code=501)
async def list_activity() -> PlaceholderResponse:
    """TODO: Retrieve activity logs."""
    return PlaceholderResponse(message="TODO: Implement activity listing.")


@router.get("/user/{user_id}", response_model=PlaceholderResponse, status_code=501)
async def get_user_activity(user_id: str) -> PlaceholderResponse:
    """TODO: Retrieve activity for a user."""
    return PlaceholderResponse(message="TODO: Implement user activity listing.")


@router.get("/{activity_id}", response_model=PlaceholderResponse, status_code=501)
async def get_activity(activity_id: str) -> PlaceholderResponse:
    """TODO: Get activity details."""
    return PlaceholderResponse(message="TODO: Implement activity detail lookup.")
