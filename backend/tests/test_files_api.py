import asyncio
import uuid
from datetime import datetime, timedelta, timezone

import pytest
import pytest_asyncio
from sqlalchemy import insert, select, text
from sqlalchemy.exc import IntegrityError

from sqlalchemy import update

from app.models.account_deletion_request import AccountDeletionRequest
from app.models.account_status_history import AccountStatusHistory
from app.models.user import User
from app.services.file_service import (
    process_due_account_deletions,
    purge_deleted_files,
)
from app.core.config import settings
from app.main import app
from app.models.private_file import PrivateFile, PrivateFileEvent
from app.services.file_service import purge_deleted_files
from app.services.file_storage import LocalFileStorage, StorageError, get_file_storage
from tests.helpers.privileges import assert_table_privileges


def pdf(label="one"):
    return f"%PDF-1.7\n{label}\n%%EOF\n".encode()


class FlakyStorage(LocalFileStorage):
    fail_publish = False
    fail_delete = False

    async def publish(self, staged, key):
        if self.fail_publish:
            raise StorageError("disk full")
        await super().publish(staged, key)

    async def delete(self, key):
        if self.fail_delete:
            raise StorageError("busy")
        await super().delete(key)


@pytest.fixture
def storage(tmp_path):
    instance = FlakyStorage(tmp_path)
    app.dependency_overrides[get_file_storage] = lambda: instance
    yield instance
    app.dependency_overrides.pop(get_file_storage, None)


@pytest_asyncio.fixture
async def files(api_client, make_user, storage):
    user = await make_user(["student"])
    await api_client.as_user(user)
    return api_client, user


async def upload(client, content=None, name="notes.pdf", **kwargs):
    return await client.post(
        "/v1/files",
        params={"filename": name},
        content=pdf() if content is None else content,
        **kwargs,
    )


def stored(storage, folder="objects"):
    return [p for p in (storage.root / folder).rglob("*") if p.is_file()]


async def rows(db_session, user):
    db_session.expire_all()
    result = await db_session.execute(
        select(PrivateFile).where(PrivateFile.owner_user_id == user.id)
    )
    return result.scalars().all()


def row_values(user, created_at=None, **overrides):
    token = uuid.uuid4().hex
    return {
        "id": uuid.uuid4(),
        "owner_user_id": user.id,
        "original_name": "seed.pdf",
        "content_type": "application/pdf",
        "size_bytes": 1,
        "sha256": token * 2,
        "storage_key": f"{token[:2]}/{token}",
        "created_at": created_at or datetime.now(timezone.utc),
        **overrides,
    }


async def seed(db_session, user, count, **kwargs):
    await db_session.execute(
        insert(PrivateFile), [row_values(user, **kwargs) for _ in range(count)]
    )
    await db_session.commit()


async def test_upload_and_download(files, storage, db_session):
    client, user = files

    response = await upload(client, name="ملخص الدرس.pdf")

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["content_type"] == "application/pdf"
    assert body["duplicate"] is False
    assert not {"storage_key", "path", "owner_user_id"} & body.keys()
    (row,) = await rows(db_session, user)
    (blob,) = stored(storage)
    assert blob.read_bytes() == pdf()
    assert row.storage_key.endswith(blob.name)
    assert stored(storage, "tmp") == []

    download = await client.get(f"/v1/files/{body['id']}/content")

    assert download.status_code == 200
    assert download.content == pdf()
    assert download.headers["content-disposition"].startswith("attachment;")
    assert "%D9%85" in download.headers["content-disposition"]
    assert download.headers["x-content-type-options"] == "nosniff"
    assert download.headers["cache-control"] == "private, no-store"
    actions = await db_session.execute(
        select(PrivateFileEvent.action).where(PrivateFileEvent.file_id == row.id)
    )
    assert sorted(actions.scalars()) == ["downloaded", "uploaded"]


async def test_client_name_and_mime_type_are_not_trusted(files, storage):
    client, _ = files

    disguised = await upload(
        client, b"MZ\x90\0\x03\0", "safe.pdf", headers={"Content-Type": "application/pdf"}
    )
    renamed = await upload(client, name="../../run.exe")

    assert disguised.status_code == 415
    assert disguised.json()["detail"]["code"] == "UNSUPPORTED_FILE_TYPE"
    assert renamed.json()["original_name"] == "run.exe.pdf"
    assert len(stored(storage)) == 1
    assert stored(storage, "tmp") == []


async def test_empty_file_is_rejected(files):
    client, _ = files

    response = await upload(client, b"")

    assert response.status_code == 400


@pytest.mark.parametrize("streamed", [False, True])
async def test_oversized_upload_is_rejected(
    files, storage, db_session, monkeypatch, streamed
):
    client, user = files
    monkeypatch.setattr(settings, "file_max_upload_bytes", 100)

    async def body():
        for _ in range(20):
            yield b"a" * 10

    response = await upload(client, body() if streamed else b"a" * 101)

    assert response.status_code == 413
    assert response.json()["detail"]["details"]["max_bytes"] == 100
    assert await rows(db_session, user) == []
    assert stored(storage) == [] and stored(storage, "tmp") == []


async def test_plan_size_limit_applies(files, admin_conn):
    client, _ = files
    statement = text(
        "UPDATE billing.plan_limits SET limit_value = :value "
        "WHERE limit_key = 'max_file_size_bytes' AND plan_id = "
        "(SELECT id FROM billing.plans WHERE code = 'free')"
    )
    try:
        await admin_conn.execute(statement, {"value": 10})
        await admin_conn.commit()
        response = await upload(client)
    finally:
        await admin_conn.execute(statement, {"value": 26214400})
        await admin_conn.commit()

    assert response.status_code == 413


async def test_duplicate_is_returned_and_not_counted(files, storage, db_session):
    client, user = files

    first = await upload(client)
    second = await upload(client, name="copy.pdf")

    assert (first.status_code, second.status_code) == (201, 200)
    assert second.json()["id"] == first.json()["id"]
    assert second.json()["duplicate"] is True
    assert len(await rows(db_session, user)) == 1
    assert len(stored(storage)) == 1


async def test_same_content_is_separate_for_another_user(files, make_user, storage):
    client, _ = files
    first = await upload(client)
    await client.as_user(await make_user(["student"]))

    second = await upload(client)

    assert second.status_code == 201
    assert second.json()["id"] != first.json()["id"]
    assert len(stored(storage)) == 2


async def test_monthly_limit(files, db_session, storage):
    client, user = files
    await seed(db_session, user, 20)

    response = await upload(client)

    assert response.status_code == 403
    assert response.json()["detail"]["code"] == "PLAN_LIMIT_EXCEEDED"
    assert response.json()["detail"]["details"]["used"] == 20
    assert stored(storage) == [] and stored(storage, "tmp") == []


async def test_previous_month_does_not_count(files, db_session):
    client, user = files
    last_month = datetime.now(timezone.utc).replace(day=1) - timedelta(days=1)
    await seed(db_session, user, 20, created_at=last_month)

    response = await upload(client)

    assert response.status_code == 201, response.text


async def test_deleting_does_not_restore_quota(files, db_session):
    client, user = files
    await seed(db_session, user, 19)
    first = await upload(client, pdf("a"))
    await client.delete(f"/v1/files/{first.json()['id']}")

    response = await upload(client, pdf("b"))

    assert response.status_code == 403


async def test_concurrent_uploads_cannot_exceed_limit(files, db_session, storage):
    client, user = files
    await seed(db_session, user, 19)

    responses = await asyncio.gather(*(upload(client, pdf(str(i))) for i in range(6)))

    assert sorted(r.status_code for r in responses) == [201, 403, 403, 403, 403, 403]
    assert len(await rows(db_session, user)) == 20
    assert len(stored(storage)) == 1
    assert stored(storage, "tmp") == []


async def test_concurrent_identical_uploads_create_one_file(files, db_session, storage):
    client, user = files

    responses = await asyncio.gather(*(upload(client) for _ in range(5)))

    assert sorted(r.status_code for r in responses) == [200, 200, 200, 200, 201]
    assert len(await rows(db_session, user)) == 1
    assert len(stored(storage)) == 1


async def test_other_users_cannot_see_download_or_delete(files, make_user, storage):
    client, owner = files
    file_id = (await upload(client)).json()["id"]
    await client.as_user(await make_user(["student"]))

    assert (await client.get(f"/v1/files/{file_id}")).status_code == 404
    assert (await client.get(f"/v1/files/{file_id}/content")).status_code == 404
    assert (await client.delete(f"/v1/files/{file_id}")).status_code == 404
    assert (await client.get("/v1/files")).json() == []
    assert len(stored(storage)) == 1


@pytest.mark.parametrize("role", ["student", "teacher", "admin"])
async def test_admin_routes_need_files_manage(files, make_user, role):
    client, owner = files
    file_id = (await upload(client)).json()["id"]
    await client.as_user(await make_user([role]))

    for method, url in (
        ("GET", f"/v1/admin/users/{owner.id}/files"),
        ("GET", f"/v1/admin/files/{file_id}/content"),
        ("DELETE", f"/v1/admin/files/{file_id}"),
    ):
        assert (await client.request(method, url)).status_code == 403


async def test_owner_role_access_is_audited(files, make_user, db_session, storage):
    client, user = files
    file_id = (await upload(client)).json()["id"]
    platform_owner = await make_user(["owner"])
    await client.as_user(platform_owner)

    listing = await client.get(f"/v1/admin/users/{user.id}/files")
    download = await client.get(f"/v1/admin/files/{file_id}/content")
    deleted = await client.delete(f"/v1/admin/files/{file_id}")

    assert [item["id"] for item in listing.json()] == [file_id]
    assert download.content == pdf()
    assert deleted.status_code == 204
    events = await db_session.execute(
        select(PrivateFileEvent.action).where(
            PrivateFileEvent.actor_user_id == platform_owner.id
        )
    )
    assert sorted(events.scalars()) == ["deleted", "downloaded"]


async def test_authentication_required(api_client, storage):
    file_id = uuid.uuid4()

    assert (await upload(api_client)).status_code == 401
    assert (await api_client.get(f"/v1/files/{file_id}/content")).status_code == 401
    assert (await api_client.delete(f"/v1/files/{file_id}")).status_code == 401
    assert stored(storage, "tmp") == []


async def test_delete_removes_content_and_access(files, storage, db_session):
    client, user = files
    file_id = (await upload(client)).json()["id"]

    response = await client.delete(f"/v1/files/{file_id}")

    assert response.status_code == 204
    assert stored(storage) == []
    (row,) = await rows(db_session, user)
    assert row.deleted_at and row.purged_at
    assert (await client.get(f"/v1/files/{file_id}/content")).status_code == 404
    assert (await client.delete(f"/v1/files/{file_id}")).status_code == 404
    assert (await upload(client)).status_code == 201


async def test_failed_removal_can_be_purged_later(files, storage, db_session):
    client, user = files
    file_id = (await upload(client)).json()["id"]
    storage.fail_delete = True

    response = await client.delete(f"/v1/files/{file_id}")

    assert response.status_code == 204
    (row,) = await rows(db_session, user)
    assert row.deleted_at and row.purged_at is None
    assert (await client.get(f"/v1/files/{file_id}/content")).status_code == 404

    storage.fail_delete = False
    assert await purge_deleted_files(db_session, storage) == (1, 0)
    assert stored(storage) == []


async def test_purge_retry_succeeds_when_database_commit_fails(
    files, storage, db_session, monkeypatch
):
    client, user = files
    file_id = (await upload(client)).json()["id"]

    from sqlalchemy.ext.asyncio import AsyncSession

    real_commit = AsyncSession.commit

    async def commit(session):
        if any(
            isinstance(record, PrivateFile) and record.purged_at is not None
            for record in session.dirty
        ):
            raise RuntimeError("purge commit failed")
        await real_commit(session)

    monkeypatch.setattr(AsyncSession, "commit", commit)

    with pytest.raises(RuntimeError, match="purge commit failed"):
        await client.delete(f"/v1/files/{file_id}")

    monkeypatch.undo()
    await db_session.rollback()

    assert stored(storage) == []

    (record,) = await rows(db_session, user)
    assert record.deleted_at is not None
    assert record.purged_at is None

    assert await purge_deleted_files(db_session, storage) == (1, 0)

    (record,) = await rows(db_session, user)
    assert record.purged_at is not None
    assert stored(storage) == []


async def test_publish_failure_leaves_nothing(files, storage, db_session):
    client, user = files
    storage.fail_publish = True

    response = await upload(client)

    assert response.status_code == 503
    assert response.json()["detail"]["code"] == "STORAGE_UNAVAILABLE"
    assert await rows(db_session, user) == []
    assert stored(storage) == [] and stored(storage, "tmp") == []


async def test_commit_failure_removes_stored_content(files, storage, db_session, monkeypatch):
    client, user = files
    original = storage.publish

    # Fail the database commit that directly follows a successful publish.
    from sqlalchemy.ext.asyncio import AsyncSession

    real_commit = AsyncSession.commit
    published = []

    async def publish(staged, key):
        await original(staged, key)
        published.append(key)

    async def commit(session):
        if published:
            raise RuntimeError("commit failed")
        await real_commit(session)

    monkeypatch.setattr(storage, "publish", publish)
    monkeypatch.setattr(AsyncSession, "commit", commit)

    with pytest.raises(RuntimeError, match="commit failed"):
        await upload(client)

    monkeypatch.undo()
    assert published
    assert stored(storage) == [] and stored(storage, "tmp") == []
    assert await rows(db_session, user) == []


async def test_missing_content_returns_503(files, storage):
    client, _ = files
    file_id = (await upload(client)).json()["id"]
    stored(storage)[0].unlink()

    response = await client.get(f"/v1/files/{file_id}/content")

    assert response.status_code == 503


async def test_usage_is_derived_from_records(files):
    client, _ = files
    kept = await upload(client, pdf("keep"))
    removed = await upload(client, pdf("remove"))
    await client.delete(f"/v1/files/{removed.json()['id']}")

    usage = (await client.get("/v1/files/usage")).json()

    assert usage["plan_code"] == "free"
    assert (usage["uploads_used"], usage["uploads_limit"]) == (2, 20)
    assert usage["period"] == "month"
    assert usage["stored_files"] == 1
    assert usage["stored_bytes"] == kept.json()["size_bytes"]
    assert usage["max_file_size_bytes"] == 26214400


@pytest.mark.parametrize(
    "overrides",
    [
        {"size_bytes": 0},
        {"sha256": "z" * 64},
        {"storage_key": "../../etc/passwd"},
        {"purged_at": datetime.now(timezone.utc)},
    ],
)
async def test_database_constraints(make_user, db_session, overrides):
    user = await make_user(["student"])

    with pytest.raises(IntegrityError):
        await db_session.execute(
            insert(PrivateFile).values(row_values(user, **overrides))
        )
    await db_session.rollback()


async def test_database_blocks_two_active_copies(make_user, db_session):
    user = await make_user(["student"])

    with pytest.raises(IntegrityError):
        await seed(db_session, user, 2, sha256="a" * 64)
    await db_session.rollback()


async def test_application_role_privileges(admin_conn):
    await assert_table_privileges(
        admin_conn, "oyoon_app", "files.private_files", {"SELECT", "INSERT", "UPDATE"}
    )
    await assert_table_privileges(
        admin_conn, "oyoon_app", "files.private_file_events", {"SELECT", "INSERT"}
    )


async def prepare_due_deletion(api_client, make_user, db_session):
    admin = await make_user(["admin"])
    applicant = await make_user(["student"])
    return admin, applicant


async def approve_due_deletion(api_client, admin, applicant, db_session):
    await api_client.as_user(applicant)

    create_response = await api_client.post(
        "/account/deletion-requests"
    )
    assert create_response.status_code == 201
    request_id = uuid.UUID(create_response.json()["id"])

    await api_client.as_user(admin)

    process_response = await api_client.post(
        f"/admin/account-deletion-requests/{request_id}/process",
        json={
            "reason_code": "deletion_approved",
            "details": "Approved for deletion testing",
        },
    )
    assert process_response.status_code == 200

    await db_session.execute(
        update(AccountDeletionRequest)
        .where(AccountDeletionRequest.id == request_id)
        .values(
            scheduled_for=datetime.now(timezone.utc) - timedelta(days=1)
        )
    )
    await db_session.commit()

    return request_id


@pytest.mark.asyncio
async def test_due_account_deletion_purges_only_owner_files(
    api_client,
    make_user,
    db_session,
    storage,
):
    admin, applicant = await prepare_due_deletion(
        api_client, make_user, db_session
    )
    other_user = await make_user(["student"])

    await api_client.as_user(applicant)
    applicant_upload = await upload(api_client, content=pdf("applicant"))
    assert applicant_upload.status_code == 201

    await api_client.as_user(other_user)
    other_upload = await upload(api_client, content=pdf("other"))
    assert other_upload.status_code == 201

    await approve_due_deletion(
        api_client, admin, applicant, db_session
    )

    completed, waiting = await process_due_account_deletions(
        db_session, storage
    )

    assert (completed, waiting) == (1, 0)

    db_session.expire_all()

    applicant_record = await db_session.get(
        PrivateFile, uuid.UUID(applicant_upload.json()["id"])
    )
    other_record = await db_session.get(
        PrivateFile, uuid.UUID(other_upload.json()["id"])
    )
    applicant_user = await db_session.get(User, applicant.id)

    request_result = await db_session.execute(
        select(AccountDeletionRequest).where(
            AccountDeletionRequest.user_id == applicant.id
        )
    )
    request = request_result.scalar_one()

    history_result = await db_session.execute(
        select(AccountStatusHistory).where(
            AccountStatusHistory.user_id == applicant.id,
            AccountStatusHistory.new_status == "deleted",
        )
    )

    assert applicant_user.account_status == "deleted"
    assert request.status == "completed"
    assert request.completed_at is not None
    assert applicant_record.deleted_at is not None
    assert applicant_record.purged_at is not None

    assert other_record.deleted_at is None
    assert other_record.purged_at is None
    assert len(stored(storage)) == 1

    assert history_result.scalar_one_or_none() is not None


@pytest.mark.asyncio
async def test_due_account_deletion_waits_and_retries_failed_file_purge(
    api_client,
    make_user,
    db_session,
    storage,
):
    admin, applicant = await prepare_due_deletion(
        api_client, make_user, db_session
    )

    await api_client.as_user(applicant)
    response = await upload(api_client, content=pdf("retry"))
    assert response.status_code == 201

    file_id = uuid.UUID(response.json()["id"])

    await approve_due_deletion(
        api_client, admin, applicant, db_session
    )

    storage.fail_delete = True

    completed, waiting = await process_due_account_deletions(
        db_session, storage
    )

    assert (completed, waiting) == (0, 1)

    db_session.expire_all()

    user = await db_session.get(User, applicant.id)
    record = await db_session.get(PrivateFile, file_id)

    request_result = await db_session.execute(
        select(AccountDeletionRequest).where(
            AccountDeletionRequest.user_id == applicant.id
        )
    )
    request = request_result.scalar_one()

    assert user.account_status == "pending_deletion"
    assert request.status == "processing"
    assert record.deleted_at is not None
    assert record.purged_at is None
    assert len(stored(storage)) == 1

    storage.fail_delete = False

    completed, waiting = await process_due_account_deletions(
        db_session, storage
    )

    assert (completed, waiting) == (1, 0)

    db_session.expire_all()

    user = await db_session.get(User, applicant.id)
    record = await db_session.get(PrivateFile, file_id)

    request_result = await db_session.execute(
        select(AccountDeletionRequest).where(
            AccountDeletionRequest.user_id == applicant.id
        )
    )
    request = request_result.scalar_one()

    assert user.account_status == "deleted"
    assert request.status == "completed"
    assert request.completed_at is not None
    assert record.purged_at is not None
    assert not stored(storage)