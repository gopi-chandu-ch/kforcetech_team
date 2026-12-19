from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse

from app.core.config import get_settings
from app.core.cors import configure_cors
from .routers import candidates, health, auth as auth_router, resumes, duplicates
from .routers import users as users_router
from .routers import (
    approvals,
    approval_history,
    audit_logs,
    analytics,
    dashboard,
    notifications,
    recruiter_metrics,
    reports,
    events,
)

settings = get_settings()

app = FastAPI(
    title=settings.APP_NAME,
    description="Applicant tracking, candidate, and employee management API.",
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
)

@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("X-Frame-Options", "DENY")
    response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
    return response


configure_cors(app, settings)


@app.exception_handler(HTTPException)
async def http_exception_handler(_request: Request, exception: HTTPException) -> JSONResponse:
    return JSONResponse(
        status_code=exception.status_code,
        content={"error": exception.detail},
        headers=exception.headers,
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    _request: Request,
    exception: RequestValidationError,
) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={
            "error": "Invalid request data.",
            "details": jsonable_encoder(exception.errors()),
        },
    )


@app.get("/api", tags=["health"])
@app.get("/api/v1", tags=["health"])
def api_root() -> dict[str, str]:
    return {"name": settings.APP_NAME, "status": "ok", "version": settings.APP_VERSION}


# Existing routes (kept for compatibility)
app.include_router(health.router)
app.include_router(candidates.router)
app.include_router(candidates.management_router)
app.include_router(resumes.router)
app.include_router(duplicates.router)

# v1 routes
app.include_router(auth_router.router)
app.include_router(users_router.router)
app.include_router(approvals.router)
app.include_router(approval_history.router)
app.include_router(notifications.router)
app.include_router(recruiter_metrics.router)
app.include_router(dashboard.router)
app.include_router(analytics.router)
app.include_router(reports.router)
app.include_router(audit_logs.router)
app.include_router(events.router)
app.include_router(health.router, prefix="/api/v1", include_in_schema=False)
