"""
Problem Candidate Repository

Purpose:
- Persist validated Problem candidate snapshots.
- Prevent duplicate snapshot registration.
- Retrieve candidates within a ServiceNow instance.
- Support pending review queries.
- Record review decisions atomically.
- Claim approved candidates for controlled execution.

This module does not:
- Authorize reviewers.
- Validate RCA conclusions.
- Call ServiceNow APIs.
- Commit database transactions.
"""

import hashlib
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import BigInteger, cast, func, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import (
    SERVICENOW_NUMBER_MAX_LENGTH,
    SERVICENOW_SYNC_ERROR_MAX_LENGTH,
)
from app.domain.problem.enums import ProblemExecutionStatus, ProblemReviewStatus
from app.infrastructure.database.models.problem_candidate import ProblemCandidate
from app.infrastructure.database.repositories.base import BaseRepository

# ============================================================
# Candidate Registration Result
# ============================================================


@dataclass(frozen=True)
class CandidateRegistrationResult:
    """Result of registering a Problem candidate."""

    candidate: ProblemCandidate
    created: bool


# ============================================================
# Problem Candidate Repository
# ============================================================


class ProblemCandidateRepository(BaseRepository[ProblemCandidate]):
    """Provide database operations for Problem candidates."""

    def __init__(
        self,
        db: AsyncSession,
    ) -> None:

        super().__init__(
            db=db,
            model=ProblemCandidate,
        )

    # ========================================================
    # Candidate Retrieval
    # ========================================================

    async def get_by_id(
        self,
        candidate_id: uuid.UUID,
        *,
        instance_url: str,
    ) -> ProblemCandidate | None:
        """Retrieve a candidate within its ServiceNow instance."""

        statement = select(ProblemCandidate).where(
            ProblemCandidate.id == candidate_id,
            ProblemCandidate.instance_url == instance_url,
        )

        result = await self._db.execute(statement)

        return result.scalar_one_or_none()

    async def get_by_snapshot_digest(
        self,
        *,
        instance_url: str,
        snapshot_digest: str,
    ) -> ProblemCandidate | None:
        """Retrieve an identical candidate snapshot."""

        statement = select(ProblemCandidate).where(
            ProblemCandidate.instance_url == instance_url,
            ProblemCandidate.snapshot_digest == snapshot_digest,
        )

        result = await self._db.execute(statement)

        return result.scalar_one_or_none()

    async def get_by_idempotency_key(
        self,
        *,
        instance_url: str,
        idempotency_key: uuid.UUID,
    ) -> ProblemCandidate | None:
        """Retrieve a candidate using its execution identifier."""

        statement = select(ProblemCandidate).where(
            ProblemCandidate.instance_url == instance_url,
            ProblemCandidate.idempotency_key == idempotency_key,
        )

        result = await self._db.execute(statement)

        return result.scalar_one_or_none()

    async def get_by_servicenow_sys_id(
        self,
        *,
        instance_url: str,
        servicenow_sys_id: str,
    ) -> ProblemCandidate | None:
        """Retrieve the candidate associated with a Problem."""

        statement = select(ProblemCandidate).where(
            ProblemCandidate.instance_url == instance_url,
            ProblemCandidate.servicenow_sys_id == servicenow_sys_id,
        )

        result = await self._db.execute(statement)

        return result.scalar_one_or_none()

    # ========================================================
    # Concurrency-Safe Candidate Registration
    # ========================================================

    async def register_snapshot(
        self,
        *,
        instance_url: str,
        submitted_by_id: uuid.UUID,
        snapshot: dict[str, Any],
        snapshot_digest: str,
        evidence_fingerprint: str,
        snapshot_schema_version: int = 1,
    ) -> CandidateRegistrationResult:
        """
        Register a server-validated candidate snapshot.

        Identical snapshots within the same instance reuse
        the existing database record.

        The caller must handle access authorization and
        commit the transaction.
        """

        statement = (
            insert(ProblemCandidate)
            .values(
                id=uuid.uuid4(),
                instance_url=instance_url,
                submitted_by_id=submitted_by_id,
                snapshot=snapshot,
                snapshot_digest=snapshot_digest,
                snapshot_schema_version=snapshot_schema_version,
                evidence_fingerprint=evidence_fingerprint,
                review_status=ProblemReviewStatus.PENDING,
                execution_status=(ProblemExecutionStatus.NOT_STARTED),
                idempotency_key=uuid.uuid4(),
                linked_incident_sys_ids=[],
                incident_link_errors={},
            )
            .on_conflict_do_nothing(
                constraint=("uq_problem_candidate_instance_snapshot"),
            )
            .returning(ProblemCandidate)
        )

        result = await self._db.execute(statement)

        created_candidate = result.scalar_one_or_none()

        if created_candidate is not None:

            return CandidateRegistrationResult(
                candidate=created_candidate,
                created=True,
            )

        # An identical snapshot already exists.
        # Retrieve it without creating another candidate.

        existing_candidate = await self.get_by_snapshot_digest(
            instance_url=instance_url,
            snapshot_digest=snapshot_digest,
        )

        if existing_candidate is None:
            raise RuntimeError(
                "Candidate registration conflicted, but "
                "the existing candidate could not be retrieved."
            )

        return CandidateRegistrationResult(
            candidate=existing_candidate,
            created=False,
        )

    # ========================================================
    # Pending Review Queue
    # ========================================================

    async def list_pending_review(
        self,
        *,
        instance_url: str,
        limit: int = 100,
        offset: int = 0,
    ) -> list[ProblemCandidate]:
        """Retrieve pending candidates using bounded pagination."""

        if (
            isinstance(limit, bool)
            or not isinstance(limit, int)
            or not 1 <= limit <= 100
        ):
            raise ValueError("Limit must be an integer between 1 and 100.")

        if isinstance(offset, bool) or not isinstance(offset, int) or offset < 0:
            raise ValueError("Offset must be a non-negative integer.")

        statement = (
            select(ProblemCandidate)
            .where(
                ProblemCandidate.instance_url == instance_url,
                ProblemCandidate.review_status == ProblemReviewStatus.PENDING,
            )
            .order_by(
                ProblemCandidate.created_at.asc(),
                ProblemCandidate.id.asc(),
            )
            .limit(limit)
            .offset(offset)
        )

        result = await self._db.execute(statement)

        return list(result.scalars().all())

    # ========================================================
    # Transactional Candidate Locking
    # ========================================================

    async def get_for_update(
        self,
        candidate_id: uuid.UUID,
        *,
        instance_url: str,
    ) -> ProblemCandidate | None:
        """
        Retrieve and lock a candidate row.

        The lock remains active until the caller commits
        or rolls back the transaction.
        """

        statement = (
            select(ProblemCandidate)
            .where(
                ProblemCandidate.id == candidate_id,
                ProblemCandidate.instance_url == instance_url,
            )
            .with_for_update()
            .execution_options(
                populate_existing=True,
            )
        )

        result = await self._db.execute(statement)

        return result.scalar_one_or_none()

    # ========================================================
    # Atomic Review Decision
    # ========================================================

    async def record_review(
        self,
        *,
        candidate_id: uuid.UUID,
        instance_url: str,
        reviewed_by_id: uuid.UUID,
        decision: ProblemReviewStatus,
        review_notes: str | None = None,
    ) -> ProblemCandidate | None:
        """
        Record one approval or rejection decision.

        Only a pending, unexecuted candidate can be reviewed.

        The reviewer must already have been authorized
        by the application service.
        """

        if not isinstance(decision, ProblemReviewStatus) or decision not in {
            ProblemReviewStatus.APPROVED,
            ProblemReviewStatus.REJECTED,
        }:
            raise ValueError("Review decision must be approved or rejected.")

        reviewed_at = datetime.now(timezone.utc)

        statement = (
            update(ProblemCandidate)
            .where(
                ProblemCandidate.id == candidate_id,
                ProblemCandidate.instance_url == instance_url,
                ProblemCandidate.review_status == ProblemReviewStatus.PENDING,
                ProblemCandidate.execution_status == ProblemExecutionStatus.NOT_STARTED,
            )
            .values(
                review_status=decision,
                reviewed_by_id=reviewed_by_id,
                reviewed_at=reviewed_at,
                review_notes=review_notes,
                updated_at=reviewed_at,
            )
            .returning(ProblemCandidate)
            .execution_options(
                populate_existing=True,
            )
        )

        result = await self._db.execute(statement)

        return result.scalar_one_or_none()

    # ========================================================
    # Stale Candidate Protection
    # ========================================================

    async def mark_stale(
        self,
        *,
        candidate_id: uuid.UUID,
        instance_url: str,
        reason: str,
    ) -> ProblemCandidate | None:
        """
        Invalidate a candidate whose supporting evidence changed.

        Candidates already undergoing remote execution
        must not be invalidated through this operation.
        """

        statement = (
            update(ProblemCandidate)
            .where(
                ProblemCandidate.id == candidate_id,
                ProblemCandidate.instance_url == instance_url,
                ProblemCandidate.review_status.in_(
                    [
                        ProblemReviewStatus.PENDING,
                        ProblemReviewStatus.APPROVED,
                    ]
                ),
                ProblemCandidate.execution_status == ProblemExecutionStatus.NOT_STARTED,
            )
            .values(
                review_status=ProblemReviewStatus.STALE,
                execution_status=ProblemExecutionStatus.BLOCKED,
                execution_error=reason,
                updated_at=datetime.now(timezone.utc),
            )
            .returning(ProblemCandidate)
            .execution_options(
                populate_existing=True,
            )
        )

        result = await self._db.execute(statement)

        return result.scalar_one_or_none()

    # ========================================================
    # Atomic Execution Claim
    # ========================================================

    async def claim_for_execution(
        self,
        *,
        candidate_id: uuid.UUID,
        instance_url: str,
    ) -> ProblemCandidate | None:
        """
        Atomically claim an approved candidate for execution.

        Only an approved candidate whose execution has not
        started can be claimed.

        The caller must commit the claim before performing
        a remote ServiceNow write operation.
        """

        started_at = datetime.now(timezone.utc)

        statement = (
            update(ProblemCandidate)
            .where(
                ProblemCandidate.id == candidate_id,
                ProblemCandidate.instance_url == instance_url,
                ProblemCandidate.review_status == ProblemReviewStatus.APPROVED,
                ProblemCandidate.execution_status == ProblemExecutionStatus.NOT_STARTED,
            )
            .values(
                execution_status=(ProblemExecutionStatus.CREATING),
                execution_started_at=started_at,
                execution_error=None,
                updated_at=started_at,
            )
            .returning(ProblemCandidate)
            .execution_options(
                populate_existing=True,
            )
        )

        result = await self._db.execute(statement)

        return result.scalar_one_or_none()

        # ========================================================

    # Instance-Level Execution Lock
    # ========================================================

    async def try_acquire_execution_lock(
        self,
        *,
        instance_url: str,
    ) -> bool:
        """
        Acquire a non-blocking PostgreSQL transaction-level
        advisory lock for the configured ServiceNow instance.

        The caller must commit or roll back the transaction
        to release the lock.
        """

        lock_namespace = f"problem_execution:{instance_url}"

        digest = hashlib.sha256(lock_namespace.encode("utf-8")).digest()

        lock_key = int.from_bytes(
            digest[:8],
            byteorder="big",
            signed=True,
        )

        statement = select(func.pg_try_advisory_xact_lock(cast(lock_key, BigInteger)))

        result = await self._db.execute(statement)

        return result.scalar_one() is True

    # ========================================================
    # Unresolved Creation Protection
    # ========================================================

    async def has_unresolved_creation(
        self,
        *,
        instance_url: str,
    ) -> bool:
        """
        Check whether the instance has an active or uncertain
        Problem creation that must be resolved before another
        Problem creation can begin.
        """

        statement = (
            select(ProblemCandidate.id)
            .where(
                ProblemCandidate.instance_url == instance_url,
                ProblemCandidate.execution_status.in_(
                    [
                        ProblemExecutionStatus.CREATING,
                        ProblemExecutionStatus.RECONCILIATION_REQUIRED,
                    ]
                ),
            )
            .limit(1)
        )

        result = await self._db.execute(statement)

        return result.scalar_one_or_none() is not None

    # ========================================================
    # Record Verified ServiceNow Problem Creation
    # ========================================================

    async def record_created_problem(
        self,
        *,
        candidate_id: uuid.UUID,
        instance_url: str,
        servicenow_sys_id: str,
        servicenow_number: str,
    ) -> ProblemCandidate | None:
        """
        Record a verified native ServiceNow Problem.

        This operation is permitted only for an approved
        candidate undergoing creation or reconciliation.

        The caller must commit the transaction.
        """

        if (
            not isinstance(servicenow_sys_id, str)
            or re.fullmatch(
                r"[0-9a-f]{32}",
                servicenow_sys_id,
            )
            is None
        ):
            raise ValueError("Invalid ServiceNow Problem identifier.")

        if (
            not isinstance(servicenow_number, str)
            or not servicenow_number.strip()
            or len(servicenow_number) > SERVICENOW_NUMBER_MAX_LENGTH
        ):
            raise ValueError("Invalid ServiceNow Problem number.")

        statement = (
            update(ProblemCandidate)
            .where(
                ProblemCandidate.id == candidate_id,
                ProblemCandidate.instance_url == instance_url,
                ProblemCandidate.review_status == ProblemReviewStatus.APPROVED,
                ProblemCandidate.execution_status.in_(
                    [
                        ProblemExecutionStatus.CREATING,
                        ProblemExecutionStatus.RECONCILIATION_REQUIRED,
                    ]
                ),
                ProblemCandidate.servicenow_sys_id.is_(None),
                ProblemCandidate.servicenow_number.is_(None),
            )
            .values(
                servicenow_sys_id=servicenow_sys_id,
                servicenow_number=servicenow_number.strip(),
                execution_status=ProblemExecutionStatus.CREATED,
                execution_error=None,
                updated_at=datetime.now(timezone.utc),
            )
            .returning(ProblemCandidate)
            .execution_options(
                populate_existing=True,
            )
        )

        result = await self._db.execute(statement)

        return result.scalar_one_or_none()

    # ========================================================
    # Mark Uncertain Problem Creation
    # ========================================================

    async def mark_creation_reconciliation_required(
        self,
        *,
        candidate_id: uuid.UUID,
        instance_url: str,
        reason: str,
    ) -> ProblemCandidate | None:
        """
        Preserve an uncertain remote creation outcome.

        An uncertain creation must not automatically trigger
        another ServiceNow POST request.

        The caller must commit the transaction.
        """

        if (
            not isinstance(reason, str)
            or not reason.strip()
            or len(reason.strip()) > SERVICENOW_SYNC_ERROR_MAX_LENGTH
        ):
            raise ValueError("Invalid execution reconciliation reason.")

        statement = (
            update(ProblemCandidate)
            .where(
                ProblemCandidate.id == candidate_id,
                ProblemCandidate.instance_url == instance_url,
                ProblemCandidate.review_status == ProblemReviewStatus.APPROVED,
                ProblemCandidate.execution_status == ProblemExecutionStatus.CREATING,
                ProblemCandidate.servicenow_sys_id.is_(None),
            )
            .values(
                execution_status=(ProblemExecutionStatus.RECONCILIATION_REQUIRED),
                execution_error=reason.strip(),
                updated_at=datetime.now(timezone.utc),
            )
            .returning(ProblemCandidate)
            .execution_options(
                populate_existing=True,
            )
        )

        result = await self._db.execute(statement)

        return result.scalar_one_or_none()
