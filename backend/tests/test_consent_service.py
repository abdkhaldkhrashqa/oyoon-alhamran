import pytest

from app.services.consent_service import (
    grant_consent,
    revoke_consent,
    get_user_consents,
    record_consent,
)


@pytest.mark.asyncio
async def test_grant_consent(db_session, make_user):
    user = await make_user()

    record = await grant_consent(
        db_session,
        user.id,
        "terms",
        "1.0",
        source="signup",
    )

    assert record.user_id == user.id
    assert record.document_type == "terms"
    assert record.document_version == "1.0"
    assert record.consent_status == "granted"
    assert record.source == "signup"


@pytest.mark.asyncio
async def test_revoke_consent(db_session, make_user):
    user = await make_user()

    record = await revoke_consent(
        db_session,
        user.id,
        "privacy_policy",
        "1.0",
    )

    assert record.consent_status == "revoked"
    assert record.document_type == "privacy_policy"


@pytest.mark.asyncio
async def test_consent_history_is_preserved(db_session, make_user):
    user = await make_user()

    await grant_consent(
        db_session, user.id, "terms", "1.0"
    )

    await revoke_consent(
        db_session, user.id, "terms", "1.0"
    )

    records = await get_user_consents(db_session, user.id)

    assert len(records) == 2
    assert {record.consent_status for record in records} == {
        "granted",
        "revoked",
    }


@pytest.mark.asyncio
async def test_invalid_document_type_is_rejected(db_session, make_user):
    user = await make_user()

    with pytest.raises(ValueError):
        await grant_consent(
            db_session, user.id, "cookies", "1.0"
        )


@pytest.mark.asyncio
async def test_invalid_consent_status_is_rejected(db_session, make_user):
    user = await make_user()

    with pytest.raises(ValueError):
        await record_consent(
            db_session,
            user.id,
            "terms",
            "1.0",
            "pending",
        )


@pytest.mark.asyncio
async def test_invalid_document_version_is_rejected(db_session, make_user):
    user = await make_user()

    with pytest.raises(ValueError):
        await grant_consent(
            db_session, user.id, "terms", ""
        )
@pytest.mark.asyncio
async def test_document_version_max_length_is_enforced(
    db_session,
    make_user,
):
    user = await make_user()

    with pytest.raises(ValueError, match="Invalid document version"):
        await grant_consent(
            db_session,
            user.id,
            "terms",
            "v" * 31,
        )


@pytest.mark.asyncio
async def test_source_max_length_is_enforced(
    db_session,
    make_user,
):
    user = await make_user()

    with pytest.raises(ValueError, match="Invalid consent source"):
        await grant_consent(
            db_session,
            user.id,
            "terms",
            "1.0",
            source="s" * 51,
        )
