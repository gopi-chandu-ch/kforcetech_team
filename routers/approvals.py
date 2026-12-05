from collections.abc import Mapping
from typing import Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.engine import RowMapping
from sqlalchemy.orm import Session

from core.permissions import Role, require_roles
from database.connection import get_db
from schemas.approvals import (
    ApprovalDetail,
    ApprovalSummary,
    RejectApprovalRequest,
)
from schemas.auth import EmployeeIdentity
from services.candidate_imports import (
    find_existing_candidate_emails,
    insert_candidate_records,
    lock_candidate_imports,
)

router = APIRouter(prefix="/approvals", tags=["approvals"])

_SUMMARY_COLUMNS = """
    id,
    requester_employee_id,
    status,
    filename,
    candidate_count,
    reviewer_employee_id,
    created_at,
    reviewed_at,
    rejection_reason
"""


def _approval_details(row: Mapping[str, Any]) -> dict[str, Any]:
    details = dict(row)
    details["candidates"] = details.pop("candidate_data")
    return details


def _read_approval(
    db: Session,
    approval_id: UUID,
    for_update: bool = False,
) -> RowMapping | None:
    lock_clause = " FOR UPDATE" if for_update else ""
    result = db.execute(
        text(
            """
            SELECT
                id,
                requester_employee_id,
                status,
                filename,
                candidate_count,
                candidate_data,
                reviewer_employee_id,
                created_at,
                reviewed_at,
                rejection_reason
            FROM public.candidate_import_approvals
            WHERE id = :approval_id
            """
            + lock_clause
        ),
        {"approval_id": str(approval_id)},
    )
    return result.mappings().one_or_none()


def _list_approvals(
    db: Session,
    employee: EmployeeIdentity,
    pending_only: bool,
    limit: int,
    offset: int,
) -> list[dict[str, Any]]:
    conditions = []
    params: dict[str, int | str] = {"limit": limit, "offset": offset}

    if pending_only:
        conditions.append("status = 'pending'")
    if employee.role.strip().upper() != Role.ADMIN.value:
        conditions.append("requester_employee_id = :employee_id")
        params["employee_id"] = str(employee.id)

    where_clause = (
        "WHERE " + " AND ".join(conditions)
        if conditions
        else ""
    )
    result = db.execute(
        text(
            f"""
            SELECT {_SUMMARY_COLUMNS}
            FROM public.candidate_import_approvals
            {where_clause}
            ORDER BY created_at DESC, id
            LIMIT :limit OFFSET :offset
            """
        ),
        params,
    )
    return [dict(row) for row in result.mappings().all()]


def _ensure_pending(db: Session, row: Mapping[str, Any]) -> None:
    if row["status"] != "pending":
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This approval request has already been reviewed.",
        )


def _approval_not_found() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail="Approval request not found.",
    )


@router.get("/", response_model=list[ApprovalSummary])
async def list_approvals(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    employee: EmployeeIdentity = Depends(
        require_roles(Role.ADMIN, Role.RECRUITER)
    ),
    db: Session = Depends(get_db),
):
    return _list_approvals(db, employee, False, limit, offset)


@router.get("/pending", response_model=list[ApprovalSummary])
async def list_pending_approvals(
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    employee: EmployeeIdentity = Depends(
        require_roles(Role.ADMIN, Role.RECRUITER)
    ),
    db: Session = Depends(get_db),
):
    return _list_approvals(db, employee, True, limit, offset)


@router.get("/{approval_id}", response_model=ApprovalDetail)
async def get_approval(
    approval_id: UUID,
    employee: EmployeeIdentity = Depends(
        require_roles(Role.ADMIN, Role.RECRUITER)
    ),
    db: Session = Depends(get_db),
):
    row = _read_approval(db, approval_id)
    if row is None:
        raise _approval_not_found()
    if (
        employee.role.strip().upper() != Role.ADMIN.value
        and row["requester_employee_id"] != employee.id
    ):
        raise _approval_not_found()
    return _approval_details(row)


@router.patch("/{approval_id}/approve", response_model=ApprovalDetail)
async def approve_request(
    approval_id: UUID,
    employee: EmployeeIdentity = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    try:
        lock_candidate_imports(db)
        row = _read_approval(db, approval_id, for_update=True)
        if row is None:
            db.rollback()
            raise _approval_not_found()
        _ensure_pending(db, row)

        candidates = row["candidate_data"]
        existing_emails = find_existing_candidate_emails(db, candidates)
        if existing_emails:
            db.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "message": (
                        "Candidate email(s) already exist; "
                        "no candidates were saved."
                    ),
                    "emails": sorted(existing_emails),
                },
            )

        insert_candidate_records(
            db,
            candidates,
            str(row["requester_employee_id"]),
        )
        updated = db.execute(
            text(
                """
                UPDATE public.candidate_import_approvals
                SET status = 'approved',
                    reviewer_employee_id = :reviewer_employee_id,
                    reviewed_at = now()
                WHERE id = :approval_id
                RETURNING
                    id,
                    requester_employee_id,
                    status,
                    filename,
                    candidate_count,
                    candidate_data,
                    reviewer_employee_id,
                    created_at,
                    reviewed_at,
                    rejection_reason
                """
            ),
            {
                "approval_id": str(approval_id),
                "reviewer_employee_id": str(employee.id),
            },
        ).mappings().one()
        db.commit()
        return _approval_details(updated)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to approve the candidate import.",
        ) from exc


@router.patch("/{approval_id}/reject", response_model=ApprovalDetail)
async def reject_request(
    approval_id: UUID,
    request: RejectApprovalRequest,
    employee: EmployeeIdentity = Depends(require_roles(Role.ADMIN)),
    db: Session = Depends(get_db),
):
    try:
        row = _read_approval(db, approval_id, for_update=True)
        if row is None:
            db.rollback()
            raise _approval_not_found()
        _ensure_pending(db, row)

        updated = db.execute(
            text(
                """
                UPDATE public.candidate_import_approvals
                SET status = 'rejected',
                    reviewer_employee_id = :reviewer_employee_id,
                    reviewed_at = now(),
                    rejection_reason = :rejection_reason
                WHERE id = :approval_id
                RETURNING
                    id,
                    requester_employee_id,
                    status,
                    filename,
                    candidate_count,
                    candidate_data,
                    reviewer_employee_id,
                    created_at,
                    reviewed_at,
                    rejection_reason
                """
            ),
            {
                "approval_id": str(approval_id),
                "reviewer_employee_id": str(employee.id),
                "rejection_reason": request.reason,
            },
        ).mappings().one()
        db.commit()
        return _approval_details(updated)
    except HTTPException:
        raise
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to reject the candidate import.",
        ) from exc
