"""Regression tests for residual duplicate review and immutable approval."""

from copy import deepcopy
from dataclasses import replace
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.application.problem.candidate_approval_service import (
    ProblemCandidateApprovalService,
    ProblemCandidateConflictError,
)
from app.application.problem.creation_contract import ProblemCreationSnapshot
from app.application.problem.duplicate_detector import (
    DuplicateDecision,
    DuplicateDetectionResult,
)
from app.application.problem.duplicate_review import (
    DuplicateReviewEvidence,
    DuplicateReviewMatch,
    build_existing_problems_fingerprint,
)
from app.application.problem.requests import ProblemAnalysisRequest
from app.application.problem.service import ProblemManagementService
from app.application.problem.snapshot_codec import ProblemSnapshotCodec
from app.domain.problem.entities import RCAAnalysis
from app.domain.problem.enums import (
    AnalysisOutcome,
    ProblemExecutionStatus,
    ProblemReviewStatus,
    RCAStatus,
)


PROBLEM_ID = "a" * 32


@pytest.fixture
def existing_problems():
    return [{
        "sys_id": PROBLEM_ID,
        "number": "PRB0000001",
        "state": "103",
        "short_description": "Printer paper jam",
        "description": "Mechanical printer failure.",
        "cause_notes": "",
    }]


@pytest.fixture
def dossier(existing_problems):
    return DuplicateReviewEvidence(
        existing_problems_fingerprint=build_existing_problems_fingerprint(
            existing_problems
        ),
        comparisons=(
            DuplicateReviewMatch(
                problem_sys_id=PROBLEM_ID,
                number="PRB0000001",
                state="103",
                short_description="Printer paper jam",
                description="Mechanical printer failure.",
                cause_notes="",
                reasons=("Insufficient comparable causal evidence.",),
            ),
        ),
    )


@pytest.fixture
def snapshot():
    return ProblemCreationSnapshot(
        short_description="Database authentication failed",
        description="Recurring database authentication failures.",
        root_cause="Expired database credentials.",
        cause_notes="The incident records document expired credentials.",
        confidence=0.95,
        supporting_incident_sys_ids=tuple(f"{index:032x}" for index in range(1, 6)),
        minimum_incidents=5,
        evidence_fingerprint="a" * 64,
    )


def restore(serialized):
    return ProblemSnapshotCodec.deserialize(
        snapshot=serialized.snapshot,
        evidence_fingerprint=serialized.evidence_fingerprint,
        snapshot_digest=serialized.snapshot_digest,
        snapshot_schema_version=serialized.snapshot_schema_version,
    )


def test_legacy_snapshot_round_trip(snapshot):
    serialized = ProblemSnapshotCodec.serialize(snapshot)
    assert serialized.snapshot_schema_version == 1
    assert "duplicate_review" not in serialized.snapshot
    assert restore(serialized) == snapshot


def test_residual_review_snapshot_round_trip(snapshot, dossier):
    snapshot = replace(snapshot, duplicate_review=dossier)
    serialized = ProblemSnapshotCodec.serialize(snapshot)
    assert serialized.snapshot_schema_version == 2
    assert restore(serialized) == snapshot
    assert serialized.snapshot_digest != ProblemSnapshotCodec.serialize(
        replace(snapshot, duplicate_review=None)
    ).snapshot_digest


def test_review_evidence_tampering_rejected(snapshot, dossier):
    serialized = ProblemSnapshotCodec.serialize(
        replace(snapshot, duplicate_review=dossier)
    )
    payload = deepcopy(serialized.snapshot)
    payload["duplicate_review"]["comparisons"][0]["cause_notes"] = "Changed notes"
    with pytest.raises(ValueError):
        restore(replace(serialized, snapshot=payload))


def test_v2_requires_review_evidence(snapshot, dossier):
    serialized = ProblemSnapshotCodec.serialize(
        replace(snapshot, duplicate_review=dossier)
    )
    payload = deepcopy(serialized.snapshot)
    payload["duplicate_review"] = None
    # Even a consistently rehashed invalid representation must be rejected.
    digest = ProblemSnapshotCodec._build_digest(payload, 2)
    with pytest.raises(ValueError):
        restore(replace(serialized, snapshot=payload, snapshot_digest=digest))


def test_problem_inventory_fingerprint_changes_when_evidence_changes(existing_problems):
    original = build_existing_problems_fingerprint(existing_problems)
    changed = [dict(existing_problems[0], cause_notes="New evidence")]
    assert original != build_existing_problems_fingerprint(changed)
    records = [*existing_problems, dict(existing_problems[0], sys_id="b" * 32)]
    assert build_existing_problems_fingerprint(records) == (
        build_existing_problems_fingerprint(list(reversed(records)))
    )
    with pytest.raises(ValueError):
        build_existing_problems_fingerprint(existing_problems * 2)


@pytest.mark.parametrize("mode", ["eligible", "ordinary", "stale", "linked"])
def test_only_valid_residual_review_produces_snapshot(mode, dossier, existing_problems):
    incidents = [
        {
            "sys_id": f"{index:032x}",
            "short_description": "Database authentication failed",
            "description": "Expired database credentials prevented authentication.",
            "close_notes": "Rotated expired database credentials.",
            "problem_id": "",
        }
        for index in range(1, 6)
    ]
    if mode == "linked":
        incidents[0]["problem_id"] = PROBLEM_ID

    servicenow = Mock()
    servicenow.get_historical_incidents.return_value = incidents
    servicenow.get_existing_problems.return_value = existing_problems
    rca = Mock()
    rca.analyze.return_value = RCAAnalysis(
        status=RCAStatus.COMPLETED,
        outcome=AnalysisOutcome.ROOT_CAUSE_IDENTIFIED,
        root_cause="Expired database credentials.",
        cause_notes="All supporting incidents document expired credentials.",
        confidence=0.95,
        evidence_incident_sys_ids=[item["sys_id"] for item in incidents],
    )
    pattern = Mock()
    pattern.detect_patterns.return_value = [incidents]
    duplicate = Mock()
    duplicate.detect_duplicate.return_value = DuplicateDetectionResult(
        decision=DuplicateDecision.REQUIRES_REVIEW,
        semantic_status="completed",
        reasons=["Residual uncertainty."],
        duplicate_review=(
            None if mode == "ordinary"
            else replace(dossier, existing_problems_fingerprint="0" * 64)
            if mode == "stale"
            else dossier
        ),
    )
    service = ProblemManagementService(
        servicenow_service=servicenow,
        rca_provider=rca,
        pattern_detector=pattern,
        duplicate_detector=duplicate,
    )
    result = service.run_analysis(
        ProblemAnalysisRequest(),
        collect_creation_snapshots=True,
    )
    assert result.problems_identified == []
    assert result.problems_created == 0
    if mode == "eligible":
        assert len(result.creation_snapshots) == 1
        assert result.creation_snapshots[0].duplicate_review == dossier
    else:
        assert result.creation_snapshots == []


@pytest.mark.asyncio
@pytest.mark.parametrize("confirm", [False, True])
async def test_residual_approval_requires_confirmation(snapshot, dossier, confirm):
    serialized = ProblemSnapshotCodec.serialize(
        replace(snapshot, duplicate_review=dossier)
    )
    reviewer_id = uuid4()
    candidate_id = uuid4()
    candidate = SimpleNamespace(
        id=candidate_id,
        instance_url="https://example.service-now.com",
        submitted_by_id=uuid4(),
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
    # Exercise the actual approval transaction against synthetic dependencies.
    service = ProblemCandidateApprovalService.__new__(ProblemCandidateApprovalService)
    service._db = AsyncMock()
    service._repository = Mock()
    service._repository.get_for_update = AsyncMock(return_value=candidate)
    updated = SimpleNamespace(**vars(candidate))
    updated.review_status = ProblemReviewStatus.APPROVED
    updated.reviewed_by_id = reviewer_id
    updated.review_notes = "Reviewed remaining Problem comparisons."
    service._repository.record_review = AsyncMock(return_value=updated)
    service._access_policy = Mock(
        instance_url=candidate.instance_url,
        require_reviewer=AsyncMock(),
        require_review_decision=AsyncMock(),
    )
    async def approve():
        return await service.approve_candidate(
            reviewer_id=reviewer_id,
            candidate_id=candidate_id,
            expected_snapshot_digest=serialized.snapshot_digest,
            review_notes=updated.review_notes,
            duplicate_review_confirmed=confirm,
        )
    if not confirm:
        with pytest.raises(ProblemCandidateConflictError):
            await approve()
        service._repository.record_review.assert_not_awaited()
        service._db.commit.assert_not_awaited()
        service._db.rollback.assert_awaited_once()
    else:
        view = await approve()
        assert view.review_status is ProblemReviewStatus.APPROVED
        assert view.snapshot.duplicate_review == dossier
        service._repository.record_review.assert_awaited_once()
        service._db.commit.assert_awaited_once()
