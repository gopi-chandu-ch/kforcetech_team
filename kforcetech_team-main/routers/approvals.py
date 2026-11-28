from fastapi import APIRouter

from schemas.common import PlaceholderResponse

router = APIRouter(prefix="/approvals", tags=["approvals"])


@router.post("/", response_model=PlaceholderResponse, status_code=501)
async def create_approval() -> PlaceholderResponse:
    """TODO: Create an approval request."""
    return PlaceholderResponse(message="TODO: Implement approval creation.")


@router.get("/", response_model=PlaceholderResponse, status_code=501)
async def list_approvals() -> PlaceholderResponse:
    """TODO: List approval requests."""
    return PlaceholderResponse(message="TODO: Implement approval listing.")


@router.get("/pending", response_model=PlaceholderResponse, status_code=501)
async def list_pending_approvals() -> PlaceholderResponse:
    """TODO: List pending approval requests."""
    return PlaceholderResponse(message="TODO: Implement pending approval listing.")


@router.get("/{approval_id}", response_model=PlaceholderResponse, status_code=501)
async def get_approval(approval_id: str) -> PlaceholderResponse:
    """TODO: Get approval details."""
    return PlaceholderResponse(message="TODO: Implement approval detail lookup.")


@router.patch(
    "/{approval_id}/approve", response_model=PlaceholderResponse, status_code=501
)
async def approve_request(approval_id: str) -> PlaceholderResponse:
    """TODO: Approve an approval request."""
    return PlaceholderResponse(message="TODO: Implement approval action.")


@router.patch(
    "/{approval_id}/reject", response_model=PlaceholderResponse, status_code=501
)
async def reject_request(approval_id: str) -> PlaceholderResponse:
    """TODO: Reject an approval request."""
    return PlaceholderResponse(message="TODO: Implement rejection action.")
