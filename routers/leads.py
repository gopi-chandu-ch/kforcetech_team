from fastapi import APIRouter

from schemas.common import PlaceholderResponse

router = APIRouter(prefix="/leads", tags=["leads"])


@router.post("/", response_model=PlaceholderResponse, status_code=501)
async def create_lead() -> PlaceholderResponse:
    """TODO: Create a candidate lead."""
    return PlaceholderResponse(message="TODO: Implement lead creation.")


@router.get("/", response_model=PlaceholderResponse, status_code=501)
async def list_leads() -> PlaceholderResponse:
    """TODO: List candidate leads."""
    return PlaceholderResponse(message="TODO: Implement lead listing.")


@router.get("/search", response_model=PlaceholderResponse, status_code=501)
async def search_leads() -> PlaceholderResponse:
    """TODO: Search candidates."""
    return PlaceholderResponse(message="TODO: Implement candidate search.")


@router.get("/{lead_id}", response_model=PlaceholderResponse, status_code=501)
async def get_lead(lead_id: str) -> PlaceholderResponse:
    """TODO: Get candidate details."""
    return PlaceholderResponse(message="TODO: Implement candidate detail lookup.")


@router.put("/{lead_id}", response_model=PlaceholderResponse, status_code=501)
async def update_lead(lead_id: str) -> PlaceholderResponse:
    """TODO: Update candidate details."""
    return PlaceholderResponse(message="TODO: Implement candidate update.")


@router.delete("/{lead_id}", response_model=PlaceholderResponse, status_code=501)
async def delete_lead(lead_id: str) -> PlaceholderResponse:
    """TODO: Delete a candidate."""
    return PlaceholderResponse(message="TODO: Implement candidate deletion.")


@router.patch("/{lead_id}/status", response_model=PlaceholderResponse, status_code=501)
async def update_lead_status(lead_id: str) -> PlaceholderResponse:
    """TODO: Change candidate status."""
    return PlaceholderResponse(message="TODO: Implement candidate status change.")


@router.patch("/{lead_id}/assign", response_model=PlaceholderResponse, status_code=501)
async def assign_lead(lead_id: str) -> PlaceholderResponse:
    """TODO: Assign the candidate to a recruiter."""
    return PlaceholderResponse(message="TODO: Implement candidate assignment.")
