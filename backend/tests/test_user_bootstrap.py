from sqlalchemy import delete, select

from app.models.role import Role
from app.models.user_profile import UserProfile
from app.models.user_role import UserRole


async def test_new_user_gets_profile_and_student_role(
    make_user,
    admin_conn,
    api_client,
):
    user = await make_user()

    await admin_conn.execute(
        delete(UserProfile).where(UserProfile.user_id == user.id)
    )
    await admin_conn.commit()

    await api_client.as_user(user)
    response = await api_client.get("/v1/me")

    assert response.status_code == 200
    data = response.json()

    assert data["id"] == str(user.id)
    assert data["profile"]["user_id"] == str(user.id)
    assert data["profile"]["username"] == f"u_{user.id.hex[:28]}"
    assert "student" in data["roles"]
    assert "courses.view" in data["permissions"]


async def test_existing_teacher_keeps_teacher_role(
    make_user,
    api_client,
):
    user = await make_user(role_names=["teacher"])

    await api_client.as_user(user)
    response = await api_client.get("/v1/me")

    assert response.status_code == 200
    data = response.json()

    assert "teacher" in data["roles"]
    assert "student" not in data["roles"]
    assert "courses.view" in data["permissions"]
    assert "users.manage" not in data["permissions"]


