import asyncio
import json
import unittest
from io import BytesIO
from uuid import UUID

import httpx
import openpyxl
from fastapi import FastAPI, HTTPException, UploadFile
from sqlalchemy.exc import SQLAlchemyError

from core.security import get_current_employee
from routers.imports import (
    MAX_FILE_SIZE,
    confirm_import_file,
    router,
    upload_import_file,
)
from schemas.auth import EmployeeIdentity


AUTH_USER_ID = UUID("3e3a8b7b-8a2c-4aaa-8c8c-000000000001")
EMPLOYEE_ID = UUID("3e3a8b7b-8a2c-4aaa-8c8c-000000000002")
APPROVAL_ID = UUID("3e3a8b7b-8a2c-4aaa-8c8c-000000000003")


class FakeResult:
    def __init__(self, values=()):
        self.values = list(values)

    def scalars(self):
        return self

    def all(self):
        return self.values

    def scalar_one(self):
        return APPROVAL_ID


class FakeSession:
    def __init__(self, existing_emails=(), fail_on_insert=False):
        self.existing_emails = {email.lower() for email in existing_emails}
        self.fail_on_insert = fail_on_insert
        self.approval_requests = []
        self.commits = 0
        self.rollbacks = 0

    def execute(self, statement, params=None):
        params = params or {}
        sql = str(statement)
        if "SELECT lower(email)" in sql:
            emails = {
                email.lower() for email in params["emails"]
            }
            return FakeResult(self.existing_emails.intersection(emails))
        if "INSERT INTO public.candidate_import_approvals" in sql:
            if self.fail_on_insert:
                raise SQLAlchemyError("database unavailable")
            self.approval_requests.append(params)
            return FakeResult()
        return FakeResult()

    def commit(self):
        self.commits += 1

    def rollback(self):
        self.rollbacks += 1


class ImportUploadTests(unittest.TestCase):
    def upload(self, filename, content):
        return asyncio.run(
            upload_import_file(
                UploadFile(filename=filename, file=BytesIO(content))
            )
        )

    def assert_bad_upload(self, filename, content, expected_detail):
        with self.assertRaises(HTTPException) as raised:
            self.upload(filename, content)

        self.assertEqual(raised.exception.status_code, 400)
        self.assertEqual(raised.exception.detail, expected_detail)

    def post_upload(self, app, content):
        async def send_request():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url="http://test",
            ) as client:
                return await client.post(
                    "/imports/upload",
                    files={"file": ("candidates.csv", content, "text/csv")},
                )

        return asyncio.run(send_request())

    def confirm(self, content, db):
        return asyncio.run(
            confirm_import_file(
                UploadFile(
                    filename="candidates.csv",
                    file=BytesIO(content),
                ),
                EmployeeIdentity(
                    id=EMPLOYEE_ID,
                    auth_user_id=AUTH_USER_ID,
                    full_name="Test Recruiter",
                    email="recruiter@example.com",
                    role="RECRUITER",
                ),
                db,
            )
        )

    def test_csv_maps_alternative_headers_and_preserves_extra_columns(self):
        content = (
            "Name,Email ID,Mobile,Skills,Job Title,Experience,"
            "Relevant Experience,Company,Recruiter Notes\n"
            "Rahul Kumar,rahul@example.com,9876543210,Python | SQL,"
            "Software Engineer,3,2,ABC Technologies,follow up\n"
        ).encode("utf-8-sig")

        result = self.upload("candidates.csv", content)

        self.assertEqual(
            (
                result["total_candidates"],
                result["valid_count"],
                result["invalid_count"],
            ),
            (1, 1, 0),
        )
        self.assertEqual(
            result["valid_candidates"][0],
            {
                "Candidate Name": "Rahul Kumar",
                "Email": "rahul@example.com",
                "Phone Number": "9876543210",
                "Technical Skills": "Python | SQL",
                "Position": "Software Engineer",
                "Total Experience": "3",
                "Relevant Experience": "2",
                "Current Company": "ABC Technologies",
                "Recruiter Notes": "follow up",
            },
        )

    def test_xlsx_maps_alternative_headers(self):
        workbook = openpyxl.Workbook()
        sheet = workbook.active
        sheet.append(
            [
                "Name",
                "Email ID",
                "Mobile",
                "Skills",
                "Job Title",
                "Experience",
                "Relevant Experience",
                "Company",
            ]
        )
        sheet.append(
            [
                "Rahul Kumar",
                "rahul@example.com",
                "9876543210",
                "Python, SQL",
                "Software Engineer",
                3,
                2,
                "ABC Technologies",
            ]
        )
        content = BytesIO()
        workbook.save(content)

        result = self.upload("candidates.xlsx", content.getvalue())

        self.assertEqual(
            (
                result["total_candidates"],
                result["valid_count"],
                result["invalid_count"],
            ),
            (1, 1, 0),
        )
        self.assertEqual(
            result["valid_candidates"][0]["Current Company"],
            "ABC Technologies",
        )

    def test_rejects_duplicate_and_blank_headers(self):
        self.assert_bad_upload(
            "candidates.csv",
            b"Name,Email,Email ID,Mobile,Skills,Position\n",
            "Multiple columns map to 'Email'.",
        )
        self.assert_bad_upload(
            "candidates.csv",
            b"Name,Email,Mobile,Skills,Position,\n",
            "Column headers must not be blank.",
        )
        self.assert_bad_upload(
            "candidates.csv",
            b"Name,Email,Email,Mobile,Skills,Position\n",
            "Duplicate column header: 'Email'.",
        )

    def test_rejects_missing_required_headers(self):
        self.assert_bad_upload(
            "candidates.csv",
            b"Name,Mobile,Skills,Position\n",
            "Missing required columns: Email.",
        )

    def test_malformed_csv_is_reported_as_bad_request(self):
        self.assert_bad_upload(
            "candidates.csv",
            b"Name,Email,Mobile,Skills,Position\n"
            b"Rahul,rahul@example.com,9876543210,Python,Engineer,"
            b'"unfinished',
            "Malformed CSV file.",
        )

    def test_malformed_xlsx_is_reported_as_bad_request(self):
        self.assert_bad_upload(
            "candidates.xlsx",
            b"not an Excel workbook",
            "Unable to read or validate Excel file.",
        )

    def test_missing_position_value_makes_candidate_invalid(self):
        content = (
            "Name,Email,Mobile,Skills,Job Title\n"
            "Rahul,rahul@example.com,9876543210,Python,\n"
        ).encode()

        result = self.upload("candidates.csv", content)

        self.assertEqual(result["valid_count"], 0)
        self.assertEqual(result["invalid_count"], 1)
        self.assertIn(
            "Position is required.",
            result["invalid_candidates"][0]["errors"],
        )

    def test_rows_with_wrong_column_count_are_invalid_and_preserve_extras(self):
        content = (
            "Name,Email,Mobile,Skills,Position,Notes\n"
            "Short,short@example.com,9876543210,Python\n"
            "Extra,extra@example.com,9876543210,Python,Engineer,note,"
            "unexpected\n"
        ).encode()

        result = self.upload("candidates.csv", content)

        self.assertEqual(result["invalid_count"], 2)
        self.assertIn(
            "Row has 4 values; expected 6.",
            result["invalid_candidates"][0]["errors"],
        )
        self.assertEqual(
            result["invalid_candidates"][1]["candidate"]["_extra_values"],
            ["unexpected"],
        )

    def test_duplicate_emails_are_case_insensitive(self):
        content = (
            "Name,Email,Mobile,Skills,Position\n"
            "First,person@example.com,9876543210,Python,Engineer\n"
            "Second,PERSON@example.com,1234567890,SQL,Engineer\n"
        ).encode()

        result = self.upload("candidates.csv", content)

        self.assertEqual(result["valid_count"], 1)
        self.assertEqual(result["invalid_count"], 1)
        self.assertIn(
            "Duplicate email address.",
            result["invalid_candidates"][0]["errors"],
        )

    def test_csv_row_numbers_track_physical_lines(self):
        content = (
            'Name,Email,Mobile,Skills,Position\n'
            '"First\nCandidate",first@example.com,9876543210,Python,Engineer\n'
            "Second,invalid-email,1234567890,SQL,Engineer\n"
        ).encode()

        result = self.upload("candidates.csv", content)

        self.assertEqual(
            result["invalid_candidates"][0]["row_number"],
            4,
        )

    def test_upload_size_is_limited(self):
        self.assert_bad_upload(
            "candidates.csv",
            b"x" * (MAX_FILE_SIZE + 1),
            "File size must not exceed 10 MB.",
        )

    def test_upload_endpoint_rejects_unauthenticated_requests(self):
        app = FastAPI()
        app.include_router(router)

        response = self.post_upload(app, b"test")

        self.assertEqual(response.status_code, 401)

    def test_upload_endpoint_rejects_viewer_role(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_current_employee] = lambda: EmployeeIdentity(
            id=EMPLOYEE_ID,
            auth_user_id=AUTH_USER_ID,
            full_name="Test Viewer",
            email="viewer@example.com",
            role="VIEWER",
        )

        response = self.post_upload(app, b"test")

        self.assertEqual(response.status_code, 403)

    def test_upload_endpoint_accepts_recruiter_role(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_current_employee] = lambda: EmployeeIdentity(
            id=EMPLOYEE_ID,
            auth_user_id=AUTH_USER_ID,
            full_name="Test Recruiter",
            email="recruiter@example.com",
            role="RECRUITER",
        )
        content = (
            "Name,Email ID,Mobile,Skills,Job Title\n"
            "Rahul,rahul@example.com,9876543210,Python,Engineer\n"
        )

        response = self.post_upload(app, content)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["valid_count"], 1)

    def test_confirm_rejects_unauthenticated_requests(self):
        app = FastAPI()
        app.include_router(router)

        async def send_request():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url="http://test",
            ) as client:
                return await client.post(
                    "/imports/confirm",
                    files={
                        "file": (
                            "candidates.csv",
                            b"Name,Email,Mobile,Skills,Position\n",
                            "text/csv",
                        )
                    },
                )

        response = asyncio.run(send_request())

        self.assertEqual(response.status_code, 401)

    def test_confirm_rejects_viewer_role(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_current_employee] = lambda: EmployeeIdentity(
            id=EMPLOYEE_ID,
            auth_user_id=AUTH_USER_ID,
            full_name="Test Viewer",
            email="viewer@example.com",
            role="VIEWER",
        )

        async def send_request():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url="http://test",
            ) as client:
                return await client.post(
                    "/imports/confirm",
                    files={
                        "file": (
                            "candidates.csv",
                            b"Name,Email,Mobile,Skills,Position\n",
                            "text/csv",
                        )
                    },
                )

        response = asyncio.run(send_request())

        self.assertEqual(response.status_code, 403)

    def test_confirm_rejects_admin_submitter(self):
        app = FastAPI()
        app.include_router(router)
        app.dependency_overrides[get_current_employee] = lambda: EmployeeIdentity(
            id=EMPLOYEE_ID,
            auth_user_id=AUTH_USER_ID,
            full_name="Test Admin",
            email="admin@example.com",
            role="ADMIN",
        )

        async def send_request():
            async with httpx.AsyncClient(
                transport=httpx.ASGITransport(app=app),
                base_url="http://test",
            ) as client:
                return await client.post(
                    "/imports/confirm",
                    files={
                        "file": (
                            "candidates.csv",
                            b"Name,Email,Mobile,Skills,Position\n",
                            "text/csv",
                        )
                    },
                )

        response = asyncio.run(send_request())

        self.assertEqual(response.status_code, 403)

    def test_confirm_creates_approval_without_inserting_candidates(self):
        content = (
            "Name,Email,Mobile,Skills,Job Title,Experience,"
            "Relevant Experience,Company\n"
            "Rahul Kumar,rahul@example.com,9876543210,Python | SQL,"
            "Software Engineer,3,2,ABC Technologies\n"
        ).encode()
        db = FakeSession()

        result = self.confirm(content, db)

        self.assertEqual(result["status"], "pending")
        self.assertEqual(result["approval_id"], str(APPROVAL_ID))
        self.assertEqual(result["candidate_count"], 1)
        self.assertEqual(db.commits, 1)
        self.assertEqual(db.rollbacks, 0)
        self.assertEqual(len(db.approval_requests), 1)
        request = db.approval_requests[0]
        self.assertEqual(
            request["requester_employee_id"],
            str(EMPLOYEE_ID),
        )
        self.assertEqual(request["filename"], "candidates.csv")
        self.assertEqual(request["candidate_count"], 1)
        self.assertEqual(
            json.loads(request["candidate_data"])[0]["Candidate Name"],
            "Rahul Kumar",
        )

    def test_confirm_rejects_entire_batch_when_any_row_is_invalid(self):
        content = (
            "Name,Email,Mobile,Skills,Position\n"
            "Rahul,rahul@example.com,9876543210,Python,Engineer\n"
            "Invalid,not-an-email,1234567890,SQL,Engineer\n"
        ).encode()
        db = FakeSession()

        with self.assertRaises(HTTPException) as raised:
            self.confirm(content, db)

        self.assertEqual(raised.exception.status_code, 422)
        self.assertEqual(db.approval_requests, [])
        self.assertEqual(db.commits, 0)

    def test_confirm_rejects_entire_batch_when_email_already_exists(self):
        content = (
            "Name,Email,Mobile,Skills,Position\n"
            "Rahul,rahul@example.com,9876543210,Python,Engineer\n"
        ).encode()
        db = FakeSession(existing_emails=["RAHUL@example.com"])

        with self.assertRaises(HTTPException) as raised:
            self.confirm(content, db)

        self.assertEqual(raised.exception.status_code, 409)
        self.assertEqual(db.approval_requests, [])
        self.assertEqual(db.commits, 0)
        self.assertEqual(db.rollbacks, 1)
        detail = raised.exception.detail
        self.assertEqual(detail["valid_count"], 0)
        self.assertIn(
            "Email address already exists.",
            detail["invalid_candidates"][0]["errors"],
        )

    def test_confirm_rolls_back_when_database_insert_fails(self):
        content = (
            "Name,Email,Mobile,Skills,Position\n"
            "Rahul,rahul@example.com,9876543210,Python,Engineer\n"
        ).encode()
        db = FakeSession(fail_on_insert=True)

        with self.assertRaises(HTTPException) as raised:
            self.confirm(content, db)

        self.assertEqual(raised.exception.status_code, 500)
        self.assertEqual(db.approval_requests, [])
        self.assertEqual(db.commits, 0)
        self.assertEqual(db.rollbacks, 1)


if __name__ == "__main__":
    unittest.main()
