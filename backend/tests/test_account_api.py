import pytest


@pytest.mark.asyncio
async def test_get_own_profile(api_client, make_user):
    user = await make_user()
    await api_client.as_user(user)

    response = await api_client.get("/account/profile")

    assert response.status_code == 200
    assert response.json()["username"] == user.username


@pytest.mark.asyncio
async def test_update_own_profile(api_client, make_user):
    user = await make_user()
    await api_client.as_user(user)

    response = await api_client.patch(
        "/account/profile",
        json={"display_name": "Test Account"},
    )

    assert response.status_code == 200
    assert response.json()["display_name"] == "Test Account"


@pytest.mark.asyncio
async def test_change_username(api_client, make_user):
    user = await make_user()
    await api_client.as_user(user)

    new_username = f"new_{user.username}"

    response = await api_client.patch(
        "/account/username",
        json={"username": new_username},
    )

    assert response.status_code == 200
    assert response.json()["username"] == new_username


@pytest.mark.asyncio
async def test_update_own_preferences(api_client, make_user):
    user = await make_user()
    await api_client.as_user(user)

    response = await api_client.patch(
        "/account/preferences",
        json={"theme": "dark", "notifications": True},
    )

    assert response.status_code == 200
    assert response.json()["theme"] == "dark"
    assert response.json()["notifications"] is True


@pytest.mark.asyncio
async def test_user_preferences_are_isolated(api_client, make_user):
    user_a = await make_user()
    user_b = await make_user()

    await api_client.as_user(user_a)

    update_response = await api_client.patch(
        "/account/preferences",
        json={"private_setting": "user_a_only"},
    )
    assert update_response.status_code == 200

    await api_client.as_user(user_b)

    response = await api_client.get("/account/preferences")

    assert response.status_code == 200
    assert "private_setting" not in response.json()


@pytest.mark.asyncio
async def test_record_and_revoke_consent(api_client, make_user):
    user = await make_user()
    await api_client.as_user(user)

    grant_response = await api_client.post(
        "/account/consents",
        json={
            "document_type": "terms",
            "document_version": "1.0",
            "source": "web",
        },
    )

    assert grant_response.status_code == 200

    revoke_response = await api_client.post(
        "/account/consents/revoke",
        json={
            "document_type": "terms",
            "document_version": "1.0",
            "source": "web",
        },
    )

    assert revoke_response.status_code == 200

    history_response = await api_client.get("/account/consents")

    assert history_response.status_code == 200

    history = history_response.json()

    assert len(history) == 2
    assert {item["consent_status"] for item in history} == {
        "granted",
        "revoked",
    }


@pytest.mark.asyncio
async def test_anonymous_user_cannot_access_account(api_client):
    api_client.as_anonymous()

    response = await api_client.get("/account/profile")

    assert response.status_code == 401
@pytest.mark.asyncio
async def test_user_cannot_read_another_users_profile(api_client, make_user):
    user_a = await make_user()
    user_b = await make_user()

    await api_client.as_user(user_a)

    response_a = await api_client.get("/account/profile")
    username_a = response_a.json()["username"]

    await api_client.as_user(user_b)

    response_b = await api_client.get("/account/profile")

    assert response_b.status_code == 200
    assert response_b.json()["username"] == user_b.username
    assert response_b.json()["username"] != username_a


@pytest.mark.asyncio
async def test_user_cannot_read_another_users_consents(api_client, make_user):
    user_a = await make_user()
    user_b = await make_user()

    await api_client.as_user(user_a)

    grant_response = await api_client.post(
        "/account/consents",
        json={
            "document_type": "terms",
            "document_version": "1.0",
            "source": "web",
        },
    )

    assert grant_response.status_code == 200

    await api_client.as_user(user_b)

    response = await api_client.get("/account/consents")

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_profile_rejects_unsupported_update_field(api_client, make_user):
    user = await make_user()
    await api_client.as_user(user)

    response = await api_client.patch(
        "/account/profile",
        json={"username": "unauthorized_username_change"},
    )

    assert response.status_code == 422

    profile_response = await api_client.get("/account/profile")

    assert profile_response.status_code == 200
    assert profile_response.json()["username"] == user.username
@pytest.mark.asyncio
async def test_profile_rejects_null_preferred_language(api_client, make_user):
    user = await make_user()
    await api_client.as_user(user)

    response = await api_client.patch(
        "/account/profile",
        json={"preferred_language": None},
    )

    assert response.status_code == 422

    profile_response = await api_client.get("/account/profile")

    assert profile_response.status_code == 200
    assert profile_response.json()["preferred_language"] == "en"
@pytest.mark.asyncio
async def test_profile_rejects_fields_exceeding_max_length(api_client, make_user):
    user = await make_user()
    await api_client.as_user(user)

    invalid_updates = [
        {"display_name": "x" * 101},
        {"preferred_language": "x" * 11},
        {"timezone": "x" * 65},
        {"avatar_key": "x" * 501},
    ]

    for payload in invalid_updates:
        response = await api_client.patch("/account/profile", json=payload)
        assert response.status_code == 422
@pytest.mark.asyncio
async def test_consent_rejects_invalid_payloads(api_client, make_user):
    user = await make_user()
    await api_client.as_user(user)

    invalid_payloads = [
        {
            "document_type": "unknown",
            "document_version": "1.0",
            "source": "web",
        },
        {
            "document_type": "terms",
            "document_version": "x" * 31,
            "source": "web",
        },
        {
            "document_type": "terms",
            "document_version": "1.0",
            "source": "x" * 51,
        },
    ]

    for payload in invalid_payloads:
        response = await api_client.post("/account/consents", json=payload)
        assert response.status_code == 422
@pytest.mark.asyncio
async def test_username_rejects_invalid_formats(api_client, make_user):
    user = await make_user()
    await api_client.as_user(user)

    invalid_usernames = [
        "ab",
        "x" * 31,
        "invalid username",
        "user@name",
    ]

    for username in invalid_usernames:
        response = await api_client.patch(
            "/account/username",
            json={"username": username},
        )
        assert response.status_code == 422
