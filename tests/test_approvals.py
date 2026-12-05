import asyncio
import unittest
from datetime import datetime, timezone
from uuid import UUID

import httpx
from fastapi import FastAPI, HTTPException
from sqlalchemy.exc import SQLAlchemyError

from core.security import get_current_employee
from database.connection import get_db
from routers.approvals import approve_request, get_approval, reject_request, router
from schemas.approvals import RejectApprovalRequest
from schemas.auth import EmployeeIdentity


AUTH_ADMIN_ID = UUID("3e3a8b7b-8a2c-4aaa-8c8c-000000000011")
ADMIN_ID = UUID("3e3a8b7b-8a2c-4aaa-8c8c-000000000012")
REQUESTER_ID = UUID("3e3a8b7b-8a2c-4aaa-8c8c-000000000013")
APPROVAL_ID = UUID("3e3a8b7b-8a2c-4aaa-8c8c-000000000014")


class FakeResult:
    def __init__(self, rows=()):
        self.rows = list(rows)

    def mappings(self):
        return self

    def one_or_none(self):
        return self.rows[0] if self.rows else None

    def one(self):
        return self.rows[0]

    def all(self):
        return self.rows

    def scalars(self):
        return self


class FakeSession:
    def __init__(
        self,
        status="pending",
        existing_emails=(),
        fail_on_insert=False,
    ):
        self.row = {
            "id": APPROVAL_ID,
            "requester_employee_id": REQUESTER_ID,
            "status": status,
            "filename": "candidates.xlsx",
            "candidate_count": 1,
            "candidate_data": [
                {
                    "Candidate Name": "Rahul Kumar",
                    "Email": "rahul@example.com",
                    "Phone Number": "9876543210",
                    "Technical Skills": "Python, SQL",
                    "Position": "Software Engineer",
                    "Total Experience": 3,
                    "Relevant Experience": 2,
                    "Current Company": "ABC Technologies",
                }
            ],
            "reviewer_employee_id": None,
            "created_at": datetime.now(timezone.utc),
            "reviewed_at": None,
            "rejection_reason": None,
        }
        self.existing_emails = {email.lower() for email in existing_emails}
        self.fail_on_insert = fail_on_insert
        self.inserted_candidates = []
        self.commits = 0
        self.rollbacks = 0

    def execute(self, statement, params=None):
        sql = str(statement)
        params = params or {}
        if "SELECT lower(email)" in sql:
            emails = {email.lower() for email in params["emails"]}
            return FakeResult(self.existing_emails.intersection(emails))
        if "FROM public.candidate_import_approvals" in sql:
            if params.get("approval_id") == str(APPROVAL_ID):
                return FakeResult([dict(self.row)])
            return FakeResult()
        if "INSERT INTO public.candidates" in sql:
            if self.fail_on_insert:
                raise SQLAlchemyError("database unavailable")
            self.inserted_candidates.append(params)
            return FakeResult()
        if "UPDATE public.candidate_import_approvals" in sql:
            self.row["status"] = (
                "approved" if "status = 'approved'" in sql else "rejected"
            )
            self.row["reviewer_employee_id"] = UUID(
                params["reviewer_employee_id"]
            )
            self.row["reviewed_at"] = datetime.now(timezone.utc)
            if "rejection_reason" in params:
                self.row["rejection_reason"] = params["rejection_reason"]
            return FakeResult([dict(self.row)])
        return FakeResult()

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


def employee(employee_id, role, auth_user_id=AUTH_ADMIN_ID):
    return EmployeeIdentity(
        id=employee_id,
        auth_user_id=auth_user_id,
        full_name=f"Test {role.title()}",
        email=f"{role.lower()}@example.com",
        role=role,
    )


class ApprovalTests(unittest.TestCase):
    def test_admin_approval_inserts_candidates_and_marks_request_approved(self):
        db = FakeSession()

        result = asyncio.run(
            approve_request(APPROVAL_ID, employee(ADMIN_ID, "ADMIN"), db)
        )

        self.assertEqual(result["status"], "approved")
        self.assertEqual(db.commits, 1)
        self.assertEqual(db.rollbacks, 0)
        self.assertEqual(len(db.inserted_candidates), 1)
        inserted = db.inserted_candidates[0]
        self.assertEqual(inserted["first_name"], "Rahul")
        self.assertEqual(inserted["last_name"], "Kumar")
        self.assertEqual(inserted["submitted_by_employee_id"], str(REQUESTER_ID))
        self.assertEqual(
            inserted["metadata"],
            (
                '{"technical_skills": "Python, SQL", '
                '"total_experience": 3, "relevant_experience": 2, '
                '"current_company": "ABC Technologies", '
                '"current_location": null, "preferred_location": null, '
                '"visa_status": null, "resume_url": null}'
            ),
        )

    def test_existing_email_prevents_approval_and_candidate_insert(self):
        db = FakeSession(existing_emails=["RAHUL@example.com"])

        with self.assertRaises(HTTPException) as raised:
            asyncio.run(
                approve_request(APPROVAL_ID, employee(ADMIN_ID, "ADMIN"), db)
            )

        self.assertEqual(raised.exception.status_code, 409)
        self.assertEqual(db.row["status"], "pending")
        self.assertEqual(db.inserted_candidates, [])
        self.assertEqual(db.commits, 0)
        self.assertEqual(db.rollbacks, 1)

    def test_candidate_insert_failure_rolls_back_approval(self):
        db = FakeSession(fail_on_insert=True)

        with self.assertRaises(HTTPException) as raised:
            asyncio.run(
                approve_request(APPROVAL_ID, employee(ADMIN_ID, "ADMIN"), db)
            )

        self.assertEqual(raised.exception.status_code, 500)
        self.assertEqual(db.row["status"], "pending")
        self.assertEqual(db.commits, 0)
        self.assertEqual(db.rollbacks, 1)

    def test_already_reviewed_request_cannot_be_approved_again(self):
        db = FakeSession(status="rejected")

        with self.assertRaises(HTTPException) as raised:
            asyncio.run(
                approve_request(APPROVAL_ID, employee(ADMIN_ID, "ADMIN"), db)
            )

        self.assertEqual(raised.exception.status_code, 409)
        self.assertEqual(db.inserted_candidates, [])
        self.assertEqual(db.rollbacks, 1)

    def test_reject_stores_reason_without_inserting_candidates(self):
        db = FakeSession()

        result = asyncio.run(
            reject_request(
                APPROVAL_ID,
                RejectApprovalRequest(reason="Missing required details."),
                employee(ADMIN_ID, "ADMIN"),
                db,
            )
        )

        self.assertEqual(result["status"], "rejected")
        self.assertEqual(
            result["rejection_reason"],
            "Missing required details.",
        )
        self.assertEqual(db.inserted_candidates, [])
        self.assertEqual(db.commits, 1)

    def test_requester_can_read_own_approval(self):
        db = FakeSession()

        result = asyncio.run(
            get_approval(APPROVAL_ID, employee(REQUESTER_ID, "RECRUITER"), db)
        )

        self.assertEqual(result["id"], APPROVAL_ID)
        self.assertEqual(
            result["candidates"][0]["Email"],
            "rahul@example.com",
        )

    def test_requester_cannot_read_another_employee_approval(self):
        db = FakeSession()
        other_requester = UUID("3e3a8b7b-8a2c-4aaa-8c8c-000000000015")

        with self.assertRaises(HTTPException) as raised:
            asyncio.run(
                get_approval(
                    APPROVAL_ID,
                    employee(other_requester, "RECRUITER"),
                    db,
                )
            )

        self.assertEqual(raised.exception.status_code, 404)

    def test_only_admins_can_approve(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_current_employee] = lambda: employee(
            REQUESTER_ID,
            "RECRUITER",
        )
        app.dependency_overrides[get_db] = lambda: FakeSession()

        async def send_request():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url="http://test",
            ) as client:
                return await client.patch(
                    f"/approvals/{APPROVAL_ID}/approve"
                )

        response = asyncio.run(send_request())

        self.assertEqual(response.status_code, 403)

    def test_rejection_reason_must_not_be_blank(self):
        with self.assertRaises(ValueError):
            RejectApprovalRequest(reason="   ")


if __name__ == "__main__":
    unittest.main()
