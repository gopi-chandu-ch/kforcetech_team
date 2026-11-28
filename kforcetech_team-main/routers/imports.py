from fastapi import APIRouter

from schemas.common import PlaceholderResponse

router = APIRouter(prefix="/imports", tags=["imports"])


@router.post("/upload", response_model=PlaceholderResponse, status_code=501)
async def upload_import_file() -> PlaceholderResponse:
    """TODO: Accept and validate an Excel or CSV upload."""
    return PlaceholderResponse(message="TODO: Implement file upload.")


@router.post("/preview", response_model=PlaceholderResponse, status_code=501)
async def preview_import() -> PlaceholderResponse:
    """TODO: Preview uploaded records."""
    return PlaceholderResponse(message="TODO: Implement import preview.")


@router.post("/paste", response_model=PlaceholderResponse, status_code=501)
async def paste_import_data() -> PlaceholderResponse:
    """TODO: Process copied spreadsheet data."""
    return PlaceholderResponse(message="TODO: Implement pasted-data import.")


@router.post("/validate", response_model=PlaceholderResponse, status_code=501)
async def validate_import() -> PlaceholderResponse:
    """TODO: Validate columns, formats, and records."""
    return PlaceholderResponse(message="TODO: Implement import validation.")


@router.get("/history", response_model=PlaceholderResponse, status_code=501)
async def get_import_history() -> PlaceholderResponse:
    """TODO: Display previous imports."""
    return PlaceholderResponse(message="TODO: Implement import history.")
