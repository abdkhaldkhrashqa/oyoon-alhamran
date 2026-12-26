import pytest
from sqlalchemy import delete

from app.models.points_ledger import PointsLedger
from app.models.student_question import StudentQuestion


@pytest.mark.asyncio
async def test_teacher_question_answer_review_rating_flow(
    api_client,
    make_user,
    admin_conn,
):
    student = await make_user(["student"])
    teacher = await make_user(["teacher"])
    admin = await make_user(["admin"])

    question_id = None

    try:
        await api_client.as_user(student)

        response = await api_client.post(
            "/v1/teacher-questions",
            json={
                "subject_label": "Mathematics",
                "language_code": "en",
                "body": "I need help understanding quadratic equations.",
            },
        )

        assert response.status_code == 201, response.text
        question_id = response.json()["id"]

        await api_client.as_user(teacher)

        response = await api_client.get("/v1/teacher/questions")

        assert response.status_code == 200, response.text

        question = next(
            item
            for item in response.json()
            if item["id"] == question_id
        )

        assert "asker_user_id" not in question
        assert "asker_username" not in question
        assert "asker_name" not in question

        response = await api_client.post(
            f"/v1/teacher/questions/{question_id}/answers",
            json={
                "body": (
                    "A quadratic equation has the form "
                    "ax squared plus bx plus c equals zero."
                )
            },
        )

        assert response.status_code == 201, response.text
        answer_id = response.json()["id"]

        await api_client.as_user(admin)

        response = await api_client.post(
            f"/v1/admin/teacher-answers/{answer_id}/accept",
            json={"note": "Answer reviewed and accepted."},
        )

        assert response.status_code == 200, response.text
        assert response.json()["status"] == "accepted"

        await api_client.as_user(student)

        response = await api_client.get(
            f"/v1/teacher-questions/{question_id}"
        )

        assert response.status_code == 200, response.text

        detail = response.json()
        assert detail["status"] == "answered"
        assert len(detail["answers"]) == 1
        assert detail["answers"][0]["id"] == answer_id

        response = await api_client.post(
            f"/v1/teacher-answers/{answer_id}/rating",
            json={
                "rating": 5,
                "comment": "Clear and helpful explanation.",
            },
        )

        assert response.status_code == 201, response.text

        response = await api_client.post(
            f"/v1/teacher-answers/{answer_id}/rating",
            json={"rating": 4},
        )

        assert response.status_code == 409, response.text

        await api_client.as_user(teacher)

        response = await api_client.get("/v1/me/points")

        assert response.status_code == 200, response.text
        assert response.json()["balance"] == 0

    finally:
        if question_id is not None:
            await admin_conn.execute(
                delete(PointsLedger).where(
                    PointsLedger.user_id == teacher.id
                )
            )

            await admin_conn.execute(
                delete(StudentQuestion).where(
                    StudentQuestion.id == question_id
                )
            )

            await admin_conn.commit()

from types import SimpleNamespace

from sqlalchemy import func, select

from app.models.points_ledger import PointsLedger
from app.services import teaching_review_service


@pytest.mark.asyncio
async def test_accepting_same_answer_twice_awards_points_once(
    api_client,
    make_user,
    admin_conn,
    monkeypatch,
):
    monkeypatch.setattr(
        teaching_review_service,
        "settings",
        SimpleNamespace(points_answer_accepted=10),
    )

    student = await make_user(["student"])
    teacher = await make_user(["teacher"])
    admin = await make_user(["admin"])

    question_id = None

    try:
        await api_client.as_user(student)

        response = await api_client.post(
            "/v1/teacher-questions",
            json={
                "subject_label": "Physics",
                "language_code": "en",
                "body": "Can you explain Newton's second law?",
            },
        )

        assert response.status_code == 201, response.text
        question_id = response.json()["id"]

        await api_client.as_user(teacher)

        response = await api_client.post(
            f"/v1/teacher/questions/{question_id}/answers",
            json={
                "body": (
                    "Newton's second law states that force "
                    "equals mass multiplied by acceleration."
                )
            },
        )

        assert response.status_code == 201, response.text
        answer_id = response.json()["id"]

        await api_client.as_user(admin)

        for _ in range(2):
            response = await api_client.post(
                f"/v1/admin/teacher-answers/{answer_id}/accept",
                json={"note": "Approved."},
            )
            assert response.status_code == 200, response.text

        result = await admin_conn.execute(
            select(func.count())
            .select_from(PointsLedger)
            .where(
                PointsLedger.user_id == teacher.id,
                PointsLedger.idempotency_key
                == f"answer_accepted:{answer_id}",
            )
        )

        assert result.scalar_one() == 1

        await api_client.as_user(teacher)

        response = await api_client.get("/v1/me/points")

        assert response.status_code == 200, response.text
        assert response.json()["balance"] == 10

    finally:
        await admin_conn.execute(
            delete(PointsLedger).where(
                PointsLedger.user_id == teacher.id
            )
        )

        if question_id is not None:
            await admin_conn.execute(
                delete(StudentQuestion).where(
                    StudentQuestion.id == question_id
                )
            )

        await admin_conn.commit()
@pytest.mark.asyncio
async def test_zero_award_and_manual_adjustment_idempotency(
    api_client,
    make_user,
    admin_conn,
    monkeypatch,
):
    monkeypatch.setattr(
        teaching_review_service,
        "settings",
        SimpleNamespace(points_answer_accepted=0),
    )

    student = await make_user(["student"])
    teacher = await make_user(["teacher"])
    admin = await make_user(["admin"])

    question_id = None

    try:
        await api_client.as_user(student)

        response = await api_client.post(
            "/v1/teacher-questions",
            json={
                "subject_label": "Science",
                "language_code": "en",
                "body": "How does photosynthesis work in plants?",
            },
        )
        assert response.status_code == 201, response.text
        question_id = response.json()["id"]

        await api_client.as_user(teacher)

        response = await api_client.post(
            f"/v1/teacher/questions/{question_id}/answers",
            json={
                "body": (
                    "Photosynthesis converts light energy "
                    "into chemical energy in plants."
                )
            },
        )
        assert response.status_code == 201, response.text
        answer_id = response.json()["id"]

        await api_client.as_user(admin)

        response = await api_client.post(
            f"/v1/admin/teacher-answers/{answer_id}/accept",
            json={},
        )
        assert response.status_code == 200, response.text

        result = await admin_conn.execute(
            select(func.count())
            .select_from(PointsLedger)
            .where(
                PointsLedger.user_id == teacher.id,
                PointsLedger.idempotency_key
                == f"answer_accepted:{answer_id}",
            )
        )
        assert result.scalar_one() == 0

        payload = {
            "user_id": str(teacher.id),
            "delta": 25,
            "reason": "Manual points correction",
        }

        headers = {"Idempotency-Key": "p12-manual-adjust-test-001"}

        first = await api_client.post(
            "/v1/admin/points/adjust",
            json=payload,
            headers=headers,
        )
        assert first.status_code == 200, first.text

        second = await api_client.post(
            "/v1/admin/points/adjust",
            json=payload,
            headers=headers,
        )
        assert second.status_code == 200, second.text

        assert first.json()["id"] == second.json()["id"]

        await api_client.as_user(teacher)

        response = await api_client.get("/v1/me/points")
        assert response.status_code == 200, response.text
        assert response.json()["balance"] == 25

    finally:
        await admin_conn.execute(
            delete(PointsLedger).where(
                PointsLedger.user_id == teacher.id
            )
        )

        if question_id is not None:
            await admin_conn.execute(
                delete(StudentQuestion).where(
                    StudentQuestion.id == question_id
                )
            )

        await admin_conn.commit()
from sqlalchemy import delete, func, select


@pytest.mark.asyncio
async def test_teaching_and_points_permission_boundaries(
    api_client,
    make_user,
):
    student = await make_user(["student"])
    teacher = await make_user(["teacher"])
    admin = await make_user(["admin"])

    try:
        await api_client.as_user(student)

        response = await api_client.get("/v1/teacher/questions")
        assert response.status_code == 403, response.text

        response = await api_client.get("/v1/admin/teacher-answers")
        assert response.status_code == 403, response.text

        response = await api_client.post(
            "/v1/admin/points/adjust",
            json={
                "user_id": str(student.id),
                "delta": 10,
                "reason": "Permission boundary test",
            },
            headers={"Idempotency-Key": "p12-permission-student-001"},
        )
        assert response.status_code == 403, response.text

        await api_client.as_user(teacher)

        response = await api_client.get("/v1/admin/teacher-answers")
        assert response.status_code == 403, response.text

        response = await api_client.post(
            "/v1/admin/points/adjust",
            json={
                "user_id": str(teacher.id),
                "delta": 10,
                "reason": "Permission boundary test",
            },
            headers={"Idempotency-Key": "p12-permission-teacher-001"},
        )
        assert response.status_code == 403, response.text

        await api_client.as_user(admin)

        response = await api_client.get("/v1/admin/teacher-answers")
        assert response.status_code == 200, response.text

    finally:
        pass

@pytest.mark.asyncio
async def test_teacher_summary_visibility(
    api_client,
    make_user,
):
    teacher = await make_user(["teacher"])
    student = await make_user(["student"])

    await api_client.as_user(student)

    response = await api_client.get(
        f"/v1/teachers/{teacher.id}/summary"
    )

    assert response.status_code == 200, response.text

    summary = response.json()

    assert "display_name" in summary
    assert "specialization" in summary
    assert "accepted_answers_count" in summary
    assert "rating_average" in summary
    assert "rating_count" in summary

    response = await api_client.get(
        f"/v1/teachers/{student.id}/summary"
    )

    assert response.status_code == 404, response.text


@pytest.mark.asyncio
async def test_question_ownership_and_unaccepted_answer_isolation(
    api_client,
    make_user,
    admin_conn,
):
    student = await make_user(["student"])
    another_student = await make_user(["student"])
    teacher = await make_user(["teacher"])

    question_id = None

    try:
        await api_client.as_user(student)

        response = await api_client.post(
            "/v1/teacher-questions",
            json={
                "subject_label": "Mathematics",
                "language_code": "en",
                "body": "How do I solve a linear equation?",
            },
        )

        assert response.status_code == 201, response.text
        question_id = response.json()["id"]

        await api_client.as_user(another_student)

        response = await api_client.get(
            f"/v1/teacher-questions/{question_id}"
        )

        assert response.status_code == 404, response.text

        await api_client.as_user(teacher)

        response = await api_client.post(
            f"/v1/teacher/questions/{question_id}/answers",
            json={
                "body": (
                    "To solve a linear equation, isolate "
                    "the variable using inverse operations."
                )
            },
        )

        assert response.status_code == 201, response.text

        await api_client.as_user(student)

        response = await api_client.get(
            f"/v1/teacher-questions/{question_id}"
        )

        assert response.status_code == 200, response.text
        assert response.json()["answers"] == []

    finally:
        if question_id is not None:
            await admin_conn.execute(
                delete(StudentQuestion).where(
                    StudentQuestion.id == question_id
                )
            )
            await admin_conn.commit()

@pytest.mark.asyncio
async def test_teacher_cannot_answer_own_question(
    api_client,
    make_user,
    admin_conn,
):
    teacher = await make_user(["teacher"])
    question_id = None

    try:
        await api_client.as_user(teacher)

        response = await api_client.post(
            "/v1/teacher-questions",
            json={
                "subject_label": "Physics",
                "language_code": "en",
                "body": "I want to understand the laws of motion.",
            },
        )

        assert response.status_code == 201, response.text
        question_id = response.json()["id"]

        response = await api_client.post(
            f"/v1/teacher/questions/{question_id}/answers",
            json={
                "body": (
                    "The laws of motion describe the relationship "
                    "between force and movement."
                )
            },
        )

        assert response.status_code == 403, response.text
        assert "SELF_ANSWER_FORBIDDEN" in response.text

    finally:
        if question_id is not None:
            await admin_conn.execute(
                delete(StudentQuestion).where(
                    StudentQuestion.id == question_id
                )
            )
            await admin_conn.commit()



@pytest.mark.asyncio
async def test_points_ledger_is_append_only(admin_conn):
    from sqlalchemy import text

    result = await admin_conn.execute(
        text("""
            SELECT
                has_table_privilege(
                    'oyoon_app',
                    'teaching.points_ledger',
                    'SELECT'
                ) AS can_select,
                has_table_privilege(
                    'oyoon_app',
                    'teaching.points_ledger',
                    'INSERT'
                ) AS can_insert,
                has_table_privilege(
                    'oyoon_app',
                    'teaching.points_ledger',
                    'UPDATE'
                ) AS can_update,
                has_table_privilege(
                    'oyoon_app',
                    'teaching.points_ledger',
                    'DELETE'
                ) AS can_delete,
                has_table_privilege(
                    'oyoon_app',
                    'teaching.points_ledger',
                    'TRUNCATE'
                ) AS can_truncate
        """)
    )

    privileges = result.mappings().one()

    assert privileges["can_select"] is True
    assert privileges["can_insert"] is True
    assert privileges["can_update"] is False
    assert privileges["can_delete"] is False
    assert privileges["can_truncate"] is False

@pytest.mark.asyncio
async def test_rating_permissions_and_unaccepted_answer(
    api_client, admin_conn, make_user
):
    from sqlalchemy import delete
    from app.models import StudentQuestion

    asker = await make_user(["student"])
    teacher = await make_user(["teacher"])
    other_student = await make_user(["student"])

    question_id = None

    try:
        await api_client.as_user(asker)
        response = await api_client.post(
            "/v1/teacher-questions",
            json={
                "subject_label": "Mathematics",
                "language_code": "en",
                "body": "Explain how to solve this equation step by step.",
            },
        )
        assert response.status_code == 201, response.text
        question_id = response.json()["id"]

        await api_client.as_user(teacher)
        response = await api_client.post(
            f"/v1/teacher/questions/{question_id}/answers",
            json={"body": "Here is a detailed explanation of the solution."},
        )
        assert response.status_code == 201, response.text
        answer_id = response.json()["id"]

        await api_client.as_user(other_student)
        response = await api_client.post(
            f"/v1/teacher-answers/{answer_id}/rating",
            json={"rating": 5},
        )
        assert response.status_code == 403, response.text

        await api_client.as_user(asker)
        response = await api_client.post(
            f"/v1/teacher-answers/{answer_id}/rating",
            json={"rating": 5},
        )
        assert response.status_code == 409, response.text

    finally:
        if question_id:
            await admin_conn.execute(
                delete(StudentQuestion).where(
                    StudentQuestion.id == question_id
                )
            )
            await admin_conn.commit()


@pytest.mark.asyncio
async def test_teacher_can_withdraw_and_resubmit_answer(
    api_client, admin_conn, make_user
):
    from sqlalchemy import delete
    from app.models import StudentQuestion

    asker = await make_user(["student"])
    teacher = await make_user(["teacher"])

    question_id = None

    try:
        await api_client.as_user(asker)
        response = await api_client.post(
            "/v1/teacher-questions",
            json={
                "subject_label": "Physics",
                "language_code": "en",
                "body": "Explain the relationship between force and acceleration.",
            },
        )
        assert response.status_code == 201, response.text
        question_id = response.json()["id"]

        await api_client.as_user(teacher)
        response = await api_client.post(
            f"/v1/teacher/questions/{question_id}/answers",
            json={"body": "Force equals mass multiplied by acceleration."},
        )
        assert response.status_code == 201, response.text
        answer_id = response.json()["id"]

        duplicate = await api_client.post(
            f"/v1/teacher/questions/{question_id}/answers",
            json={"body": "This is another answer to the same question."},
        )
        assert duplicate.status_code == 409, duplicate.text

        withdrawn = await api_client.post(
            f"/v1/teacher/answers/{answer_id}/withdraw"
        )
        assert withdrawn.status_code == 200, withdrawn.text

        resubmitted = await api_client.post(
            f"/v1/teacher/questions/{question_id}/answers",
            json={"body": "Here is my revised explanation of the topic."},
        )
        assert resubmitted.status_code == 201, resubmitted.text

    finally:
        if question_id:
            await admin_conn.execute(
                delete(StudentQuestion).where(
                    StudentQuestion.id == question_id
                )
            )
            await admin_conn.commit()


@pytest.mark.asyncio
async def test_closed_question_rejects_new_answers(
    api_client, admin_conn, make_user
):
    from sqlalchemy import delete
    from app.models import StudentQuestion

    asker = await make_user(["student"])
    teacher = await make_user(["teacher"])

    question_id = None

    try:
        await api_client.as_user(asker)
        response = await api_client.post(
            "/v1/teacher-questions",
            json={
                "subject_label": "Science",
                "language_code": "en",
                "body": "Why does water change its physical state?",
            },
        )
        assert response.status_code == 201, response.text
        question_id = response.json()["id"]

        closed = await api_client.post(
            f"/v1/teacher-questions/{question_id}/close"
        )
        assert closed.status_code == 200, closed.text

        await api_client.as_user(teacher)
        response = await api_client.post(
            f"/v1/teacher/questions/{question_id}/answers",
            json={
                "body": "Water changes state due to temperature changes."
            },
        )
        assert response.status_code == 409, response.text

    finally:
        if question_id:
            await admin_conn.execute(
                delete(StudentQuestion).where(
                    StudentQuestion.id == question_id
                )
            )
            await admin_conn.commit()


@pytest.mark.asyncio
async def test_points_balance_supports_negative_adjustments(
    api_client, make_user, admin_conn
):
    from sqlalchemy import delete
    from app.models.points_ledger import PointsLedger
    from uuid import uuid4

    teacher = await make_user(["teacher"])
    admin = await make_user(["admin"])

    suffix = uuid4().hex

    try:
        await api_client.as_user(admin)

        positive = await api_client.post(
            "/v1/admin/points/adjust",
            headers={"Idempotency-Key": f"balance-positive-{suffix}"},
            json={
                "user_id": str(teacher.id),
                "delta": 25,
                "reason": "Positive points adjustment",
            },
        )
        assert positive.status_code == 200, positive.text

        negative = await api_client.post(
            "/v1/admin/points/adjust",
            headers={"Idempotency-Key": f"balance-negative-{suffix}"},
            json={
                "user_id": str(teacher.id),
                "delta": -7,
                "reason": "Negative points adjustment",
            },
        )
        assert negative.status_code == 200, negative.text

        await api_client.as_user(teacher)
        response = await api_client.get("/v1/me/points")

        assert response.status_code == 200, response.text
        assert response.json()["balance"] == 18, response.json()

    finally:
        await admin_conn.execute(
            delete(PointsLedger).where(
                PointsLedger.user_id == teacher.id
            )
        )
        await admin_conn.commit()
@pytest.mark.asyncio
async def test_answer_rejects_non_https_video_url(
    api_client, admin_conn, make_user
):
    from sqlalchemy import delete
    from app.models import StudentQuestion

    asker = await make_user(["student"])
    teacher = await make_user(["teacher"])

    question_id = None

    try:
        await api_client.as_user(asker)
        response = await api_client.post(
            "/v1/teacher-questions",
            json={
                "subject_label": "Mathematics",
                "language_code": "en",
                "body": "Explain the basic principles of algebra.",
            },
        )
        assert response.status_code == 201, response.text
        question_id = response.json()["id"]

        await api_client.as_user(teacher)
        response = await api_client.post(
            f"/v1/teacher/questions/{question_id}/answers",
            json={
                "body": "Here is a complete explanation of algebra.",
                "external_video_url": "http://example.com/video",
            },
        )
        assert response.status_code == 422, response.text

    finally:
        if question_id:
            await admin_conn.execute(
                delete(StudentQuestion).where(
                    StudentQuestion.id == question_id
                )
            )
            await admin_conn.commit()