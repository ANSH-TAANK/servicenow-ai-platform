"""
Problem Candidate Approval Service Tests.

Purpose:
- Verify candidate submission and registration.
- Verify candidate ownership and reviewer access.
- Verify approval and rejection transitions.
- Verify snapshot integrity enforcement.
- Verify transaction handling and rollback.
"""

from datetime import datetime, timezone
from types import SimpleNamespace
from typing import cast
from unittest.mock import create_autospec
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.problem.access_policy import (
    ProblemAccessDeniedError,
    ProblemAccessPolicy,
)
from app.application.problem.candidate_approval_service import (
    ProblemCandidateApprovalService,
    ProblemCandidateConflictError,
    ProblemCandidateIntegrityError,
    ProblemCandidateNotFoundError,
)
from app.application.problem.creation_contract import ProblemCreationSnapshot
from app.application.problem.requests import ProblemAnalysisRequest
from app.application.problem.responses import ProblemAnalysisResponse
from app.application.problem.service import ProblemManagementService
from app.application.problem.snapshot_codec import ProblemSnapshotCodec
from app.domain.problem.enums import ProblemExecutionStatus, ProblemReviewStatus
from app.infrastructure.database.models.problem_candidate import ProblemCandidate
from app.infrastructure.database.repositories.problem_candidate import (
    CandidateRegistrationResult,
    ProblemCandidateRepository,
)

INSTANCE_URL = "https://example.service-now.com"


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def context(monkeypatch):
    submitter_id = uuid4()
    reviewer_id = uuid4()
    candidate_id = uuid4()

    snapshot = ProblemCreationSnapshot(
        short_description="Database authentication failure",
        description="Recurring database authentication failures.",
        root_cause="Expired database credentials",
        cause_notes="Credential rotation resolved supporting incidents.",
        confidence=0.95,
        supporting_incident_sys_ids=tuple(f"{index:032x}" for index in range(1, 6)),
        minimum_incidents=5,
        evidence_fingerprint="a" * 64,
        category="database",
    )

    serialized = ProblemSnapshotCodec.serialize(
        snapshot,
    )

    candidate = SimpleNamespace(
        id=candidate_id,
        instance_url=INSTANCE_URL,
        submitted_by_id=submitter_id,
        snapshot=serialized.snapshot,
        snapshot_digest=serialized.snapshot_digest,
        evidence_fingerprint=serialized.evidence_fingerprint,
        snapshot_schema_version=serialized.snapshot_schema_version,
        review_status=ProblemReviewStatus.PENDING,
        execution_status=ProblemExecutionStatus.NOT_STARTED,
        created_at=datetime.now(timezone.utc),
        reviewed_by_id=None,
        reviewed_at=None,
        review_notes=None,
        servicenow_sys_id=None,
        servicenow_number=None,
    )

    db = create_autospec(
        AsyncSession,
        instance=True,
    )

    analysis_service = create_autospec(
        ProblemManagementService,
        instance=True,
    )

    analysis_service.run_analysis.return_value = ProblemAnalysisResponse(
        incidents_analyzed=5,
        recurring_patterns_found=1,
        creation_snapshots=[snapshot],
    )

    repository = create_autospec(
        ProblemCandidateRepository,
        instance=True,
    )

    repository.register_snapshot.return_value = CandidateRegistrationResult(
        candidate=cast(ProblemCandidate, candidate),
        created=True,
    )

    repository.get_by_id.return_value = candidate

    repository.get_for_update.return_value = candidate

    repository.list_pending_review.return_value = [
        candidate,
    ]

    access_policy = create_autospec(
        ProblemAccessPolicy,
        instance=True,
    )

    access_policy.instance_url = INSTANCE_URL

    access_policy.require_reader.return_value = False

    service = ProblemCandidateApprovalService(
        db=db,
        analysis_service=analysis_service,
    )

    monkeypatch.setattr(
        service,
        "_repository",
        repository,
    )

    monkeypatch.setattr(
        service,
        "_access_policy",
        access_policy,
    )

    return SimpleNamespace(
        service=service,
        db=db,
        repository=repository,
        access_policy=access_policy,
        analysis_service=analysis_service,
        snapshot=snapshot,
        serialized=serialized,
        candidate=candidate,
        candidate_id=candidate_id,
        submitter_id=submitter_id,
        reviewer_id=reviewer_id,
        request=ProblemAnalysisRequest(),
    )


# ============================================================
# Submission Helper
# ============================================================


async def submit(context):
    return await context.service.submit_analysis(
        user_id=context.submitter_id,
        request=context.request,
    )


# ============================================================
# Review Helper
# ============================================================


async def approve(context, **overrides):
    arguments = {
        "reviewer_id": context.reviewer_id,
        "candidate_id": context.candidate_id,
        "expected_snapshot_digest": (context.serialized.snapshot_digest),
        "review_notes": "Supporting evidence reviewed.",
    }

    arguments.update(overrides)

    return await context.service.approve_candidate(
        **arguments,
    )


def reviewed_candidate(
    context,
    decision: ProblemReviewStatus,
):
    return SimpleNamespace(
        **{
            **vars(context.candidate),
            "review_status": decision,
            "reviewed_by_id": context.reviewer_id,
            "reviewed_at": datetime.now(timezone.utc),
            "review_notes": "Supporting evidence reviewed.",
        }
    )


# ============================================================
# Candidate Submission
# ============================================================


@pytest.mark.asyncio
async def test_submit_valid_candidate(context):
    response = await submit(context)

    assert response.created_count == 1
    assert response.already_registered_count == 0
    assert response.skipped_count == 0

    assert response.incidents_analyzed == 5
    assert response.recurring_patterns_found == 1

    assert len(response.candidates) == 1

    candidate = response.candidates[0]

    assert candidate.candidate_id == context.candidate_id
    assert candidate.snapshot == context.snapshot

    assert candidate.review_status is (ProblemReviewStatus.PENDING)

    assert candidate.execution_status is (ProblemExecutionStatus.NOT_STARTED)

    context.analysis_service.run_analysis.assert_called_once_with(
        context.request,
        collect_creation_snapshots=True,
    )

    context.repository.register_snapshot.assert_awaited_once_with(
        instance_url=INSTANCE_URL,
        submitted_by_id=context.submitter_id,
        snapshot=context.serialized.snapshot,
        snapshot_digest=context.serialized.snapshot_digest,
        evidence_fingerprint=context.serialized.evidence_fingerprint,
        snapshot_schema_version=(context.serialized.snapshot_schema_version),
    )

    assert context.access_policy.require_submitter.await_count == 2

    context.db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_existing_candidate_reused(context):
    context.repository.register_snapshot.return_value = CandidateRegistrationResult(
        candidate=context.candidate,
        created=False,
    )

    response = await submit(context)

    assert response.created_count == 0
    assert response.already_registered_count == 1
    assert len(response.candidates) == 1


@pytest.mark.asyncio
async def test_other_submitters_candidate_not_exposed(context):
    context.candidate.submitted_by_id = uuid4()

    context.repository.register_snapshot.return_value = CandidateRegistrationResult(
        candidate=context.candidate,
        created=False,
    )

    response = await submit(context)

    assert response.candidates == ()
    assert response.created_count == 0
    assert response.already_registered_count == 0
    assert response.skipped_count == 1


@pytest.mark.asyncio
async def test_repeated_snapshot_registered_once(context):
    context.analysis_service.run_analysis.return_value = ProblemAnalysisResponse(
        incidents_analyzed=5,
        recurring_patterns_found=2,
        creation_snapshots=[
            context.snapshot,
            context.snapshot,
        ],
    )

    response = await submit(context)

    assert response.created_count == 1

    assert len(response.candidates) == 1

    context.repository.register_snapshot.assert_awaited_once()


@pytest.mark.asyncio
async def test_no_snapshots_produced(context):
    context.analysis_service.run_analysis.return_value = ProblemAnalysisResponse(
        incidents_analyzed=5,
        recurring_patterns_found=0,
    )

    response = await submit(context)

    assert response.candidates == ()
    assert response.created_count == 0

    context.repository.register_snapshot.assert_not_awaited()


@pytest.mark.asyncio
async def test_snapshot_failures_preserved(context):
    context.analysis_service.run_analysis.return_value = ProblemAnalysisResponse(
        incidents_analyzed=5,
        recurring_patterns_found=1,
        creation_snapshot_failures=1,
    )

    response = await submit(context)

    assert response.snapshot_failures == 1
    assert response.candidates == ()

    context.repository.register_snapshot.assert_not_awaited()


@pytest.mark.asyncio
async def test_live_submission_rejected(context):
    with pytest.raises(ValueError):
        await context.service.submit_analysis(
            user_id=context.submitter_id,
            request=ProblemAnalysisRequest(
                dry_run=False,
            ),
        )

    context.analysis_service.run_analysis.assert_not_called()

    context.repository.register_snapshot.assert_not_awaited()


@pytest.mark.asyncio
async def test_unauthorized_submission(context):
    context.access_policy.require_submitter.side_effect = ProblemAccessDeniedError(
        "Access denied."
    )

    with pytest.raises(ProblemAccessDeniedError):
        await submit(context)

    context.analysis_service.run_analysis.assert_not_called()

    context.repository.register_snapshot.assert_not_awaited()

    context.db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_permissions_rechecked_after_analysis(context):
    context.access_policy.require_submitter.side_effect = [
        None,
        ProblemAccessDeniedError(
            "Permission revoked.",
        ),
    ]

    with pytest.raises(ProblemAccessDeniedError):
        await submit(context)

    context.analysis_service.run_analysis.assert_called_once()

    context.repository.register_snapshot.assert_not_awaited()

    context.db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_analysis_failure_rolls_back(context):
    context.analysis_service.run_analysis.side_effect = RuntimeError("Analysis failed.")

    with pytest.raises(
        RuntimeError,
        match="Analysis failed",
    ):
        await submit(context)

    context.repository.register_snapshot.assert_not_awaited()

    context.db.commit.assert_not_awaited()

    assert context.db.rollback.await_count == 2


@pytest.mark.asyncio
async def test_registration_failure_rolls_back(context):
    context.repository.register_snapshot.side_effect = RuntimeError(
        "Registration failed."
    )

    with pytest.raises(
        RuntimeError,
        match="Registration failed",
    ):
        await submit(context)

    context.db.commit.assert_not_awaited()

    assert context.db.rollback.await_count == 2


# ============================================================
# Candidate Retrieval
# ============================================================


@pytest.mark.asyncio
async def test_submitter_can_read_own_candidate(context):
    response = await context.service.get_candidate(
        user_id=context.submitter_id,
        candidate_id=context.candidate_id,
    )

    assert response.candidate_id == context.candidate_id

    context.repository.get_by_id.assert_awaited_once_with(
        context.candidate_id,
        instance_url=INSTANCE_URL,
    )

    context.db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_submitter_cannot_read_other_candidate(context):
    with pytest.raises(ProblemCandidateNotFoundError):
        await context.service.get_candidate(
            user_id=uuid4(),
            candidate_id=context.candidate_id,
        )


@pytest.mark.asyncio
async def test_reviewer_can_read_candidate(context):
    context.access_policy.require_reader.return_value = True

    response = await context.service.get_candidate(
        user_id=context.reviewer_id,
        candidate_id=context.candidate_id,
    )

    assert response.candidate_id == context.candidate_id


@pytest.mark.asyncio
async def test_missing_candidate(context):
    context.repository.get_by_id.return_value = None

    with pytest.raises(ProblemCandidateNotFoundError):
        await context.service.get_candidate(
            user_id=context.submitter_id,
            candidate_id=context.candidate_id,
        )


@pytest.mark.asyncio
async def test_unauthorized_read(context):
    context.access_policy.require_reader.side_effect = ProblemAccessDeniedError(
        "Access denied."
    )

    with pytest.raises(ProblemAccessDeniedError):
        await context.service.get_candidate(
            user_id=context.submitter_id,
            candidate_id=context.candidate_id,
        )

    context.repository.get_by_id.assert_not_awaited()


@pytest.mark.asyncio
async def test_corrupted_candidate_cannot_be_read(context):
    context.candidate.snapshot = {
        **context.candidate.snapshot,
        "root_cause": "Modified cause",
    }

    with pytest.raises(ProblemCandidateIntegrityError):
        await context.service.get_candidate(
            user_id=context.submitter_id,
            candidate_id=context.candidate_id,
        )


# ============================================================
# Pending Review Queue
# ============================================================


@pytest.mark.asyncio
async def test_reviewer_can_list_pending_candidates(context):
    candidates = await context.service.list_pending_review(
        reviewer_id=context.reviewer_id,
        limit=10,
        offset=2,
    )

    assert len(candidates) == 1

    assert candidates[0].candidate_id == context.candidate_id

    context.repository.list_pending_review.assert_awaited_once_with(
        instance_url=INSTANCE_URL,
        limit=10,
        offset=2,
    )


@pytest.mark.asyncio
async def test_unauthorized_pending_queue_access(context):
    context.access_policy.require_reviewer.side_effect = ProblemAccessDeniedError(
        "Access denied."
    )

    with pytest.raises(ProblemAccessDeniedError):
        await context.service.list_pending_review(
            reviewer_id=context.submitter_id,
        )

    context.repository.list_pending_review.assert_not_awaited()


# ============================================================
# Candidate Approval
# ============================================================


@pytest.mark.asyncio
async def test_approve_candidate(context):
    context.repository.record_review.return_value = reviewed_candidate(
        context,
        ProblemReviewStatus.APPROVED,
    )

    response = await approve(context)

    assert response.review_status is (ProblemReviewStatus.APPROVED)

    assert response.reviewed_by_id == context.reviewer_id

    assert response.reviewed_at is not None

    assert response.execution_status is (ProblemExecutionStatus.NOT_STARTED)

    assert response.servicenow_sys_id is None

    context.repository.get_for_update.assert_awaited_once_with(
        context.candidate_id,
        instance_url=INSTANCE_URL,
    )

    context.repository.record_review.assert_awaited_once_with(
        candidate_id=context.candidate_id,
        instance_url=INSTANCE_URL,
        reviewed_by_id=context.reviewer_id,
        decision=ProblemReviewStatus.APPROVED,
        review_notes="Supporting evidence reviewed.",
    )

    context.db.commit.assert_awaited_once()

    context.analysis_service.run_analysis.assert_not_called()


@pytest.mark.asyncio
async def test_reject_candidate(context):
    context.repository.record_review.return_value = reviewed_candidate(
        context,
        ProblemReviewStatus.REJECTED,
    )

    response = await context.service.reject_candidate(
        reviewer_id=context.reviewer_id,
        candidate_id=context.candidate_id,
        expected_snapshot_digest=(context.serialized.snapshot_digest),
        review_notes="Supporting evidence reviewed.",
    )

    assert response.review_status is (ProblemReviewStatus.REJECTED)

    assert response.execution_status is (ProblemExecutionStatus.NOT_STARTED)

    context.repository.record_review.assert_awaited_once_with(
        candidate_id=context.candidate_id,
        instance_url=INSTANCE_URL,
        reviewed_by_id=context.reviewer_id,
        decision=ProblemReviewStatus.REJECTED,
        review_notes="Supporting evidence reviewed.",
    )

    context.db.commit.assert_awaited_once()


# ============================================================
# Review Authorization
# ============================================================


@pytest.mark.asyncio
async def test_unauthorized_approval(context):
    context.access_policy.require_reviewer.side_effect = ProblemAccessDeniedError(
        "Access denied."
    )

    with pytest.raises(ProblemAccessDeniedError):
        await approve(context)

    context.repository.get_for_update.assert_not_awaited()

    context.repository.record_review.assert_not_awaited()


@pytest.mark.asyncio
async def test_self_approval_rejected(context):
    context.access_policy.require_review_decision.side_effect = (
        ProblemAccessDeniedError("Self-review is not permitted.")
    )

    with pytest.raises(ProblemAccessDeniedError):
        await approve(
            context,
            reviewer_id=context.submitter_id,
        )

    context.access_policy.require_review_decision.assert_awaited_once_with(
        reviewer_id=context.submitter_id,
        submitted_by_id=context.submitter_id,
    )

    context.repository.record_review.assert_not_awaited()

    context.db.commit.assert_not_awaited()


# ============================================================
# Review Validation
# ============================================================


@pytest.mark.parametrize(
    "notes",
    [
        "",
        "   ",
        "a" * 501,
        None,
    ],
)
@pytest.mark.asyncio
async def test_invalid_review_notes(context, notes):
    with pytest.raises(ValueError):
        await approve(
            context,
            review_notes=notes,
        )

    context.repository.record_review.assert_not_awaited()


@pytest.mark.parametrize(
    "digest",
    [
        "",
        "invalid",
        "g" * 64,
        "a" * 63,
        None,
    ],
)
@pytest.mark.asyncio
async def test_invalid_expected_digest(context, digest):
    with pytest.raises(ValueError):
        await approve(
            context,
            expected_snapshot_digest=digest,
        )

    context.repository.record_review.assert_not_awaited()


@pytest.mark.asyncio
async def test_trim_review_notes(context):
    context.repository.record_review.return_value = reviewed_candidate(
        context,
        ProblemReviewStatus.APPROVED,
    )

    await approve(
        context,
        review_notes="  Supporting evidence reviewed.  ",
    )

    assert (
        context.repository.record_review.call_args.kwargs["review_notes"]
        == "Supporting evidence reviewed."
    )


@pytest.mark.asyncio
async def test_stale_review_digest_rejected(context):
    with pytest.raises(ProblemCandidateConflictError):
        await approve(
            context,
            expected_snapshot_digest="f" * 64,
        )

    context.repository.record_review.assert_not_awaited()

    context.db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_tampered_snapshot_cannot_be_approved(context):
    context.candidate.snapshot = {
        **context.candidate.snapshot,
        "root_cause": "Modified root cause",
    }

    with pytest.raises(ProblemCandidateIntegrityError):
        await approve(context)

    context.repository.record_review.assert_not_awaited()


# ============================================================
# Lifecycle Conflicts
# ============================================================


@pytest.mark.parametrize(
    "review_status",
    [
        ProblemReviewStatus.APPROVED,
        ProblemReviewStatus.REJECTED,
        ProblemReviewStatus.STALE,
    ],
)
@pytest.mark.asyncio
async def test_non_pending_candidate_cannot_be_reviewed(
    context,
    review_status,
):
    context.candidate.review_status = review_status

    with pytest.raises(ProblemCandidateConflictError):
        await approve(context)

    context.repository.record_review.assert_not_awaited()


@pytest.mark.parametrize(
    "execution_status",
    [
        ProblemExecutionStatus.BLOCKED,
        ProblemExecutionStatus.CREATING,
        ProblemExecutionStatus.COMPLETED,
    ],
)
@pytest.mark.asyncio
async def test_execution_state_conflict(
    context,
    execution_status,
):
    context.candidate.execution_status = execution_status

    with pytest.raises(ProblemCandidateConflictError):
        await approve(context)

    context.repository.record_review.assert_not_awaited()


@pytest.mark.asyncio
async def test_missing_review_candidate(context):
    context.repository.get_for_update.return_value = None

    with pytest.raises(ProblemCandidateNotFoundError):
        await approve(context)

    context.repository.record_review.assert_not_awaited()


@pytest.mark.asyncio
async def test_concurrent_review_conflict(context):
    context.repository.record_review.return_value = None

    with pytest.raises(ProblemCandidateConflictError):
        await approve(context)

    context.db.commit.assert_not_awaited()

    context.db.rollback.assert_awaited_once()


# ============================================================
# Transaction Handling
# ============================================================


@pytest.mark.asyncio
async def test_review_failure_rolls_back(context):
    context.repository.record_review.side_effect = RuntimeError(
        "Review persistence failed."
    )

    with pytest.raises(RuntimeError):
        await approve(context)

    context.db.commit.assert_not_awaited()

    context.db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_commit_failure_rolls_back(context):
    context.repository.record_review.return_value = reviewed_candidate(
        context,
        ProblemReviewStatus.APPROVED,
    )

    context.db.commit.side_effect = RuntimeError("Commit failed.")

    with pytest.raises(RuntimeError):
        await approve(context)

    context.db.rollback.assert_awaited_once()


# ============================================================
# Optional Analysis Service
# ============================================================


@pytest.mark.asyncio
async def test_submission_requires_analysis_service(context):
    context.service._analysis_service = None

    with pytest.raises(
        RuntimeError,
        match="Problem analysis service is not configured",
    ):
        await submit(context)

    context.repository.register_snapshot.assert_not_awaited()

    context.db.commit.assert_not_awaited()


@pytest.mark.asyncio
async def test_review_does_not_require_analysis_service(context):
    context.service._analysis_service = None

    context.repository.record_review.return_value = reviewed_candidate(
        context,
        ProblemReviewStatus.APPROVED,
    )

    response = await approve(context)

    assert response.review_status is (ProblemReviewStatus.APPROVED)

    context.db.commit.assert_awaited_once()
