from uuid import uuid4

import pytest
from fastapi import HTTPException
from sqlalchemy.dialects import postgresql

from app.routers.approvals import _record_decision
from app.core.permissions import ROLE_MANAGER, ROLE_RECRUITER, ROLE_SUPER_ADMIN
from app.models.entities import (
    Candidate,
    Employee,
)
from app.schemas.candidate_management import CandidateCreate, CandidateUpdate
from app.schemas.workflow import ReviewDecision
from app.services.candidate_management import (
    CandidateManagementService,
    candidate_visibility,
)
from app.services.duplicate_service import DuplicateService, _normalized_identifier
from app.services import resume_service as resume_service_module
from app.services.resume_service import MAX_RESUME_SIZE, ResumeService, validate_resume
from app.services.resume_extraction import extract_resume_fields


class FakeScalars:
    def __init__(self, values):
        self.values = values

    def all(self):
        return self.values

    def __iter__(self):
        return iter(self.values)


class FakeResult:
    def __init__(self, values):
        self.values = values

    def scalars(self):
        return FakeScalars(self.values)

    def scalar_one(self):
        return self.values


class FakeSession:
    def __init__(self, results=None, records=None):
        self.results = list(results or [])
        self.records = records or {}
        self.added = []
        self.statements = []

    def add(self, value):
        self.added.append(value)

    def add_all(self, values):
        self.added.extend(values)

    def flush(self):
        return None

    def get(self, model, key):
        return self.records.get((model, key))

    def execute(self, statement):
        self.statements.append(statement)
        if self.results:
            return self.results.pop(0)
        return FakeResult([])


def test_candidate_create_accepts_frontend_aliases_and_normalizes_email():
    candidate = CandidateCreate(
        fullName="  Jordan Smith ",
        email=" JORDAN@EXAMPLE.COM ",
        primarySkills=[" Python ", "SQL"],
        currentLocation="Seattle",
        expectedRateUsdPerHour="95.50",
    )

    assert candidate.full_name == "Jordan Smith"
    assert candidate.email == "jordan@example.com"
    assert candidate.primary_skills == ["Python", "SQL"]
    assert str(candidate.expected_rate_usd_per_hour) == "95.50"


def test_candidate_create_rejects_client_claimed_profile_verification():
    with pytest.raises(ValueError):
        CandidateCreate(
            fullName="Jordan Smith",
            email="jordan@example.com",
            isProfileVerified=True,
        )


def test_candidate_update_rejects_empty_updates_and_null_identity():
    with pytest.raises(ValueError, match="at least one"):
        CandidateUpdate().fields_to_update()
    with pytest.raises(ValueError):
        CandidateUpdate(email=None)


def test_candidate_visibility_is_role_scoped():
    actor_id = str(uuid4())
    recruiter = Employee(id=actor_id, role=ROLE_RECRUITER)
    admin = Employee(id=actor_id, role=ROLE_SUPER_ADMIN)
    another_admin = Employee(id=actor_id, role=ROLE_MANAGER)

    recruiter_sql = str(candidate_visibility(recruiter).compile(dialect=postgresql.dialect()))
    admin_sql = str(candidate_visibility(admin).compile(dialect=postgresql.dialect()))
    another_admin_sql = str(candidate_visibility(another_admin).compile(dialect=postgresql.dialect()))

    assert "recruiter_id" in recruiter_sql
    assert "submitted_by_employee_id" in recruiter_sql
    assert admin_sql == "true"
    assert another_admin_sql == admin_sql


def test_resume_validation_checks_extension_signature_and_size():
    assert validate_resume("resume.pdf", b"%PDF-1.7 data") == ".pdf"
    with pytest.raises(HTTPException) as bad_extension:
        validate_resume("resume.exe", b"MZ")
    assert bad_extension.value.status_code == 415

    with pytest.raises(HTTPException) as bad_signature:
        validate_resume("resume.pdf", b"not a pdf")
    assert bad_signature.value.status_code == 400

    with pytest.raises(HTTPException) as oversized:
        validate_resume("resume.txt", b"a" * (MAX_RESUME_SIZE + 1))
    assert oversized.value.status_code == 413


def test_resume_text_extraction_maps_fields_without_fabrication():
    text = b"""Jordan Lee
Jordan.Lee@example.com
+1 (206) 555-0147
Current Location: Seattle, WA
Current Company: Northwind
Designation: Senior Python Engineer
Total Experience: 8 years
US IT Experience: 5 years
Primary Skills: Python, SQL, AWS
LinkedIn: https://linkedin.com/in/jordanlee
"""
    fields = extract_resume_fields("resume.txt", text)

    assert fields["fullName"] == "Jordan Lee"
    assert fields["email"] == "jordan.lee@example.com"
    assert fields["currentEmployer"] == "Northwind"
    assert fields["designation"] == "Senior Python Engineer"
    assert fields["totalExperienceYears"] == 8
    assert fields["primarySkills"] == ["Python", "SQL", "AWS"]


def test_duplicate_identifiers_are_normalized():
    assert _normalized_identifier("email", " Candidate@Example.com ") == "candidate@example.com"
    assert _normalized_identifier("phone", "+1 (206) 555-0100") == "12065550100"
    assert _normalized_identifier(
        "linked_in_url", "https://www.linkedin.com/in/example/"
    ) == "linkedin.com/in/example"


def test_candidate_create_update_and_archive_use_service_and_activity():
    actor = Employee(id=str(uuid4()), role=ROLE_RECRUITER, full_name="R. Recruiter")
    db = FakeSession()
    service = CandidateManagementService()
    created = service.create_candidate(
        db,
        actor,
        CandidateCreate(
            fullName="Jordan Smith",
            email="jordan@example.com",
            currentEmployer="Acme",
        ).model_dump(),
    )

    assert created.full_name == "Jordan Smith"
    assert created.recruiter_id == actor.id
    assert any(
        getattr(row, "action", None) == "created" for row in db.added
    )

    updated = service.update_candidate(
        db,
        actor,
        created,
        CandidateUpdate(fullName="Jordan Lee").fields_to_update(),
    )
    assert updated.full_name == "Jordan Lee"
    service.archive_candidate(db, actor, updated)
    assert updated.archived_at is not None
    assert any(
        getattr(row, "action", None) == "archived" for row in db.added
    )


def test_candidate_draft_is_persisted_without_claiming_an_approval():
    actor = Employee(id=str(uuid4()), role=ROLE_RECRUITER, full_name="R. Recruiter")
    candidate = CandidateManagementService().create_candidate(
        FakeSession(),
        actor,
        CandidateCreate(
            fullName="Jordan Smith",
            email="jordan@example.com",
            isDraft=True,
        ).model_dump(),
    )

    assert candidate.metadata_["is_draft"] is True


def test_candidate_search_applies_filters_sorting_and_pagination():
    actor_id = str(uuid4())
    actor = Employee(id=actor_id, role=ROLE_RECRUITER)
    candidate = Candidate(
        id=str(uuid4()),
        first_name="Jordan",
        last_name="Smith",
        email="jordan@example.com",
        position="Engineer",
        stage="review",
        recruiter_id=actor_id,
    )
    db = FakeSession(results=[FakeResult(1), FakeResult([candidate])])

    rows, total = CandidateManagementService().list_candidates(
        db,
        actor,
        query="Jordan",
        stage="review",
        target_client="Kforce",
        h1b_status="Active",
        stamping_status="Valid",
        skill="Python",
        min_experience=5,
        location="Seattle",
        recruiter_id=actor_id,
        approval_status="Pending Approval",
        sort_by="full_name",
        sort_order="asc",
        page=2,
        page_size=10,
    )

    query = str(db.statements[1].compile(dialect=postgresql.dialect()))
    assert total == 1
    assert rows == [candidate]
    assert "ILIKE" in query
    assert "target_client" in query
    assert "h1b_status" in query
    assert "stamping_status" in query
    assert "total_experience_years" in query
    assert "current_location" in query
    assert "OFFSET" in query and "LIMIT" in query
    assert "row_number()" in query


def test_manager_assignment_is_limited_to_team_recruiters():
    manager_id = str(uuid4())
    recruiter_id = str(uuid4())
    manager = Employee(id=manager_id, role=ROLE_MANAGER, full_name="Manager")
    recruiter = Employee(
        id=recruiter_id,
        role=ROLE_RECRUITER,
        is_active=True,
        full_name="Recruiter",
        metadata_={"assigned_manager_id": manager_id},
    )
    candidate = Candidate(
        id=str(uuid4()),
        first_name="Jordan",
        last_name="Smith",
        email="jordan@example.com",
        position="Engineer",
        stage="new",
    )
    db = FakeSession(records={(Employee, recruiter_id): recruiter})

    updated = CandidateManagementService().assign_candidate(
        db, manager, candidate, recruiter_id
    )

    assert updated.recruiter_id == recruiter_id
    assert any(getattr(row, "action", None) == "assigned" for row in db.added)


def test_duplicate_scan_creates_review_alerts_without_auto_merging():
    recruiter_id = str(uuid4())
    first = Candidate(
        id=str(uuid4()),
        first_name="Jordan",
        last_name="Smith",
        email="jordan@example.com",
        phone="+1 206 555 0100",
        position="Engineer",
        stage="new",
        recruiter_id=recruiter_id,
    )
    second = Candidate(
        id=str(uuid4()),
        first_name="Jordan",
        last_name="S.",
        email="JORDAN@example.com",
        phone="12065550100",
        position="Engineer",
        stage="new",
        recruiter_id=recruiter_id,
    )
    actor = Employee(id=recruiter_id, role=ROLE_RECRUITER)
    db = FakeSession(results=[FakeResult([first, second]), FakeResult([])])

    matches = DuplicateService().scan(db, actor)

    assert {match.duplicate_field for match in matches} == {"email", "phone"}
    assert all(match.status == "pending_review" for match in matches)
    assert not any(isinstance(row, Candidate) for row in db.added)


def test_resume_upload_stores_randomized_file_and_metadata(tmp_path, monkeypatch):
    monkeypatch.setattr(resume_service_module, "RESUME_STORAGE", tmp_path)
    actor = Employee(id=str(uuid4()), role=ROLE_RECRUITER)
    candidate = Candidate(
        id=str(uuid4()),
        first_name="Jordan",
        last_name="Smith",
        email="jordan@example.com",
        position="Engineer",
        stage="new",
    )
    db = FakeSession(results=[FakeResult([])])
    service = ResumeService()

    document = service.upload(
        db,
        actor,
        candidate,
        r"C:\private\resume.pdf",
        b"%PDF-1.7 safe sample",
    )

    stored_path = service.file_path(document)
    assert stored_path.read_bytes() == b"%PDF-1.7 safe sample"
    assert document.original_name == "resume.pdf"
    assert document.stored_name != document.original_name
    assert document.version == "v1"
    assert candidate.resume_filename == "resume.pdf"


def test_rejection_and_change_request_require_review_comments():
    actor = Employee(id=str(uuid4()), role=ROLE_MANAGER, full_name="Manager")
    with pytest.raises(HTTPException) as missing_comments:
        _record_decision(uuid4(), "rejected", ReviewDecision(), actor, FakeSession())

    assert missing_comments.value.status_code == 422
