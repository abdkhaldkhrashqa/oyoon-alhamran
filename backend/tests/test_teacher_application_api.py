import pytest


@pytest.mark.asyncio
async def test_applicant_can_create_submit_and_withdraw_application(
    api_client,
    make_user,
):
    user = await make_user()
    await api_client.as_user(user)

    create_response = await api_client.post(
        "/teacher-applications"
    )

    assert create_response.status_code == 201

    application = create_response.json()
    application_id = application["id"]

    assert application["status"] == "draft"
    assert application["user_id"] == str(user.id)

    submit_response = await api_client.post(
        f"/teacher-applications/{application_id}/submit"
    )

    assert submit_response.status_code == 200
    assert submit_response.json()["status"] == "submitted"

    withdraw_response = await api_client.post(
        f"/teacher-applications/{application_id}/withdraw"
    )

    assert withdraw_response.status_code == 200
    assert withdraw_response.json()["status"] == "withdrawn"

    history_response = await api_client.get(
        f"/teacher-applications/my/{application_id}/history"
    )

    assert history_response.status_code == 200
    assert len(history_response.json()) >= 3


@pytest.mark.asyncio
async def test_user_cannot_access_another_users_application(
    api_client,
    make_user,
):
    user_a = await make_user()
    user_b = await make_user()

    await api_client.as_user(user_a)

    create_response = await api_client.post(
        "/teacher-applications"
    )

    assert create_response.status_code == 201

    application_id = create_response.json()["id"]

    await api_client.as_user(user_b)

    response = await api_client.get(
        f"/teacher-applications/my/{application_id}"
    )

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_admin_can_review_and_approve_application(
    api_client,
    make_user,
):
    applicant = await make_user()
    admin = await make_user(role_names=["admin"])

    await api_client.as_user(applicant)

    create_response = await api_client.post(
        "/teacher-applications"
    )

    assert create_response.status_code == 201

    application_id = create_response.json()["id"]

    submit_response = await api_client.post(
        f"/teacher-applications/{application_id}/submit"
    )

    assert submit_response.status_code == 200
    assert submit_response.json()["status"] == "submitted"

    await api_client.as_user(admin)

    list_response = await api_client.get(
        "/admin/teacher-applications",
        params={"status": "submitted"},
    )

    assert list_response.status_code == 200
    assert any(
        item["id"] == application_id
        for item in list_response.json()
    )

    review_response = await api_client.post(
        f"/admin/teacher-applications/{application_id}/review"
    )

    assert review_response.status_code == 200
    assert review_response.json()["status"] == "under_review"

    approve_response = await api_client.post(
        f"/admin/teacher-applications/{application_id}/approve",
        json={"decision_reason": "Application approved"},
    )

    assert approve_response.status_code == 200
    assert approve_response.json()["status"] == "approved"


@pytest.mark.asyncio
async def test_admin_can_reject_application_with_valid_reason(
    api_client,
    make_user,
):
    applicant = await make_user()
    admin = await make_user(role_names=["admin"])

    await api_client.as_user(applicant)

    create_response = await api_client.post(
        "/teacher-applications"
    )

    assert create_response.status_code == 201

    application_id = create_response.json()["id"]

    submit_response = await api_client.post(
        f"/teacher-applications/{application_id}/submit"
    )

    assert submit_response.status_code == 200

    await api_client.as_user(admin)

    review_response = await api_client.post(
        f"/admin/teacher-applications/{application_id}/review"
    )

    assert review_response.status_code == 200

    invalid_response = await api_client.post(
        f"/admin/teacher-applications/{application_id}/reject",
        json={"decision_reason": "   "},
    )

    assert invalid_response.status_code == 422

    reject_response = await api_client.post(
        f"/admin/teacher-applications/{application_id}/reject",
        json={"decision_reason": "Incomplete documents"},
    )

    assert reject_response.status_code == 200
    assert reject_response.json()["status"] == "rejected"
    assert reject_response.json()["decision_reason"] == "Incomplete documents"


@pytest.mark.asyncio
async def test_teacher_without_approval_permission_cannot_review(
    api_client,
    make_user,
):
    applicant = await make_user()
    teacher = await make_user(role_names=["teacher"])

    await api_client.as_user(applicant)

    create_response = await api_client.post(
        "/teacher-applications"
    )

    assert create_response.status_code == 201

    application_id = create_response.json()["id"]

    await api_client.post(
        f"/teacher-applications/{application_id}/submit"
    )

    await api_client.as_user(teacher)

    response = await api_client.post(
        f"/admin/teacher-applications/{application_id}/review"
    )

    assert response.status_code == 403