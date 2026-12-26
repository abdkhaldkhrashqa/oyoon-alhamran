import pytest


@pytest.mark.asyncio
async def test_user_can_read_own_account_status(api_client, make_user):
    user = await make_user()
    await api_client.as_user(user)

    response = await api_client.get("/account/status")

    assert response.status_code == 200
    assert response.json()["user_id"] == str(user.id)
    assert response.json()["account_status"] == "active"


@pytest.mark.asyncio
async def test_user_can_create_and_cancel_deletion_request(
    api_client,
    make_user,
):
    user = await make_user()
    await api_client.as_user(user)

    create_response = await api_client.post(
        "/account/deletion-requests"
    )

    assert create_response.status_code == 201
    assert create_response.json()["status"] == "pending"

    request_id = create_response.json()["id"]

    cancel_response = await api_client.post(
        f"/account/deletion-requests/{request_id}/cancel"
    )

    assert cancel_response.status_code == 200
    assert cancel_response.json()["status"] == "cancelled"


@pytest.mark.asyncio
async def test_user_cannot_create_duplicate_open_deletion_requests(
    api_client,
    make_user,
):
    user = await make_user()
    await api_client.as_user(user)

    first_response = await api_client.post(
        "/account/deletion-requests"
    )
    second_response = await api_client.post(
        "/account/deletion-requests"
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


@pytest.mark.asyncio
async def test_non_admin_cannot_suspend_account(
    api_client,
    make_user,
):
    user = await make_user()
    target = await make_user()

    await api_client.as_user(user)

    response = await api_client.post(
        f"/admin/accounts/{target.id}/suspend",
        json={"reason_code": "policy_violation"},
    )

    assert response.status_code == 403


@pytest.mark.asyncio
async def test_admin_can_suspend_and_reactivate_account(
    api_client,
    make_user,
):
    admin = await make_user(role_names=["admin"])
    target = await make_user()

    await api_client.as_user(admin)

    suspend_response = await api_client.post(
        f"/admin/accounts/{target.id}/suspend",
        json={"reason_code": "policy_violation"},
    )

    assert suspend_response.status_code == 200
    assert suspend_response.json()["account_status"] == "suspended"

    activate_response = await api_client.post(
        f"/admin/accounts/{target.id}/activate",
        json={"reason_code": "review_completed"},
    )

    assert activate_response.status_code == 200
    assert activate_response.json()["account_status"] == "active"


@pytest.mark.asyncio
async def test_admin_can_reject_deletion_request(
    api_client,
    make_user,
):
    admin = await make_user(role_names=["admin"])
    applicant = await make_user()

    await api_client.as_user(applicant)

    create_response = await api_client.post(
        "/account/deletion-requests"
    )
    assert create_response.status_code == 201

    request_id = create_response.json()["id"]

    await api_client.as_user(admin)

    reject_response = await api_client.post(
        f"/admin/account-deletion-requests/{request_id}/reject",
        json={
            "reason_code": "deletion_rejected",
            "details": "Rejected by administrator",
        },
    )

    assert reject_response.status_code == 200
    reject_data = reject_response.json()
    assert reject_data["status"] == "rejected"
    assert reject_data["decision_by_user_id"] == str(admin.id)
    assert reject_data["decision_reason_code"] == "deletion_rejected"
    assert reject_data["decision_details"] == "Rejected by administrator"
    assert reject_data["decided_at"] is not None


@pytest.mark.asyncio
async def test_admin_can_process_deletion_request(
    api_client,
    make_user,
):
    admin = await make_user(role_names=["admin"])
    applicant = await make_user()

    await api_client.as_user(applicant)

    create_response = await api_client.post(
        "/account/deletion-requests"
    )
    assert create_response.status_code == 201

    request_id = create_response.json()["id"]

    await api_client.as_user(admin)

    process_response = await api_client.post(
        f"/admin/account-deletion-requests/{request_id}/process",
        json={
            "reason_code": "deletion_approved",
            "details": "Approved by administrator",
        },
    )

    assert process_response.status_code == 200
    process_data = process_response.json()
    assert process_data["status"] == "processing"
    assert process_data["decision_by_user_id"] == str(admin.id)
    assert process_data["decision_reason_code"] == "deletion_approved"
    assert process_data["decision_details"] == "Approved by administrator"
    assert process_data["decided_at"] is not None

    status_response = await api_client.get(
        f"/admin/accounts/{applicant.id}/status"
    )

    assert status_response.status_code == 200
    assert status_response.json()["account_status"] == "pending_deletion"


@pytest.mark.asyncio
async def test_suspended_user_cannot_access_account(
    api_client,
    make_user,
):
    admin = await make_user(role_names=["admin"])
    target = await make_user()

    await api_client.as_user(admin)

    suspend_response = await api_client.post(
        f"/admin/accounts/{target.id}/suspend",
        json={"reason_code": "policy_violation"},
    )
    assert suspend_response.status_code == 200

    await api_client.as_user(target)

    response = await api_client.get("/account/profile")

    assert response.status_code == 403
