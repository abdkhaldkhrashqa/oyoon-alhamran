from uuid import UUID
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_consent import UserConsent


VALID_DOCUMENT_TYPES = {"terms", "privacy_policy"}
VALID_CONSENT_STATUSES = {"granted", "revoked"}


async def record_consent(
    db: AsyncSession,
    user_id: UUID,
    document_type: str,
    document_version: str,
    consent_status: str,
    source: str | None = None,
) -> UserConsent:
    if document_type not in VALID_DOCUMENT_TYPES:
        raise ValueError("Invalid document type.")

    if consent_status not in VALID_CONSENT_STATUSES:
        raise ValueError("Invalid consent status.")

    if not document_version or len(document_version) > 30:
        raise ValueError("Invalid document version.")
    if source is not None and len(source) > 50:
        raise ValueError("Invalid consent source.")

    record = UserConsent(
        user_id=user_id,
        document_type=document_type,
        document_version=document_version,
        consent_status=consent_status,
        source=source,
    )

    db.add(record)

    try:
        await db.commit()
        await db.refresh(record)
    except Exception:
        await db.rollback()
        raise

    return record


async def grant_consent(
    db: AsyncSession,
    user_id: UUID,
    document_type: str,
    document_version: str,
    source: str | None = None,
) -> UserConsent:
    return await record_consent(
        db=db,
        user_id=user_id,
        document_type=document_type,
        document_version=document_version,
        consent_status="granted",
        source=source,
    )


async def revoke_consent(
    db: AsyncSession,
    user_id: UUID,
    document_type: str,
    document_version: str,
    source: str | None = None,
) -> UserConsent:
    return await record_consent(
        db=db,
        user_id=user_id,
        document_type=document_type,
        document_version=document_version,
        consent_status="revoked",
        source=source,
    )


async def get_user_consents(
    db: AsyncSession,
    user_id: UUID,
) -> list[UserConsent]:
    result = await db.execute(
        select(UserConsent)
        .where(UserConsent.user_id == user_id)
        .order_by(UserConsent.occurred_at.desc())
    )

    return list(result.scalars().all())
