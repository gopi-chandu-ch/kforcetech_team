from fastapi import APIRouter

from schemas.common import PlaceholderResponse

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("/overview", response_model=PlaceholderResponse, status_code=501)
async def get_overview() -> PlaceholderResponse:
    """TODO: Return overall ATS statistics."""
    return PlaceholderResponse(message="TODO: Implement dashboard overview.")


@router.get("/quick-stats", response_model=PlaceholderResponse, status_code=501)
async def get_quick_stats() -> PlaceholderResponse:
    """TODO: Return employee, lead, and pipeline statistics."""
    return PlaceholderResponse(message="TODO: Implement dashboard quick stats.")


@router.get("/recent-activity", response_model=PlaceholderResponse, status_code=501)
async def get_recent_activity() -> PlaceholderResponse:
    """TODO: Return latest workspace activity."""
    return PlaceholderResponse(message="TODO: Implement recent activity.")
