from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.database.session import engine
from app.dependencies.authentication import get_db
from app.main import app
from app.models.entities import Candidate, Employee
from app.services.workflow import add_assignment_notification


@pytest.fixture
def workflow_client():
    connection = engine.connect()
    transaction = connection.begin()
    db = Session(bind=connection, expire_on_commit=False)
    recruiter_id = str(uuid4())
    admin_id = str(uuid4())
    second_admin_id = str(uuid4())
    candidate_ids = [str(uuid4()) for _ in range(3)]
    suffix = uuid4().hex[:12]
    recruiter_email = f"workflow-recruiter-{suffix}@example.com"
    admin_email = f"workflow-admin-{suffix}@example.com"
    db.add_all(
        [
            Employee(
                id=recruiter_id,
                full_name="Workflow Recruiter",
                username=f"workflow-recruiter-{suffix}",
                email=recruiter_email,
                role="RECRUITER",
                is_active=True,
                password_hash=hash_password("RecruiterTest123!"),
                metadata_={},
            ),
            Employee(
                id=admin_id,
                full_name="Workflow Admin",
                username=f"workflow-admin-{suffix}",
                email=admin_email,
                role="ADMIN",
                is_active=True,
                password_hash=hash_password("AdminTest123!"),
                metadata_={},
            ),
            Employee(
                id=second_admin_id,
                full_name="Workflow Admin Two",
                username=f"workflow-admin-two-{suffix}",
                email=f"workflow-admin-two-{suffix}@example.com",
                role="ADMIN",
                is_active=True,
                password_hash=hash_password("SecondAdminTest123!"),
                metadata_={},
            ),
        ]
    )
    db.flush()
    db.add_all(
        [
            Candidate(
                id=candidate_id,
                first_name=f"Workflow{index}",
                last_name="Candidate",
                email=f"workflow-candidate-{suffix}-{index}@example.com",
                position="Backend Engineer",
                stage="new",
                source="workflow-test",
                submitted_by_employee_id=recruiter_id,
                metadata_={"requisition_id": "REQ-WORKFLOW-1", "target_client": "KforceTech"},
            )
            for index, candidate_id in enumerate(candidate_ids, start=1)
        ]
    )
    db.flush()

    def override_db():
        yield db

    app.dependency_overrides[get_db] = override_db
    try:
        with TestClient(app) as client:
            yield {
                "client": client,
                "db": db,
                "recruiter_id": recruiter_id,
                "admin_id": admin_id,
                "second_admin_id": second_admin_id,
                "candidate_ids": candidate_ids,
                "recruiter_email": recruiter_email,
                "admin_email": admin_email,
                "second_admin_email": f"workflow-admin-two-{suffix}@example.com",
            }
    finally:
        app.dependency_overrides.pop(get_db, None)
        db.close()
        transaction.rollback()
        connection.close()


def _token(client: TestClient, email: str, password: str) -> str:
    response = client.post(
        "/api/v1/auth/login",
        json={"login_type": "ADMIN" if "admin" in email else "RECRUITER", "email": email, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def test_admin_recruiter_auth_lifecycle_and_role_boundaries(workflow_client):
    client = workflow_client["client"]
    admin_origin = "http://192.168.0.114:5173"
    preflight = client.options(
        "/api/v1/auth/login",
        headers={
            "Origin": admin_origin,
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )
    assert preflight.status_code == 200
    assert preflight.headers["access-control-allow-origin"] == admin_origin

    admin_login = client.post(
        "/api/v1/auth/login",
        headers={"Origin": admin_origin},
        json={
            "login_type": "ADMIN",
            "email": workflow_client["admin_email"],
            "password": "AdminTest123!",
        },
    )
    assert admin_login.status_code == 200
    assert admin_login.headers["access-control-allow-origin"] == admin_origin
    admin_token = admin_login.json()["access_token"]
    second_admin_login = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://192.168.137.15:5173"},
        json={
            "login_type": "ADMIN",
            "email": workflow_client["second_admin_email"],
            "password": "SecondAdminTest123!",
        },
    )
    assert second_admin_login.status_code == 200
    assert second_admin_login.headers["access-control-allow-origin"] == "http://192.168.137.15:5173"
    second_admin_token = second_admin_login.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    second_admin_headers = {"Authorization": f"Bearer {second_admin_token}"}

    first_admin_list = client.get("/api/v1/users/recruiters", headers=admin_headers)
    second_admin_list = client.get("/api/v1/users/recruiters", headers=second_admin_headers)
    assert first_admin_list.status_code == second_admin_list.status_code == 200
    assert first_admin_list.json() == second_admin_list.json()
    remote_admin_list = client.get(
        "/api/v1/users/recruiters",
        headers={**admin_headers, "Origin": "http://192.168.1.25:5173"},
    )
    assert remote_admin_list.status_code == 200
    assert remote_admin_list.headers["access-control-allow-origin"] == "http://192.168.1.25:5173"

    created_admin_username = f"created-admin-{uuid4().hex[:8]}"
    created_admin_email = f"{created_admin_username}@example.com"
    admin_create_payload = {
        "full_name": "Created Admin",
        "username": created_admin_username,
        "email": created_admin_email,
        "password": "InitialAdminPass123!",
    }
    assert client.post("/api/v1/users/admins", json=admin_create_payload).status_code == 401
    created_admin_response = client.post(
        "/api/v1/users/admins",
        headers=second_admin_headers,
        json=admin_create_payload,
    )
    assert created_admin_response.status_code == 201, created_admin_response.text
    created_admin = created_admin_response.json()
    assert created_admin["role"] == "ADMIN"
    assert "password" not in created_admin and "password_hash" not in created_admin
    created_admin_login = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://10.42.23.9:5173"},
        json={"login_type": "ADMIN", "username": created_admin_username, "password": "InitialAdminPass123!"},
    )
    assert created_admin_login.status_code == 200
    assert created_admin_login.headers["access-control-allow-origin"] == "http://10.42.23.9:5173"

    create_response = client.post(
        "/api/v1/users/recruiters",
        headers=admin_headers,
        json={
            "full_name": "Created Recruiter",
            "username": f"created-recruiter-{uuid4().hex[:8]}",
            "email": f"created-recruiter-{uuid4().hex[:8]}@example.com",
            "phone": "+1-555-0100",
            "password": "InitialRecruiterPass123!",
        },
    )
    assert create_response.status_code == 201, create_response.text
    created = create_response.json()
    assert created["role"] == "RECRUITER"
    assert created["must_change_password"] is True
    assert "password" not in created and "password_hash" not in created

    recruiter_login = client.post(
        "/api/v1/auth/login",
        headers={"Origin": "http://192.168.137.15:5173"},
        json={"login_type": "RECRUITER", "username": created["username"], "password": "InitialRecruiterPass123!"},
    )
    assert recruiter_login.status_code == 200, recruiter_login.text
    assert recruiter_login.headers["access-control-allow-origin"] == "http://192.168.137.15:5173"
    recruiter_session = recruiter_login.json()
    refreshed_session_response = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": recruiter_session["refresh_token"]},
    )
    assert refreshed_session_response.status_code == 200
    assert client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": recruiter_session["refresh_token"]},
    ).status_code == 401
    recruiter_session = refreshed_session_response.json()
    recruiter_headers = {"Authorization": f"Bearer {recruiter_session['access_token']}"}

    updated_recruiter = client.put(
        f"/api/v1/users/recruiters/{created['id']}",
        headers=admin_headers,
        json={"full_name": "Updated Recruiter"},
    )
    assert updated_recruiter.status_code == 200
    assert updated_recruiter.json()["full_name"] == "Updated Recruiter"

    assert client.post(
        "/api/v1/auth/login",
        json={"login_type": "ADMIN", "username": created["username"], "password": "InitialRecruiterPass123!"},
    ).status_code == 401
    assert client.post(
        "/api/v1/auth/login",
        json={"login_type": "RECRUITER", "email": workflow_client["admin_email"], "password": "AdminTest123!"},
    ).status_code == 401
    invalid_credentials = client.post(
        "/api/v1/auth/login",
        headers={"Origin": admin_origin},
        json={"login_type": "RECRUITER", "username": created["username"], "password": "WrongPassword123!"},
    )
    assert invalid_credentials.status_code == 401
    assert invalid_credentials.headers["access-control-allow-origin"] == admin_origin
    unauthorized_admin_api = client.get(
        "/api/v1/users/recruiters",
        headers={**recruiter_headers, "Origin": "http://192.168.0.114:5173"},
    )
    assert unauthorized_admin_api.status_code == 403
    assert unauthorized_admin_api.headers["access-control-allow-origin"] == admin_origin
    assert client.post(
        "/api/v1/users/recruiters",
        headers=recruiter_headers,
        json={
            "full_name": "Unauthorized",
            "username": f"unauthorized-{uuid4().hex[:8]}",
            "email": f"unauthorized-{uuid4().hex[:8]}@example.com",
            "password": "InitialRecruiterPass123!",
        },
    ).status_code == 403
    assert client.post(
        "/api/v1/users/admins",
        headers=recruiter_headers,
        json={
            "full_name": "Unauthorized Admin",
            "username": f"unauthorized-admin-{uuid4().hex[:8]}",
            "email": f"unauthorized-admin-{uuid4().hex[:8]}@example.com",
            "password": "InitialAdminPass123!",
        },
    ).status_code == 403
    assert client.post(
        "/api/v1/users",
        headers=admin_headers,
        json={
            "full_name": "Blocked Admin",
            "username": f"blocked-admin-{uuid4().hex[:8]}",
            "email": f"blocked-admin-{uuid4().hex[:8]}@example.com",
            "password": "InitialRecruiterPass123!",
            "role": "ADMIN",
        },
    ).status_code == 403
    assert client.post("/api/v1/auth/register", json={}).status_code == 404

    password_change = client.post(
        "/api/v1/auth/change-password",
        headers=recruiter_headers,
        json={"current_password": "InitialRecruiterPass123!", "new_password": "ChangedRecruiterPass456!"},
    )
    assert password_change.status_code == 200
    assert client.get("/api/v1/auth/me", headers=recruiter_headers).status_code == 401
    assert client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": recruiter_session["refresh_token"]},
    ).status_code == 401

    changed_login = client.post(
        "/api/v1/auth/login",
        json={"login_type": "RECRUITER", "username": created["username"], "password": "ChangedRecruiterPass456!"},
    )
    assert changed_login.status_code == 200
    assert changed_login.json()["user"]["must_change_password"] is False

    admin_only = client.get(
        f"/api/v1/users/recruiters/{created['id']}",
        headers={"Authorization": f"Bearer {changed_login.json()['access_token']}"},
    )
    assert admin_only.status_code == 403

    reset = client.post(
        f"/api/v1/users/recruiters/{created['id']}/reset-password",
        headers=admin_headers,
        json={"new_password": "ResetRecruiterPass789!"},
    )
    assert reset.status_code == 200
    assert client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {changed_login.json()['access_token']}"},
    ).status_code == 401
    reset_login = client.post(
        "/api/v1/auth/login",
        json={"login_type": "RECRUITER", "username": created["username"], "password": "ResetRecruiterPass789!"},
    )
    assert reset_login.status_code == 200
    assert reset_login.json()["user"]["must_change_password"] is True

    deactivate = client.patch(
        f"/api/v1/users/recruiters/{created['id']}/status",
        headers=admin_headers,
        json={"is_active": False},
    )
    assert deactivate.status_code == 200
    assert client.post(
        "/api/v1/auth/login",
        json={"login_type": "RECRUITER", "username": created["username"], "password": "ResetRecruiterPass789!"},
    ).status_code == 401

    logout_response = client.post(
        "/api/v1/auth/logout",
        headers=second_admin_headers,
        json={"refresh_token": second_admin_login.json()["refresh_token"]},
    )
    assert logout_response.status_code == 200
    assert client.get("/api/v1/auth/me", headers=second_admin_headers).status_code == 401
    assert client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": second_admin_login.json()["refresh_token"]},
    ).status_code == 401

    rate_limited_login = {
        "login_type": "ADMIN",
        "username": f"missing-admin-{uuid4().hex[:8]}",
        "password": "WrongPassword123!",
    }
    for attempt_number in range(5):
        response = client.post("/api/v1/auth/login", json=rate_limited_login)
        assert response.status_code == (429 if attempt_number == 4 else 401)


def test_approval_decisions_notifications_history_and_audit(workflow_client):
    client = workflow_client["client"]
    recruiter_token = _token(client, workflow_client["recruiter_email"], "RecruiterTest123!")
    admin_token = _token(client, workflow_client["admin_email"], "AdminTest123!")
    recruiter_headers = {"Authorization": f"Bearer {recruiter_token}"}
    admin_headers = {"Authorization": f"Bearer {admin_token}"}
    ids = workflow_client["candidate_ids"]

    approvals = []
    for candidate_id in ids:
        response = client.post(
            f"/api/v1/approvals/submit/{candidate_id}",
            headers=recruiter_headers,
        )
        assert response.status_code == 201, response.text
        approvals.append(response.json())

    pending = client.get("/api/v1/approvals/pending", headers=admin_headers)
    assert pending.status_code == 200
    assert {row["id"] for row in pending.json()["approvals"]} >= {
        row["id"] for row in approvals
    }
    one_approval = client.get(
        f"/api/v1/approvals/{approvals[0]['id']}",
        headers=recruiter_headers,
    )
    assert one_approval.status_code == 200

    forbidden = client.post(
        f"/api/v1/approvals/{approvals[0]['id']}/approve",
        headers=recruiter_headers,
        json={"comments": "Should not be permitted."},
    )
    assert forbidden.status_code == 403

    decisions = (
        ("approve", "approved", "Approved"),
        ("reject", "rejected", "Rejected"),
        ("request-changes", "changes_requested", "Changes Requested"),
    )
    for approval, (route, _db_status, label) in zip(approvals, decisions):
        body = {"json": {"comments": f"Decision: {label}"}} if route != "approve" else {}
        response = client.post(
            f"/api/v1/approvals/{approval['id']}/{route}",
            headers=admin_headers,
            **body,
        )
        assert response.status_code == 200, response.text
        assert response.json()["approval"]["decision"] == label

    rows = workflow_client["db"].query(Candidate).filter(Candidate.id.in_(ids)).all()
    stage_by_id = {row.id: row.stage for row in rows}
    assert stage_by_id[ids[0]] == "selected"
    assert stage_by_id[ids[1]] == "rejected"
    assert stage_by_id[ids[2]] == "review"

    history = client.get("/api/v1/approval-history", headers=admin_headers)
    assert history.status_code == 200
    own_history = [
        row for row in history.json()["history"] if row["candidate_id"] in ids
    ]
    assert len(own_history) == 6
    by_candidate = client.get(
        f"/api/v1/approval-history/candidate/{ids[0]}",
        headers=recruiter_headers,
    )
    assert [row["decision"] for row in by_candidate.json()["history"]] == ["Approved", "Pending Approval"]
    reviewer_history = client.get(
        f"/api/v1/approval-history/reviewer/{workflow_client['admin_id']}",
        headers=admin_headers,
    )
    assert reviewer_history.status_code == 200
    assert len(reviewer_history.json()["history"]) == 3

    unread = client.get("/api/v1/notifications/unread-count", headers=recruiter_headers)
    assert unread.json()["unread_count"] == 3
    notifications = client.get("/api/v1/notifications", headers=recruiter_headers).json()["notifications"]
    assert len(notifications) == 3
    assert {row["actor_name"] for row in notifications} == {"Workflow Admin"}
    marked = client.patch(
        f"/api/v1/notifications/{notifications[0]['id']}/read",
        headers=recruiter_headers,
    )
    assert marked.status_code == 200
    assert marked.json()["notification"]["is_read"] is True
    assert client.patch("/api/v1/notifications/read-all", headers=recruiter_headers).status_code == 200
    assert client.get("/api/v1/notifications/unread-count", headers=recruiter_headers).json()["unread_count"] == 0

    metric = client.get(
        f"/api/v1/recruiter-metrics/{workflow_client['recruiter_id']}",
        headers=recruiter_headers,
    )
    assert metric.status_code == 200
    counts = metric.json()["recruiter"]
    assert counts["total_submissions"] == 3
    assert counts["approved_count"] == 1
    assert counts["rejected_count"] == 1
    assert counts["changes_requested_count"] == 1
    assert counts["approval_percentage"] == pytest.approx(100 / 3, abs=0.1)

    dashboard = client.get("/api/v1/dashboard/recruiter", headers=recruiter_headers)
    assert dashboard.status_code == 200
    assert dashboard.json()["total_candidates"] == 3
    assert client.get("/api/v1/dashboard/manager", headers=admin_headers).status_code == 200
    assert client.get("/api/v1/dashboard/super-admin", headers=admin_headers).status_code == 200
    assert client.get("/api/v1/dashboard/summary", headers=admin_headers).status_code == 200

    metrics_list = client.get("/api/v1/recruiter-metrics", headers=admin_headers)
    rankings = client.get("/api/v1/recruiter-metrics/rankings", headers=admin_headers)
    assert metrics_list.status_code == 200
    assert rankings.status_code == 200

    analytics = client.get("/api/v1/analytics/approval-statistics", headers=admin_headers)
    assert analytics.status_code == 200
    assert {row["decision"] for row in analytics.json()["history"]} >= {
        "Pending Approval",
        "Approved",
        "Rejected",
        "Changes Requested",
    }
    for path in (
        "/api/v1/analytics/recruitment-funnel",
        "/api/v1/analytics/candidate-status",
        "/api/v1/analytics/candidate-sources",
        "/api/v1/analytics/monthly-trends",
        "/api/v1/analytics/recruiter-performance",
    ):
        assert client.get(path, headers=admin_headers).status_code == 200

    candidate_report = client.get("/api/v1/reports/candidates", headers=recruiter_headers)
    approval_report = client.get("/api/v1/reports/approvals", headers=recruiter_headers)
    performance_report = client.get(
        "/api/v1/reports/recruiter-performance",
        headers=admin_headers,
    )
    summary_report = client.get("/api/v1/reports/recruitment-summary", headers=admin_headers)
    assert candidate_report.status_code == 200
    assert len(candidate_report.json()["candidates"]) == 3
    assert approval_report.status_code == 200
    assert len(approval_report.json()["approvals"]) == 6
    assert performance_report.status_code == 200
    assert summary_report.status_code == 200

    export = client.get("/api/v1/reports/export/excel", headers=recruiter_headers)
    assert export.status_code == 200
    assert export.headers["content-type"].startswith(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
    assert export.content.startswith(b"PK")

    logs = client.get(
        f"/api/v1/audit-logs/entity/approval/{approvals[0]['id']}",
        headers=admin_headers,
    )
    assert logs.status_code == 200
    assert any(row["action"] == "candidate_approved" for row in logs.json()["audit_logs"])
    assert client.get("/api/v1/audit-logs", headers=admin_headers).status_code == 200
    assert client.get(
        f"/api/v1/audit-logs/user/{workflow_client['admin_id']}",
        headers=admin_headers,
    ).status_code == 200
    log_id = logs.json()["audit_logs"][0]["id"]
    assert client.get(f"/api/v1/audit-logs/{log_id}", headers=admin_headers).status_code == 200

    add_assignment_notification(
        workflow_client["db"],
        recipient_id=workflow_client["recruiter_id"],
        candidate_id=ids[0],
        message="A workflow test candidate was assigned.",
        actor_id=workflow_client["admin_id"],
    )
    assignment_notices = client.get(
        "/api/v1/notifications",
        headers=recruiter_headers,
    ).json()["notifications"]
    assignment = next(row for row in assignment_notices if row["type"] == "assignment")
    assert assignment["actor_name"] == "Workflow Admin"
    assert client.delete(
        f"/api/v1/notifications/{assignment['id']}",
        headers=recruiter_headers,
    ).status_code == 204

    resubmitted = client.post(
        f"/api/v1/approvals/submit/{ids[2]}",
        headers=recruiter_headers,
    )
    assert resubmitted.status_code == 201
    assert resubmitted.json()["decision"] == "Pending Approval"
    resubmission_notifications = client.get(
        "/api/v1/notifications",
        headers=admin_headers,
    ).json()["notifications"]
    assert any(row["type"] == "resubmission" for row in resubmission_notifications)
