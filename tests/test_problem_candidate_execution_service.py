"""
Problem Candidate Execution Service Tests

Purpose:
- Validate approved-candidate execution.
- Verify authorization and snapshot integrity.
- Prevent stale and duplicate Problem creation.
- Verify committed execution claims.
- Handle uncertain remote creation outcomes.
- Verify read-only reconciliation.

No live ServiceNow records are modified.
"""

from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, create_autospec, patch
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.problem.access_policy import (
    ProblemAccessDeniedError,
    ProblemAccessPolicy,
)
from app.application.problem.candidate_approval_service import (
    ProblemCandidateConflictError,
    ProblemCandidateIntegrityError,
    ProblemCandidateNotFoundError,
)
from app.application.problem.creation_contract import (
    ProblemCreationContract,
    ProblemCreationSnapshot,
)
from app.application.problem.duplicate_detector import (
    DuplicateDecision,
    DuplicateDetectionResult,
    ProblemDuplicateDetector,
)
from app.application.problem.duplicate_review import (
    DuplicateReviewEvidence,
    DuplicateReviewMatch,
    build_existing_problems_fingerprint,
)
from app.application.problem.execution_service import ProblemCandidateExecutionService
from app.application.problem.snapshot_codec import ProblemSnapshotCodec
from app.domain.problem.enums import ProblemExecutionStatus, ProblemReviewStatus
from app.infrastructure.database.models.problem_candidate import ProblemCandidate
from app.infrastructure.database.repositories.problem_candidate import (
    ProblemCandidateRepository,
)
from app.infrastructure.servicenow.problem_service import ServiceNowProblemService
from app.infrastructure.servicenow.problem_write_service import (
    ProblemCreationUncertainError,
    ServiceNowProblemReference,
    ServiceNowProblemWriteService,
)

# ============================================================
# Test Constants
# ============================================================


INSTANCE_URL = "https://example.service-now.com"

PROBLEM_SYS_ID = "a" * 32

PROBLEM_NUMBER = "PRB0010001"


# ============================================================
# Test Fixture
# ============================================================


@pytest.fixture
def context():

    candidate_id = uuid4()
    submitter_id = uuid4()
    reviewer_id = uuid4()
    idempotency_key = uuid4()

    incidents = [
        {
            "sys_id": f"{index:032x}",
            "number": f"INC{index:07d}",
            "short_description": "Inventory synchronization failed",
            "description": "Stale DNS cache retained the retired endpoint.",
            "close_notes": "Cleared stale DNS cache and restored synchronization.",
            "state": "6",
            "problem_id": "",
            "u_created_from": "fastapi_ai_platform",
        }
        for index in range(1, 6)
    ]

    existing_problems = [
        {
            "sys_id": "b" * 32,
            "number": "PRB0010002",
            "short_description": "Printer paper jam",
            "description": "Mechanical printer failure.",
            "cause_notes": "",
            "state": "103",
        }
    ]

    duplicate_review = DuplicateReviewEvidence(
        existing_problems_fingerprint=(
            build_existing_problems_fingerprint(
                existing_problems,
            )
        ),
        comparisons=(
            DuplicateReviewMatch(
                problem_sys_id="b" * 32,
                number="PRB0010002",
                state="103",
                short_description="Printer paper jam",
                description="Mechanical printer failure.",
                cause_notes="",
                reasons=("Insufficient comparable causal evidence.",),
            ),
        ),
    )

    snapshot = ProblemCreationSnapshot(
        short_description="Inventory synchronization failed",
        description="Recurring incident pattern from five incidents.",
        root_cause="Stale DNS cache retained the retired endpoint.",
        cause_notes="All five incidents document stale DNS records.",
        workaround="Clear stale DNS cache.",
        fix_recommendation="Invalidate DNS caches during migration.",
        confidence=0.95,
        supporting_incident_sys_ids=tuple(incident["sys_id"] for incident in incidents),
        minimum_incidents=5,
        evidence_fingerprint=(
            ProblemCreationContract.build_evidence_fingerprint(
                incidents,
            )
        ),
        duplicate_review=duplicate_review,
    )

    db = AsyncMock(spec=AsyncSession)

    repository = create_autospec(
        ProblemCandidateRepository,
        instance=True,
    )

    policy = create_autospec(
        ProblemAccessPolicy,
        instance=True,
    )

    policy.instance_url = INSTANCE_URL

    read_service = Mock(
        spec=ServiceNowProblemService,
    )

    read_service.get_supporting_incidents.return_value = incidents

    read_service.get_existing_problems_for_execution.return_value = existing_problems

    write_service = Mock(
        spec=ServiceNowProblemWriteService,
    )

    write_service.build_payload.side_effect = (
        ServiceNowProblemWriteService.build_payload
    )

    reference = ServiceNowProblemReference(
        sys_id=PROBLEM_SYS_ID,
        number=PROBLEM_NUMBER,
        correlation_id=str(idempotency_key),
    )

    write_service.create_problem.return_value = reference

    write_service.reconcile_problem.return_value = reference

    duplicate_detector = Mock(
        spec=ProblemDuplicateDetector,
    )

    duplicate_detector.detect_duplicate.return_value = DuplicateDetectionResult(
        decision=DuplicateDecision.DISTINCT,
        semantic_status="completed",
        reasons=["No duplicate detected."],
    )

    repository.try_acquire_execution_lock.return_value = True

    repository.has_unresolved_creation.return_value = False

    def make_candidate(
        current_snapshot,
        *,
        execution_status=ProblemExecutionStatus.NOT_STARTED,
        review_status=ProblemReviewStatus.APPROVED,
        created=False,
        execution_error=None,
    ):

        serialized = ProblemSnapshotCodec.serialize(
            current_snapshot,
        )

        return ProblemCandidate(
            id=candidate_id,
            instance_url=INSTANCE_URL,
            submitted_by_id=submitter_id,
            snapshot=serialized.snapshot,
            snapshot_digest=serialized.snapshot_digest,
            snapshot_schema_version=(serialized.snapshot_schema_version),
            evidence_fingerprint=(serialized.evidence_fingerprint),
            reviewed_by_id=reviewer_id,
            reviewed_at=datetime.now(timezone.utc),
            review_notes="Reviewed candidate evidence.",
            review_status=review_status,
            execution_status=execution_status,
            execution_error=execution_error,
            idempotency_key=idempotency_key,
            servicenow_sys_id=(PROBLEM_SYS_ID if created else None),
            servicenow_number=(PROBLEM_NUMBER if created else None),
            linked_incident_sys_ids=[],
            incident_link_errors={},
        )

    with (
        patch(
            "app.application.problem.execution_service" ".ProblemCandidateRepository",
            return_value=repository,
        ),
        patch(
            "app.application.problem.execution_service" ".ProblemAccessPolicy",
            return_value=policy,
        ),
    ):

        service = ProblemCandidateExecutionService(
            db=db,
            servicenow_service=read_service,
            write_service=write_service,
            duplicate_detector=duplicate_detector,
        )

    ctx = SimpleNamespace(
        service=service,
        db=db,
        repository=repository,
        policy=policy,
        read_service=read_service,
        write_service=write_service,
        duplicate_detector=duplicate_detector,
        incidents=incidents,
        existing_problems=existing_problems,
        reference=reference,
        candidate_id=candidate_id,
        reviewer_id=reviewer_id,
        idempotency_key=idempotency_key,
        make_candidate=make_candidate,
    )

    def configure(current_snapshot):

        ctx.snapshot = current_snapshot

        ctx.candidate = make_candidate(
            current_snapshot,
        )

        repository.get_for_update.return_value = ctx.candidate

        repository.claim_for_execution.return_value = make_candidate(
            current_snapshot,
            execution_status=ProblemExecutionStatus.CREATING,
        )

        repository.record_created_problem.return_value = make_candidate(
            current_snapshot,
            execution_status=ProblemExecutionStatus.CREATED,
            created=True,
        )

        repository.mark_stale.return_value = make_candidate(
            current_snapshot,
            review_status=ProblemReviewStatus.STALE,
            execution_status=ProblemExecutionStatus.BLOCKED,
            execution_error="Evidence changed.",
        )

        repository.mark_creation_reconciliation_required.return_value = make_candidate(
            current_snapshot,
            execution_status=(ProblemExecutionStatus.RECONCILIATION_REQUIRED),
            execution_error="Creation requires reconciliation.",
        )

    ctx.configure = configure

    configure(snapshot)

    return ctx


# ============================================================
# Execution Helpers
# ============================================================


async def execute(context, digest=None):

    return await context.service.execute_candidate(
        reviewer_id=context.reviewer_id,
        candidate_id=context.candidate_id,
        expected_snapshot_digest=(
            digest if digest is not None else context.candidate.snapshot_digest
        ),
    )


async def reconcile(context):

    return await context.service.reconcile_candidate(
        reviewer_id=context.reviewer_id,
        candidate_id=context.candidate_id,
        expected_snapshot_digest=(context.candidate.snapshot_digest),
    )


# ============================================================
# 1. Successful Execution
# ============================================================


@pytest.mark.asyncio
async def test_execute_approved_candidate(context):

    result = await execute(context)

    assert result.execution_status is (ProblemExecutionStatus.CREATED)

    assert result.review_status is (ProblemReviewStatus.APPROVED)

    assert result.servicenow_sys_id == PROBLEM_SYS_ID

    assert result.servicenow_number == PROBLEM_NUMBER

    assert result.supporting_incidents_count == 5

    assert result.linked_incidents_count == 0

    context.repository.claim_for_execution.assert_awaited_once()

    context.write_service.create_problem.assert_called_once()

    context.repository.record_created_problem.assert_awaited_once()

    context.duplicate_detector.detect_duplicate.assert_not_called()

    assert context.db.commit.await_count == 2


@pytest.mark.asyncio
async def test_execution_claim_committed_before_remote_write(context):

    def create_problem(**kwargs):

        context.repository.claim_for_execution.assert_awaited_once()

        assert context.db.commit.await_count == 1

        return context.reference

    context.write_service.create_problem.side_effect = create_problem

    result = await execute(context)

    assert result.execution_status is (ProblemExecutionStatus.CREATED)


# ============================================================
# 2. Authorization
# ============================================================


@pytest.mark.asyncio
async def test_unauthorized_execution(context):

    context.policy.require_reviewer.side_effect = ProblemAccessDeniedError(
        "Access denied."
    )

    with pytest.raises(ProblemAccessDeniedError):

        await execute(context)

    context.repository.get_for_update.assert_not_awaited()

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_self_execution_denied(context):

    context.policy.require_review_decision.side_effect = ProblemAccessDeniedError(
        "Self-review denied."
    )

    with pytest.raises(ProblemAccessDeniedError):

        await execute(context)

    context.repository.claim_for_execution.assert_not_awaited()

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_permissions_rechecked_before_claim(context):

    context.policy.require_review_decision.side_effect = [
        None,
        ProblemAccessDeniedError("Permission revoked."),
    ]

    with pytest.raises(ProblemAccessDeniedError):

        await execute(context)

    context.repository.claim_for_execution.assert_not_awaited()

    context.write_service.create_problem.assert_not_called()


# ============================================================
# 3. Candidate Validation
# ============================================================


@pytest.mark.asyncio
async def test_candidate_not_found(context):

    context.repository.get_for_update.return_value = None

    with pytest.raises(ProblemCandidateNotFoundError):

        await execute(context)

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "status",
    [
        ProblemReviewStatus.PENDING,
        ProblemReviewStatus.REJECTED,
        ProblemReviewStatus.STALE,
    ],
)
async def test_unapproved_candidate_cannot_execute(
    context,
    status,
):

    context.candidate.review_status = status

    with pytest.raises(ProblemCandidateConflictError):

        await execute(context)

    context.repository.claim_for_execution.assert_not_awaited()

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_invalid_expected_digest(context):

    with pytest.raises(ValueError):

        await execute(
            context,
            digest="invalid",
        )

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_mismatched_snapshot_digest(context):

    with pytest.raises(ProblemCandidateConflictError):

        await execute(
            context,
            digest="0" * 64,
        )

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_tampered_snapshot_rejected(context):

    payload = deepcopy(context.candidate.snapshot)

    payload["root_cause"] = "Tampered root cause."

    context.candidate.snapshot = payload

    with pytest.raises(ProblemCandidateIntegrityError):

        await execute(context)

    context.repository.claim_for_execution.assert_not_awaited()

    context.write_service.create_problem.assert_not_called()


# ============================================================
# 4. Concurrency and Idempotency
# ============================================================


@pytest.mark.asyncio
async def test_instance_execution_lock_conflict(context):

    context.repository.try_acquire_execution_lock.return_value = False

    with pytest.raises(ProblemCandidateConflictError):

        await execute(context)

    context.repository.get_for_update.assert_not_awaited()

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_unresolved_creation_blocks_new_execution(context):

    context.repository.has_unresolved_creation.return_value = True

    with pytest.raises(ProblemCandidateConflictError):

        await execute(context)

    context.repository.claim_for_execution.assert_not_awaited()

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_repeated_execution_reuses_persisted_result(context):

    context.candidate.execution_status = ProblemExecutionStatus.CREATED

    context.candidate.servicenow_sys_id = PROBLEM_SYS_ID

    context.candidate.servicenow_number = PROBLEM_NUMBER

    result = await execute(context)

    assert result.execution_status is (ProblemExecutionStatus.CREATED)

    context.repository.claim_for_execution.assert_not_awaited()

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_claim_conflict_prevents_remote_write(context):

    context.repository.claim_for_execution.return_value = None

    with pytest.raises(ProblemCandidateConflictError):

        await execute(context)

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_claim_commit_failure_prevents_remote_write(context):

    context.db.commit.side_effect = RuntimeError("Synthetic database commit failure.")

    with pytest.raises(RuntimeError):

        await execute(context)

    context.write_service.create_problem.assert_not_called()

    context.db.rollback.assert_awaited()


# ============================================================
# 5. Stale Evidence Protection
# ============================================================


@pytest.mark.asyncio
async def test_changed_incident_evidence_marks_candidate_stale(context):

    context.incidents[0]["close_notes"] = "Resolution evidence changed."

    result = await execute(context)

    assert result.review_status is ProblemReviewStatus.STALE

    assert result.execution_status is (ProblemExecutionStatus.BLOCKED)

    context.repository.mark_stale.assert_awaited_once()

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_new_incident_association_blocks_creation(context):

    context.incidents[0]["problem_id"] = "c" * 32

    result = await execute(context)

    assert result.review_status is ProblemReviewStatus.STALE

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_changed_problem_inventory_marks_candidate_stale(context):

    context.existing_problems[0]["cause_notes"] = "Existing Problem evidence changed."

    result = await execute(context)

    assert result.review_status is ProblemReviewStatus.STALE

    context.repository.mark_stale.assert_awaited_once()

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_preflight_read_failure_prevents_execution(context):

    context.read_service.get_supporting_incidents.side_effect = RuntimeError(
        "Synthetic ServiceNow read failure."
    )

    with pytest.raises(RuntimeError):

        await execute(context)

    context.repository.claim_for_execution.assert_not_awaited()

    context.repository.mark_stale.assert_not_awaited()

    context.write_service.create_problem.assert_not_called()


# ============================================================
# 6. Fresh Duplicate Screening
# ============================================================


@pytest.mark.asyncio
async def test_distinct_candidate_is_screened_again(context):

    context.configure(
        replace(
            context.snapshot,
            duplicate_review=None,
        )
    )

    result = await execute(context)

    assert result.execution_status is (ProblemExecutionStatus.CREATED)

    context.duplicate_detector.detect_duplicate.assert_called_once()


@pytest.mark.asyncio
async def test_new_duplicate_marks_candidate_stale(context):

    context.configure(
        replace(
            context.snapshot,
            duplicate_review=None,
        )
    )

    context.duplicate_detector.detect_duplicate.return_value = DuplicateDetectionResult(
        decision=DuplicateDecision.DUPLICATE,
        semantic_status="completed",
        reasons=["Existing duplicate detected."],
    )

    result = await execute(context)

    assert result.review_status is ProblemReviewStatus.STALE

    context.write_service.create_problem.assert_not_called()


@pytest.mark.asyncio
async def test_failed_semantic_screening_blocks_creation(context):

    context.configure(
        replace(
            context.snapshot,
            duplicate_review=None,
        )
    )

    context.duplicate_detector.detect_duplicate.return_value = DuplicateDetectionResult(
        decision=DuplicateDecision.REQUIRES_REVIEW,
        semantic_status="failed",
        reasons=["Semantic provider failure."],
    )

    with pytest.raises(ProblemCandidateConflictError):

        await execute(context)

    context.write_service.create_problem.assert_not_called()


# ============================================================
# 7. Creation Failure Handling
# ============================================================


@pytest.mark.asyncio
async def test_uncertain_creation_requires_reconciliation(context):

    context.write_service.create_problem.side_effect = ProblemCreationUncertainError(
        "Synthetic remote timeout."
    )

    result = await execute(context)

    assert result.execution_status is (ProblemExecutionStatus.RECONCILIATION_REQUIRED)

    context.write_service.create_problem.assert_called_once()

    (context.repository.mark_creation_reconciliation_required.assert_awaited_once())


@pytest.mark.asyncio
async def test_creation_persistence_failure_requires_reconciliation(
    context,
):

    context.repository.record_created_problem.return_value = None

    result = await execute(context)

    assert result.execution_status is (ProblemExecutionStatus.RECONCILIATION_REQUIRED)

    context.write_service.create_problem.assert_called_once()


# ============================================================
# 8. Read-Only Reconciliation
# ============================================================


@pytest.mark.asyncio
async def test_reconcile_existing_remote_problem(context):

    context.candidate.execution_status = ProblemExecutionStatus.RECONCILIATION_REQUIRED

    result = await reconcile(context)

    assert result.execution_status is (ProblemExecutionStatus.CREATED)

    assert result.servicenow_sys_id == PROBLEM_SYS_ID

    context.write_service.reconcile_problem.assert_called_once()

    context.write_service.create_problem.assert_not_called()

    context.repository.record_created_problem.assert_awaited_once()


@pytest.mark.asyncio
async def test_empty_reconciliation_remains_uncertain(context):

    context.candidate.execution_status = ProblemExecutionStatus.RECONCILIATION_REQUIRED

    context.write_service.reconcile_problem.return_value = None

    result = await reconcile(context)

    assert result.execution_status is (ProblemExecutionStatus.RECONCILIATION_REQUIRED)

    context.write_service.create_problem.assert_not_called()

    context.repository.record_created_problem.assert_not_awaited()


@pytest.mark.asyncio
async def test_non_uncertain_candidate_cannot_reconcile(context):

    with pytest.raises(ProblemCandidateConflictError):

        await reconcile(context)

    context.write_service.reconcile_problem.assert_not_called()

    context.write_service.create_problem.assert_not_called()
