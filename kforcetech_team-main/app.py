import logging
from contextlib import asynccontextmanager
from collections.abc import AsyncIterator

import uvicorn
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from core.config import settings
from database.base import Base
from database.connection import get_engine
import models  # noqa: F401
from routers import (
    activity,
    approvals,
    auth,
    dashboard,
    employees,
    imports,
    leads,
    pipeline,
)

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialize local application tables and provide shutdown hooks."""
    logger.info("Starting %s", settings.app_name)
    Base.metadata.create_all(bind=get_engine())
    yield
    logger.info("Shutting down %s", settings.app_name)


app = FastAPI(
    title=settings.app_name,
    description="KforceTech Applicant Tracking System API.",
    version=settings.app_version,
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(
    request: Request, exc: Exception
) -> JSONResponse:
    logger.exception(
        "Unhandled exception while handling %s", request.url.path, exc_info=exc
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"},
    )


@app.get("/", tags=["root"])
async def read_root() -> dict[str, str]:
    return {"message": "Welcome to the Kforce Tech API"}


@app.get("/health", tags=["health"])
async def health_check() -> dict[str, str]:
    return {"status": "ok"}


app.include_router(auth.router)
app.include_router(dashboard.router)
app.include_router(employees.router)
app.include_router(leads.router, prefix="/candidates")
app.include_router(leads.router, prefix="/leads", include_in_schema=False)
app.include_router(pipeline.router)
app.include_router(imports.router)
app.include_router(approvals.router)
app.include_router(activity.router)


if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host=settings.host,
        port=settings.port,
        reload=settings.reload,
    )
