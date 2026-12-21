from types import SimpleNamespace
from uuid import uuid4
import pytest

from fastapi import Depends, FastAPI

from app.core.security import require_permission
from fastapi.testclient import TestClient

from app.core.security import get_active_user
from app.main import app
from app.core.security import get_current_user
from app.db.session import get_db
import app.core.security as security_module


def test_suspended_user_is_forbidden(monkeypatch):
    fake_user = SimpleNamespace(
        id=uuid4(),
        auth_user_id=uuid4(),
        account_status="suspended",
    )

    async def override_get_db():
        yield object()

    def override_get_current_user():
        return {
            "auth_user_id": str(uuid4()),
            "email": "test@example.com",
        }

    async def fake_get_or_create_user(db, auth_user_id):
        return fake_user

    monkeypatch.setattr(
        security_module,
        "get_or_create_user",
        fake_get_or_create_user,
    )

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_current_user] = override_get_current_user

    try:
        with TestClient(app) as client:
            response = client.get("/auth/me")

        assert response.status_code == 403
        assert response.json()["detail"] == "Your account is not active."

    finally:
        app.dependency_overrides.clear()

def run_owner_access_test(role_assignment):
    fake_user = {
        "id": str(uuid4()),
        "auth_user_id": str(uuid4()),
        "email": "test@example.com",
        "account_status": "active",
    }

    class FakeResult:
        def scalar_one_or_none(self):
            return role_assignment

    class FakeDB:
        async def execute(self, statement):
            return FakeResult()

    async def override_get_db():
        yield FakeDB()

    def override_get_active_user():
        return fake_user

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_active_user] = override_get_active_user

    try:
        with TestClient(app) as client:
            return client.get("/owner/access-check")
    finally:
        app.dependency_overrides.clear()


def test_owner_can_access_owner_endpoint():
    response = run_owner_access_test(uuid4())

    assert response.status_code == 200
    assert response.json()["authorized"] is True
    assert response.json()["role"] == "owner"


def test_revoked_owner_role_is_forbidden():
    response = run_owner_access_test(None)

    assert response.status_code == 403
    assert response.json()["detail"] == (
        "You do not have permission to access this resource."
    )

ROLE_PERMISSIONS = {
    "student": {
        "courses.view",
    },
    "teacher": {
        "courses.view",
        "courses.create",
        "courses.update_own",
        "courses.delete_own",
        "reports.view",
    },
    "admin": {
        "courses.view",
        "courses.create",
        "courses.update_own",
        "courses.delete_own",
        "users.view",
        "users.manage",
        "teachers.approve",
        "roles.view",
        "reports.view",
    },
    "owner": {
        "courses.view",
        "courses.create",
        "courses.update_own",
        "courses.delete_own",
        "users.view",
        "users.manage",
        "teachers.approve",
        "roles.view",
        "roles.assign",
        "roles.revoke",
        "platform.settings.manage",
        "reports.view",
    },
}


def check_permission_access(role, permission):
    test_app = FastAPI()

    fake_user = {
        "id": str(uuid4()),
        "auth_user_id": str(uuid4()),
        "email": "test@example.com",
        "account_status": "active",
    }

    async def override_get_active_user():
        return fake_user

    async def override_get_db():
        yield object()

    async def fake_user_has_permission(
        db,
        user_id,
        permission_name,
    ):
        return permission_name in ROLE_PERMISSIONS[role]

    test_app.dependency_overrides[get_active_user] = (
        override_get_active_user
    )
    test_app.dependency_overrides[get_db] = override_get_db

    test_app.add_api_route(
        "/test-permission",
        lambda: {"authorized": True},
        dependencies=[
            Depends(require_permission(permission))
        ],
    )

    original_function = security_module.user_has_permission
    security_module.user_has_permission = fake_user_has_permission

    try:
        with TestClient(test_app) as client:
            return client.get("/test-permission")

    finally:
        security_module.user_has_permission = original_function
        test_app.dependency_overrides.clear()


@pytest.mark.parametrize(
    "role, permission",
    [
        ("student", "courses.view"),
        ("teacher", "courses.create"),
        ("admin", "users.manage"),
        ("owner", "roles.assign"),
        ("owner", "platform.settings.manage"),
    ],
)
def test_role_can_access_assigned_permission(role, permission):
    response = check_permission_access(role, permission)

    assert response.status_code == 200
    assert response.json()["authorized"] is True


def test_student_cannot_create_courses():
    response = check_permission_access(
        "student",
        "courses.create",
    )

    assert response.status_code == 403

def test_revoked_role_cannot_access_permission(monkeypatch):
    fake_user = {
        "id": str(uuid4()),
        "auth_user_id": str(uuid4()),
        "email": "test@example.com",
        "account_status": "active",
    }

    test_app = FastAPI()

    async def override_get_active_user():
        return fake_user

    async def override_get_db():
        yield object()

    async def fake_user_has_permission(
        db,
        user_id,
        permission_name,
    ):
        # Simulate a revoked role assignment
        return False

    monkeypatch.setattr(
        security_module,
        "user_has_permission",
        fake_user_has_permission,
    )

    test_app.dependency_overrides[get_active_user] = (
        override_get_active_user
    )

    test_app.dependency_overrides[get_db] = override_get_db

    test_app.add_api_route(
        "/test-revoked-role",
        lambda: {"authorized": True},
        dependencies=[
            Depends(require_permission("courses.view"))
        ],
    )

    with TestClient(test_app) as client:
        response = client.get("/test-revoked-role")

    assert response.status_code == 403