import pytest


@pytest.mark.parametrize(
    "role_name, expected_status",
    [
        ("student", 403),
        ("teacher", 403),
        ("admin", 403),
        ("owner", 200),
    ],
)
async def test_owner_endpoint_role_access(
    api_client,
    make_user,
    role_name,
    expected_status,
):
    user = await make_user(role_names=[role_name])

    await api_client.as_user(user)

    response = await api_client.get("/owner/access-check")

    assert response.status_code == expected_status

    if expected_status == 200:
        assert response.json()["authorized"] is True
        assert response.json()["role"] == "owner"


async def test_user_without_role_cannot_access_owner_endpoint(
    api_client,
    make_user,
):
    user = await make_user()

    await api_client.as_user(user)

    response = await api_client.get("/owner/access-check")

    assert response.status_code == 403


async def test_anonymous_user_cannot_access_owner_endpoint(
    api_client,
):
    api_client.as_anonymous()

    response = await api_client.get("/owner/access-check")

    assert response.status_code == 401


async def test_auth_me_does_not_expose_auth_user_id(
    api_client,
    make_user,
):
    user = await make_user()

    await api_client.as_user(user)

    response = await api_client.get("/auth/me")

    assert response.status_code == 200

    body = response.json()

    assert body["authenticated"] is True
    assert "auth_user_id" not in body["user"]
    assert "id" in body["user"]
    assert "email" in body["user"]
    assert "account_status" in body["user"]