from fastapi import APIRouter

from schemas.common import PlaceholderResponse

router = APIRouter(prefix="/pipeline", tags=["pipeline"])


@router.post("/", response_model=PlaceholderResponse, status_code=501)
async def create_pipeline_record() -> PlaceholderResponse:
    """TODO: Create a recruitment pipeline record."""
    return PlaceholderResponse(message="TODO: Implement pipeline record creation.")


@router.get("/", response_model=PlaceholderResponse, status_code=501)
async def list_pipeline_records() -> PlaceholderResponse:
    """TODO: List pipeline records."""
    return PlaceholderResponse(message="TODO: Implement pipeline listing.")


@router.get("/search", response_model=PlaceholderResponse, status_code=501)
async def search_pipeline_records() -> PlaceholderResponse:
    """TODO: Search pipeline records."""
    return PlaceholderResponse(message="TODO: Implement pipeline search.")


@router.get("/{pipeline_id}", response_model=PlaceholderResponse, status_code=501)
async def get_pipeline_record(pipeline_id: str) -> PlaceholderResponse:
    """TODO: Get pipeline record details."""
    return PlaceholderResponse(message="TODO: Implement pipeline detail lookup.")


@router.put("/{pipeline_id}", response_model=PlaceholderResponse, status_code=501)
async def update_pipeline_record(pipeline_id: str) -> PlaceholderResponse:
    """TODO: Update a pipeline record."""
    return PlaceholderResponse(message="TODO: Implement pipeline record update.")


@router.delete("/{pipeline_id}", response_model=PlaceholderResponse, status_code=501)
async def delete_pipeline_record(pipeline_id: str) -> PlaceholderResponse:
    """TODO: Delete a pipeline record."""
    return PlaceholderResponse(message="TODO: Implement pipeline record deletion.")


@router.patch(
    "/{pipeline_id}/stage", response_model=PlaceholderResponse, status_code=501
)
async def update_pipeline_stage(pipeline_id: str) -> PlaceholderResponse:
    """TODO: Move a candidate between recruitment stages."""
    return PlaceholderResponse(message="TODO: Implement pipeline stage change.")
