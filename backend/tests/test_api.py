from collections.abc import Generator
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app


@pytest.fixture
def client() -> Generator[TestClient, None, None]:
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    test_session_factory = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    def override_get_db() -> Generator[Session, None, None]:
        db = test_session_factory()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    Base.metadata.drop_all(engine)
    engine.dispose()


def register(client: TestClient, email: str = "owner@example.test") -> dict:
    response = client.post(
        "/api/auth/register",
        json={"email": email, "password": "correct-horse-battery-staple"},
    )
    assert response.status_code == 201, response.text
    return response.json()


def create_project(client: TestClient) -> str:
    response = client.post("/api/projects", json={"name": "Authorized assessment"})
    assert response.status_code == 201, response.text
    return response.json()["id"]


def authorize_project(client: TestClient, project_id: str) -> None:
    response = client.post(
        f"/api/projects/{project_id}/authorizations",
        json={
            "scope": ["example.test"],
            "approval_reference": "OWNER-APPROVAL-001",
            "expires_at": (datetime.now(UTC) + timedelta(days=30)).isoformat(),
            "confirm_authorized": True,
        },
    )
    assert response.status_code == 201, response.text


def test_registration_creates_session_and_password_is_not_exposed(client: TestClient) -> None:
    user = register(client)

    assert user["email"] == "owner@example.test"
    assert "password" not in user
    assert "password_hash" not in user
    assert client.get("/api/auth/me").status_code == 200


def test_duplicate_registration_and_invalid_login_are_rejected(client: TestClient) -> None:
    register(client)
    duplicate = client.post(
        "/api/auth/register",
        json={"email": "OWNER@example.test", "password": "correct-horse-battery-staple"},
    )
    invalid = client.post(
        "/api/auth/login",
        json={"email": "owner@example.test", "password": "wrong-password"},
    )

    assert duplicate.status_code == 409
    assert invalid.status_code == 401


def test_logout_revokes_session(client: TestClient) -> None:
    register(client)
    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_projects_are_private_to_their_owner(client: TestClient) -> None:
    register(client)
    project_id = create_project(client)
    client.post("/api/auth/logout")
    register(client, "other@example.test")

    assert client.get(f"/api/projects/{project_id}").status_code == 404
    assert client.get("/api/projects").json() == []


def test_assets_require_current_authorization_and_must_match_scope(client: TestClient) -> None:
    register(client)
    project_id = create_project(client)

    blocked = client.post(
        f"/api/projects/{project_id}/assets",
        json={"kind": "domain", "identifier": "example.test"},
    )
    assert blocked.status_code == 403

    authorize_project(client, project_id)
    allowed = client.post(
        f"/api/projects/{project_id}/assets",
        json={"kind": "domain", "identifier": "example.test"},
    )
    outside = client.post(
        f"/api/projects/{project_id}/assets",
        json={"kind": "domain", "identifier": "api.example.test"},
    )

    assert allowed.status_code == 201, allowed.text
    assert outside.status_code == 403
    assert client.get(f"/api/projects/{project_id}/assets").json()[0]["identifier"] == "example.test"


def test_authorization_requires_explicit_confirmation(client: TestClient) -> None:
    register(client)
    project_id = create_project(client)
    response = client.post(
        f"/api/projects/{project_id}/authorizations",
        json={
            "scope": ["example.test"],
            "approval_reference": "OWNER-APPROVAL-002",
            "expires_at": (datetime.now(UTC) + timedelta(days=2)).isoformat(),
            "confirm_authorized": False,
        },
    )

    assert response.status_code == 400


def test_scope_authorization_can_be_revoked_and_audit_is_readable(client: TestClient) -> None:
    register(client)
    project_id = create_project(client)
    authorize_project(client, project_id)
    authorizations = client.get(f"/api/projects/{project_id}/authorizations")
    authorization_id = authorizations.json()[0]["id"]

    revoked = client.post(
        f"/api/projects/{project_id}/authorizations/{authorization_id}/revoke"
    )
    asset = client.post(
        f"/api/projects/{project_id}/assets",
        json={"kind": "domain", "identifier": "example.test"},
    )
    audit_events = client.get(f"/api/projects/{project_id}/audit-events")

    assert revoked.status_code == 200
    assert revoked.json()["revoked_at"] is not None
    assert asset.status_code == 403
    assert audit_events.status_code == 200
    assert {item["event_type"] for item in audit_events.json()} >= {
        "project.create",
        "scope.authorization.created",
        "scope.authorization.revoked",
    }


def test_missing_authentication_returns_401_not_validation_error(client: TestClient) -> None:
    response = client.get("/api/projects")

    assert response.status_code == 401


def test_subdomains_require_explicit_wildcard_scope(client: TestClient) -> None:
    register(client)
    project_id = create_project(client)
    authorization = client.post(
        f"/api/projects/{project_id}/authorizations",
        json={
            "scope": ["*.example.test"],
            "approval_reference": "WILDCARD-APPROVAL-001",
            "expires_at": (datetime.now(UTC) + timedelta(days=30)).isoformat(),
            "confirm_authorized": True,
        },
    )
    subdomain = client.post(
        f"/api/projects/{project_id}/assets",
        json={"kind": "domain", "identifier": "api.example.test"},
    )
    apex = client.post(
        f"/api/projects/{project_id}/assets",
        json={"kind": "domain", "identifier": "example.test"},
    )

    assert authorization.status_code == 201, authorization.text
    assert subdomain.status_code == 201, subdomain.text
    assert apex.status_code == 403


def test_whitespace_only_project_name_is_rejected(client: TestClient) -> None:
    register(client)
    response = client.post("/api/projects", json={"name": "   "})

    assert response.status_code == 422


def test_whitespace_only_authorization_reference_is_rejected(client: TestClient) -> None:
    register(client)
    project_id = create_project(client)
    response = client.post(
        f"/api/projects/{project_id}/authorizations",
        json={
            "scope": ["example.test"],
            "approval_reference": "   ",
            "expires_at": (datetime.now(UTC) + timedelta(days=2)).isoformat(),
            "confirm_authorized": True,
        },
    )

    assert response.status_code == 422


def test_assessment_tasks_are_queued_listed_and_cancellable(client: TestClient) -> None:
    register(client)
    project_id = create_project(client)
    authorize_project(client, project_id)
    asset_response = client.post(
        f"/api/projects/{project_id}/assets",
        json={"kind": "domain", "identifier": "example.test"},
    )
    asset_id = asset_response.json()["id"]

    created = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"asset_id": asset_id, "task_type": "inventory"},
    )
    task_id = created.json()["id"]
    listed = client.get(f"/api/projects/{project_id}/tasks")
    cancelled = client.post(f"/api/projects/{project_id}/tasks/{task_id}/cancel")
    cancelled_again = client.post(f"/api/projects/{project_id}/tasks/{task_id}/cancel")

    assert asset_response.status_code == 201
    assert created.status_code == 201, created.text
    assert created.json()["status"] == "queued"
    assert listed.json()[0]["id"] == task_id
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"
    assert cancelled_again.status_code == 409


def test_assessment_task_requires_current_scope_authorization(client: TestClient) -> None:
    register(client)
    project_id = create_project(client)
    authorize_project(client, project_id)
    asset_response = client.post(
        f"/api/projects/{project_id}/assets",
        json={"kind": "domain", "identifier": "example.test"},
    )
    authorization_id = client.get(f"/api/projects/{project_id}/authorizations").json()[0]["id"]
    client.post(
        f"/api/projects/{project_id}/authorizations/{authorization_id}/revoke"
    )

    response = client.post(
        f"/api/projects/{project_id}/tasks",
        json={"asset_id": asset_response.json()["id"], "task_type": "inventory"},
    )

    assert response.status_code == 403
