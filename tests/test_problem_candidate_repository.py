"""
Problem Candidate Repository Integration Tests

Purpose:
- Verify candidate persistence using PostgreSQL.
- Verify duplicate snapshot protection.
- Enforce ServiceNow instance isolation.
- Validate atomic review and execution transitions.
- Prevent stale candidates from being executed.

These tests do not call ServiceNow or AI providers.
"""

import hashlib
import json
import uuid
from typing import Any

import pytest
import pytest_asyncio
from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.domain.problem.enums import ProblemExecutionStatus, ProblemReviewStatus
from app.infrastructure.database.models.problem_candidate import ProblemCandidate
from app.infrastructure.database.models.user import User
from app.infrastructure.database.repositories.problem_candidate import (
    CandidateRegistrationResult,
    ProblemCandidateRepository,
)
from app.infrastructure.database.repositories.user import UserRepository

pytestmark = pytest.mark.asyncio


# ============================================================
# Fixtures
# ============================================================


@pytest_asyncio.fixture
async def actors(
    db: AsyncSession,
) -> tuple[uuid.UUID, uuid.UUID]:

    repository = UserRepository(db)

    users: list[User] = []

    for role in ("submitter", "reviewer"):

        suffix = uuid.uuid4().hex[:16]

        user = User(
            username=f"{role}_{suffix}",
            full_name=f"Test {role}",
            email=f"{role}_{suffix}@example.com",
            password_hash="test_password_hash",
            is_servicenow_user=False,
        )

        users.append(await repository.create(user))

    return users[0].id, users[1].id


@pytest.fixture
def instance_url() -> str:

    return f"https://{uuid.uuid4().hex}.example.com"


@pytest.fixture
def repository(
    db: AsyncSession,
) -> ProblemCandidateRepository:

    return ProblemCandidateRepository(db)


# ============================================================
# Helpers
# ============================================================


async def register_candidate(
    repository: ProblemCandidateRepository,
    instance_url: str,
    submitted_by_id: uuid.UUID,
    variant: str = "default",
) -> CandidateRegistrationResult:
    """Register a synthetic candidate for repository testing."""

    evidence_fingerprint = hashlib.sha256(b"synthetic-incident-evidence").hexdigest()

    snapshot: dict[str, Any] = {
        "short_description": (f"Database authentication failure: {variant}"),
        "description": "Recurring database failures.",
        "category": "database",
        "business_service": None,
        "configuration_item": "a" * 32,
        "root_cause": "Expired database credentials",
        "cause_notes": "Credential rotation resolved the incidents.",
        "workaround": None,
        "fix_recommendation": "Automate credential rotation.",
        "confidence": 0.95,
        "minimum_incidents": 5,
        "supporting_incident_sys_ids": [f"{i:032x}" for i in range(1, 6)],
        "evidence_fingerprint": evidence_fingerprint,
    }

    snapshot_digest = hashlib.sha256(
        json.dumps(
            snapshot,
            sort_keys=True,
            separators=(",", ":"),
        ).encode("utf-8")
    ).hexdigest()

    return await repository.register_snapshot(
        instance_url=instance_url,
        submitted_by_id=submitted_by_id,
        snapshot=snapshot,
        snapshot_digest=snapshot_digest,
        evidence_fingerprint=evidence_fingerprint,
    )


# ============================================================
# Candidate Registration
# ============================================================


async def test_register_candidate(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    candidate = result.candidate

    assert result.created is True
    assert candidate.id is not None
    assert candidate.instance_url == instance_url
    assert candidate.submitted_by_id == actors[0]

    assert candidate.review_status == ProblemReviewStatus.PENDING

    assert candidate.execution_status == ProblemExecutionStatus.NOT_STARTED

    assert isinstance(candidate.idempotency_key, uuid.UUID)
    assert candidate.servicenow_sys_id is None
    assert candidate.linked_incident_sys_ids == []
    assert candidate.incident_link_errors == {}


async def test_duplicate_snapshot_registration(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    first = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    second = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    assert first.created is True
    assert second.created is False

    assert first.candidate.id == second.candidate.id

    assert first.candidate.idempotency_key == second.candidate.idempotency_key


async def test_distinct_snapshots_create_distinct_records(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    first = await register_candidate(
        repository,
        instance_url,
        actors[0],
        variant="first",
    )

    second = await register_candidate(
        repository,
        instance_url,
        actors[0],
        variant="second",
    )

    assert first.created
    assert second.created
    assert first.candidate.id != second.candidate.id

    assert first.candidate.idempotency_key != second.candidate.idempotency_key


# ============================================================
# Instance Isolation and Retrieval
# ============================================================


async def test_identical_snapshots_on_different_instances(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    first = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    second = await register_candidate(
        repository,
        f"https://{uuid.uuid4().hex}.example.com",
        actors[0],
    )

    assert first.created
    assert second.created
    assert first.candidate.id != second.candidate.id

    assert first.candidate.snapshot_digest == second.candidate.snapshot_digest


async def test_get_candidate_by_id(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    found = await repository.get_by_id(
        result.candidate.id,
        instance_url=instance_url,
    )

    assert found is not None
    assert found.id == result.candidate.id


async def test_wrong_instance_cannot_retrieve_candidate(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    found = await repository.get_by_id(
        result.candidate.id,
        instance_url="https://another.example.com",
    )

    assert found is None


async def test_get_by_snapshot_digest(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    found = await repository.get_by_snapshot_digest(
        instance_url=instance_url,
        snapshot_digest=result.candidate.snapshot_digest,
    )

    assert found is not None
    assert found.id == result.candidate.id

    assert (
        await repository.get_by_snapshot_digest(
            instance_url="https://another.example.com",
            snapshot_digest=result.candidate.snapshot_digest,
        )
        is None
    )


async def test_get_by_idempotency_key(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    found = await repository.get_by_idempotency_key(
        instance_url=instance_url,
        idempotency_key=result.candidate.idempotency_key,
    )

    assert found is not None
    assert found.id == result.candidate.id

    assert (
        await repository.get_by_idempotency_key(
            instance_url="https://another.example.com",
            idempotency_key=result.candidate.idempotency_key,
        )
        is None
    )


async def test_get_for_update(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    locked = await repository.get_for_update(
        result.candidate.id,
        instance_url=instance_url,
    )

    assert locked is not None
    assert locked.id == result.candidate.id

    assert (
        await repository.get_for_update(
            result.candidate.id,
            instance_url="https://another.example.com",
        )
        is None
    )


# ============================================================
# Review Queue
# ============================================================


async def test_pending_review_queue(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    first = await register_candidate(
        repository,
        instance_url,
        actors[0],
        variant="first",
    )

    second = await register_candidate(
        repository,
        instance_url,
        actors[0],
        variant="second",
    )

    await repository.record_review(
        candidate_id=first.candidate.id,
        instance_url=instance_url,
        reviewed_by_id=actors[1],
        decision=ProblemReviewStatus.APPROVED,
    )

    pending = await repository.list_pending_review(
        instance_url=instance_url,
    )

    assert len(pending) == 1
    assert pending[0].id == second.candidate.id


async def test_pending_review_pagination(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    for variant in ("first", "second", "third"):

        await register_candidate(
            repository,
            instance_url,
            actors[0],
            variant=variant,
        )

    first_page = await repository.list_pending_review(
        instance_url=instance_url,
        limit=2,
        offset=0,
    )

    second_page = await repository.list_pending_review(
        instance_url=instance_url,
        limit=2,
        offset=2,
    )

    assert len(first_page) == 2
    assert len(second_page) == 1

    assert {candidate.id for candidate in first_page}.isdisjoint(
        {candidate.id for candidate in second_page}
    )


@pytest.mark.parametrize(
    "limit,offset",
    [
        (0, 0),
        (101, 0),
        (True, 0),
        (10, -1),
        (10, True),
    ],
)
async def test_invalid_pagination(
    repository: ProblemCandidateRepository,
    instance_url: str,
    limit: int,
    offset: int,
) -> None:

    with pytest.raises(ValueError):

        await repository.list_pending_review(
            instance_url=instance_url,
            limit=limit,
            offset=offset,
        )


# ============================================================
# Atomic Review Decisions
# ============================================================


@pytest.mark.parametrize(
    "decision",
    [
        ProblemReviewStatus.APPROVED,
        ProblemReviewStatus.REJECTED,
    ],
)
async def test_record_review(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
    decision: ProblemReviewStatus,
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    reviewed = await repository.record_review(
        candidate_id=result.candidate.id,
        instance_url=instance_url,
        reviewed_by_id=actors[1],
        decision=decision,
        review_notes="Reviewed supporting evidence.",
    )

    assert reviewed is not None
    assert reviewed.review_status == decision
    assert reviewed.reviewed_by_id == actors[1]
    assert reviewed.reviewed_at is not None

    assert reviewed.review_notes == "Reviewed supporting evidence."


async def test_review_cannot_be_overwritten(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    first = await repository.record_review(
        candidate_id=result.candidate.id,
        instance_url=instance_url,
        reviewed_by_id=actors[1],
        decision=ProblemReviewStatus.APPROVED,
    )

    second = await repository.record_review(
        candidate_id=result.candidate.id,
        instance_url=instance_url,
        reviewed_by_id=actors[1],
        decision=ProblemReviewStatus.REJECTED,
    )

    assert first is not None
    assert second is None
    assert first.review_status == ProblemReviewStatus.APPROVED


async def test_invalid_review_decision(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    with pytest.raises(ValueError):

        await repository.record_review(
            candidate_id=result.candidate.id,
            instance_url=instance_url,
            reviewed_by_id=actors[1],
            decision=ProblemReviewStatus.PENDING,
        )


async def test_wrong_instance_cannot_review(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    reviewed = await repository.record_review(
        candidate_id=result.candidate.id,
        instance_url="https://another.example.com",
        reviewed_by_id=actors[1],
        decision=ProblemReviewStatus.APPROVED,
    )

    assert reviewed is None


# ============================================================
# Stale Candidate Protection
# ============================================================


@pytest.mark.parametrize(
    "already_approved",
    [False, True],
)
async def test_mark_candidate_stale(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
    already_approved: bool,
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    if already_approved:

        await repository.record_review(
            candidate_id=result.candidate.id,
            instance_url=instance_url,
            reviewed_by_id=actors[1],
            decision=ProblemReviewStatus.APPROVED,
        )

    stale = await repository.mark_stale(
        candidate_id=result.candidate.id,
        instance_url=instance_url,
        reason="Supporting incident evidence changed.",
    )

    assert stale is not None
    assert stale.review_status == ProblemReviewStatus.STALE
    assert stale.execution_status == ProblemExecutionStatus.BLOCKED

    if already_approved:
        assert stale.reviewed_by_id == actors[1]
        assert stale.reviewed_at is not None

    assert (
        await repository.claim_for_execution(
            candidate_id=result.candidate.id,
            instance_url=instance_url,
        )
        is None
    )


# ============================================================
# Execution Claim Protection
# ============================================================


@pytest.mark.parametrize(
    "review_status",
    [
        ProblemReviewStatus.PENDING,
        ProblemReviewStatus.REJECTED,
    ],
)
async def test_unapproved_candidate_cannot_be_claimed(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
    review_status: ProblemReviewStatus,
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    if review_status == ProblemReviewStatus.REJECTED:

        await repository.record_review(
            candidate_id=result.candidate.id,
            instance_url=instance_url,
            reviewed_by_id=actors[1],
            decision=ProblemReviewStatus.REJECTED,
        )

    claimed = await repository.claim_for_execution(
        candidate_id=result.candidate.id,
        instance_url=instance_url,
    )

    assert claimed is None


async def test_approved_candidate_can_only_be_claimed_once(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    await repository.record_review(
        candidate_id=result.candidate.id,
        instance_url=instance_url,
        reviewed_by_id=actors[1],
        decision=ProblemReviewStatus.APPROVED,
    )

    first = await repository.claim_for_execution(
        candidate_id=result.candidate.id,
        instance_url=instance_url,
    )

    second = await repository.claim_for_execution(
        candidate_id=result.candidate.id,
        instance_url=instance_url,
    )

    assert first is not None
    assert first.execution_status == ProblemExecutionStatus.CREATING
    assert first.execution_started_at is not None

    assert second is None


async def test_executing_candidate_cannot_be_marked_stale(
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    await repository.record_review(
        candidate_id=result.candidate.id,
        instance_url=instance_url,
        reviewed_by_id=actors[1],
        decision=ProblemReviewStatus.APPROVED,
    )

    await repository.claim_for_execution(
        candidate_id=result.candidate.id,
        instance_url=instance_url,
    )

    stale = await repository.mark_stale(
        candidate_id=result.candidate.id,
        instance_url=instance_url,
        reason="Evidence changed.",
    )

    assert stale is None


# ============================================================
# Database Constraint Protection
# ============================================================


async def test_database_rejects_unapproved_execution(
    db: AsyncSession,
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    candidate_id = result.candidate.id

    with pytest.raises(IntegrityError):

        async with db.begin_nested():

            await db.execute(
                update(ProblemCandidate)
                .where(ProblemCandidate.id == candidate_id)
                .values(execution_status=(ProblemExecutionStatus.CREATING))
            )


async def test_database_rejects_approval_without_reviewer(
    db: AsyncSession,
    repository: ProblemCandidateRepository,
    instance_url: str,
    actors: tuple[uuid.UUID, uuid.UUID],
) -> None:

    result = await register_candidate(
        repository,
        instance_url,
        actors[0],
    )

    candidate_id = result.candidate.id

    with pytest.raises(IntegrityError):

        async with db.begin_nested():

            await db.execute(
                update(ProblemCandidate)
                .where(ProblemCandidate.id == candidate_id)
                .values(review_status=ProblemReviewStatus.APPROVED)
            )
