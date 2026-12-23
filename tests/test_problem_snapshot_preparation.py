"""
Problem Creation Snapshot Preparation Tests

Purpose:
- Verify internal snapshot preparation.
- Preserve existing dry-run behaviour.
- Prevent rejected candidates from producing snapshots.
- Ensure correct RCA-to-Problem evidence binding.
- Verify snapshot collection across multiple clusters.

No ServiceNow or AI provider calls are performed.
"""

from dataclasses import replace
from typing import cast
from unittest.mock import Mock

import pytest

from app.application.problem.creation_contract import ProblemCreationContract
from app.application.problem.duplicate_detector import (
    DuplicateDecision,
    DuplicateDetectionResult,
)
from app.application.problem.service import (
    DuplicateDetector,
    PatternDetector,
    ProblemManagementService,
    RCAProvider,
)
from app.domain.problem.entities import RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, RCAStatus
from app.infrastructure.servicenow.problem_service import ServiceNowProblemService

# ============================================================
# Test Helpers
# ============================================================


def build_incidents(
    start: int = 1,
    count: int = 5,
    short_description: str = "Database authentication failure",
) -> list[dict]:

    return [
        {
            "sys_id": f"{i:032x}",
            "number": f"INC{i:07d}",
            "short_description": short_description,
            "description": "Authentication failures detected.",
            "close_notes": "Rotated expired database credentials.",
            "category": "database",
            "business_service": "b" * 32,
            "cmdb_ci": "a" * 32,
        }
        for i in range(start, start + count)
    ]


def build_analysis(
    incidents: list[dict],
    root_cause: str = "Expired database credentials",
) -> RCAAnalysis:

    return RCAAnalysis(
        status=RCAStatus.COMPLETED,
        outcome=AnalysisOutcome.ROOT_CAUSE_IDENTIFIED,
        root_cause=root_cause,
        cause_notes="Verified against supporting incident notes.",
        confidence=0.95,
        evidence_incident_sys_ids=[incident["sys_id"] for incident in incidents],
    )


def build_service(
    groups: list[list[dict]],
    analyses: list[RCAAnalysis],
    decisions: list[DuplicateDecision] | None = None,
) -> ProblemManagementService:

    servicenow = Mock(spec=ServiceNowProblemService)

    servicenow.get_historical_incidents.return_value = [
        incident for group in groups for incident in group
    ]

    servicenow.get_existing_problems.return_value = []

    pattern_detector = Mock(spec=PatternDetector)

    pattern_detector.detect_patterns.return_value = groups

    rca_provider = Mock(spec=RCAProvider)

    rca_provider.analyze.side_effect = analyses

    duplicate_detector = Mock(spec=DuplicateDetector)

    if decisions is None:
        decisions = [DuplicateDecision.DISTINCT for _ in groups]

    duplicate_detector.detect_duplicate.side_effect = [
        DuplicateDetectionResult(
            decision=decision,
            reasons=["Synthetic duplicate screening result."],
        )
        for decision in decisions
    ]

    return ProblemManagementService(
        servicenow_service=cast(
            ServiceNowProblemService,
            servicenow,
        ),
        pattern_detector=cast(
            PatternDetector,
            pattern_detector,
        ),
        rca_provider=cast(
            RCAProvider,
            rca_provider,
        ),
        duplicate_detector=cast(
            DuplicateDetector,
            duplicate_detector,
        ),
    )


# ============================================================
# Default Dry-Run Behaviour
# ============================================================


def test_default_analysis_does_not_collect_snapshots() -> None:

    incidents = build_incidents()

    service = build_service(
        groups=[incidents],
        analyses=[build_analysis(incidents)],
    )

    result = service.run_analysis()

    assert len(result.problems_identified) == 1
    assert len(result.analyses) == 1

    assert result.creation_snapshots == []
    assert result.creation_snapshot_failures == 0

    assert result.dry_run is True
    assert result.problems_created == 0


# ============================================================
# Successful Snapshot Preparation
# ============================================================


def test_valid_distinct_candidate_produces_snapshot() -> None:

    incidents = build_incidents()

    analysis = build_analysis(incidents)

    service = build_service(
        groups=[incidents],
        analyses=[analysis],
    )

    result = service.run_analysis(
        collect_creation_snapshots=True,
    )

    assert len(result.creation_snapshots) == 1

    snapshot = result.creation_snapshots[0]

    assert snapshot.root_cause == analysis.root_cause

    assert snapshot.supporting_incident_sys_ids == tuple(
        incident["sys_id"] for incident in incidents
    )

    assert snapshot.evidence_fingerprint == (
        ProblemCreationContract.build_evidence_fingerprint(incidents)
    )

    assert result.creation_snapshot_failures == 0
    assert result.problems_created == 0


def test_multiple_clusters_produce_independent_snapshots() -> None:

    first_group = build_incidents(
        start=1,
        short_description="Database authentication failure",
    )

    second_group = build_incidents(
        start=101,
        short_description="Notification queue failure",
    )

    service = build_service(
        groups=[
            first_group,
            second_group,
        ],
        analyses=[
            build_analysis(
                first_group,
                root_cause="Expired database credentials",
            ),
            build_analysis(
                second_group,
                root_cause="Message queue consumer failure",
            ),
        ],
    )

    result = service.run_analysis(
        collect_creation_snapshots=True,
    )

    assert len(result.problems_identified) == 2
    assert len(result.creation_snapshots) == 2

    first, second = result.creation_snapshots

    assert first.root_cause == "Expired database credentials"
    assert second.root_cause == "Message queue consumer failure"

    assert first.evidence_fingerprint != second.evidence_fingerprint

    assert set(first.supporting_incident_sys_ids).isdisjoint(
        second.supporting_incident_sys_ids
    )


# ============================================================
# Duplicate Screening Safeguards
# ============================================================


@pytest.mark.parametrize(
    "decision",
    [
        DuplicateDecision.DUPLICATE,
        DuplicateDecision.REQUIRES_REVIEW,
    ],
)
def test_non_distinct_candidate_cannot_produce_snapshot(
    decision: DuplicateDecision,
) -> None:

    incidents = build_incidents()

    service = build_service(
        groups=[incidents],
        analyses=[build_analysis(incidents)],
        decisions=[decision],
    )

    result = service.run_analysis(
        collect_creation_snapshots=True,
    )

    assert result.problems_identified == []
    assert result.creation_snapshots == []

    # RCA diagnostics remain available.
    assert len(result.analyses) == 1


# ============================================================
# RCA Evidence Safeguards
# ============================================================


def test_invalid_rca_cannot_produce_snapshot() -> None:

    incidents = build_incidents()

    invalid_analysis = replace(
        build_analysis(incidents),
        root_cause=None,
        status=RCAStatus.PENDING,
    )

    service = build_service(
        groups=[incidents],
        analyses=[invalid_analysis],
    )

    result = service.run_analysis(
        collect_creation_snapshots=True,
    )

    assert result.problems_identified == []
    assert result.creation_snapshots == []


def test_rejected_last_cluster_cannot_replace_valid_snapshot() -> None:

    first_group = build_incidents(start=1)

    second_group = build_incidents(
        start=101,
        short_description="Unrelated queue failure",
    )

    invalid_analysis = replace(
        build_analysis(second_group),
        root_cause=None,
        status=RCAStatus.PENDING,
    )

    service = build_service(
        groups=[
            first_group,
            second_group,
        ],
        analyses=[
            build_analysis(first_group),
            invalid_analysis,
        ],
    )

    result = service.run_analysis(
        collect_creation_snapshots=True,
    )

    assert len(result.analyses) == 2
    assert len(result.creation_snapshots) == 1

    assert result.creation_snapshots[0].supporting_incident_sys_ids == (
        tuple(incident["sys_id"] for incident in first_group)
    )


def test_snapshot_uses_only_rca_retained_evidence() -> None:

    incidents = build_incidents(count=6)

    retained_incidents = incidents[:5]

    service = build_service(
        groups=[incidents],
        analyses=[build_analysis(retained_incidents)],
    )

    result = service.run_analysis(
        collect_creation_snapshots=True,
    )

    assert len(result.creation_snapshots) == 1

    snapshot = result.creation_snapshots[0]

    assert len(snapshot.supporting_incident_sys_ids) == 5

    assert incidents[5]["sys_id"] not in snapshot.supporting_incident_sys_ids

    assert snapshot.evidence_fingerprint == (
        ProblemCreationContract.build_evidence_fingerprint(retained_incidents)
    )


# ============================================================
# Creation-Specific Validation
# ============================================================


def test_creation_constraint_failure_preserves_diagnostics() -> None:

    incidents = build_incidents(
        short_description="x" * 161,
    )

    service = build_service(
        groups=[incidents],
        analyses=[build_analysis(incidents)],
    )

    result = service.run_analysis(
        collect_creation_snapshots=True,
    )

    assert len(result.analyses) == 1
    assert len(result.problems_identified) == 1

    assert result.creation_snapshots == []
    assert result.creation_snapshot_failures == 1


def test_no_patterns_produce_no_snapshots() -> None:

    service = build_service(
        groups=[],
        analyses=[],
    )

    result = service.run_analysis(
        collect_creation_snapshots=True,
    )

    assert result.recurring_patterns_found == 0
    assert result.creation_snapshots == []
    assert result.creation_snapshot_failures == 0
    assert result.problems_created == 0
