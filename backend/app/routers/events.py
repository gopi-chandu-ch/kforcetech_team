import asyncio

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.dependencies.authentication import get_current_active_user
from app.models.entities import Employee
from app.services.event_bus import live_events


router = APIRouter(prefix="/api/v1/events", tags=["events"])


@router.get("/stream")
async def event_stream(
    access_token: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    # Browser EventSource cannot set Authorization headers, so authenticate the
    # short-lived access token in the query and still validate it as an employee.
    if access_token is None:
        return StreamingResponse(_denied_stream(), media_type="text/event-stream")
    from app.core.security import decode_token
    from app.core.permissions import normalize_role, VALID_ROLES

    try:
        payload = decode_token(access_token, expected_type="access")
        user = db.get(Employee, str(payload["sub"]))
    except Exception:
        return StreamingResponse(_denied_stream(), media_type="text/event-stream")
    if (
        user is None
        or not user.is_active
        or normalize_role(user.role) not in VALID_ROLES
        or int(payload.get("ver", -1)) != user.token_version
    ):
        return StreamingResponse(_denied_stream(), media_type="text/event-stream")

    async def stream():
        queue = live_events.subscribe(str(user.id))
        try:
            while True:
                try:
                    topic = await asyncio.wait_for(queue.get(), timeout=15)
                    yield f"event: update\ndata: {topic}\n\n"
                except asyncio.TimeoutError:
                    yield ": keep-alive\n\n"
                except asyncio.CancelledError:
                    break
        finally:
            live_events.unsubscribe(str(user.id), queue)

    return StreamingResponse(
        stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


async def _denied_stream():
    yield "event: error\ndata: unauthorized\n\n"
