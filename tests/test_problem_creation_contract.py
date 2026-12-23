"""
Problem Creation Contract Tests

Purpose:
- Verify immutable creation snapshots.
- Validate ServiceNow field constraints.
- Prevent invalid RCA evidence from progressing.
- Detect changes to supporting incident records.

These tests do not access ServiceNow or AI providers.
"""

from dataclasses import FrozenInstanceError, replace
from typing import Any, cast

import pytest

from app.application.problem.creation_contract import ProblemCreationContract
from app.domain.problem.entities import Problem, RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, RCAStatus

# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def incidents() -> list[dict]:
    return [
        {
            "sys_id": f"{i:032x}",
            "number": f"INC{i:07d}",
            "short_description": ("Database authentication failure"),
            "close_notes": ("Rotated expired database credentials."),
            "category": "database",
            "cmdb_ci": "a" * 32,
        }
        for i in range(1, 6)
    ]


@pytest.fixture
def candidate(incidents: list[dict]) -> Problem:
    return Problem(
        short_description="Database authentication failure",
        description="Recurring database authentication failures.",
        category="database",
        business_service="b" * 32,
        configuration_item="a" * 32,
        supporting_incident_sys_ids=[incident["sys_id"] for incident in incidents],
    )


@pytest.fixture
def analysis(incidents: list[dict]) -> RCAAnalysis:
    return RCAAnalysis(
        status=RCAStatus.COMPLETED,
        outcome=AnalysisOutcome.ROOT_CAUSE_IDENTIFIED,
        root_cause="Expired database credentials",
        cause_notes="Credential rotation resolved the incidents.",
        workaround="Temporarily rotate credentials.",
        fix_recommendation="Implement automated credential rotation.",
        confidence=0.95,
        evidence_incident_sys_ids=[incident["sys_id"] for incident in incidents],
    )


# ============================================================
# Successful Snapshot Construction
# ============================================================


def test_valid_snapshot(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
) -> None:

    snapshot = ProblemCreationContract.build_snapshot(
        candidate=candidate,
        analysis=analysis,
        supporting_incidents=incidents,
    )

    assert snapshot.short_description == candidate.short_description
    assert snapshot.description == candidate.description
    assert snapshot.category == candidate.category
    assert snapshot.business_service == candidate.business_service
    assert snapshot.configuration_item == candidate.configuration_item

    assert snapshot.root_cause == analysis.root_cause
    assert snapshot.cause_notes == analysis.cause_notes
    assert snapshot.workaround == analysis.workaround
    assert snapshot.fix_recommendation == analysis.fix_recommendation
    assert snapshot.confidence == analysis.confidence

    assert snapshot.minimum_incidents == 5
    assert len(snapshot.supporting_incident_sys_ids) == 5
    assert len(snapshot.evidence_fingerprint) == 64


def test_snapshot_is_immutable(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
) -> None:

    snapshot = ProblemCreationContract.build_snapshot(
        candidate=candidate,
        analysis=analysis,
        supporting_incidents=incidents,
    )

    with pytest.raises(FrozenInstanceError):
        setattr(snapshot, "confidence", 0.1)


def test_snapshot_is_independent_of_original_objects(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
) -> None:

    snapshot = ProblemCreationContract.build_snapshot(
        candidate=candidate,
        analysis=analysis,
        supporting_incidents=incidents,
    )

    candidate.short_description = "Modified Problem"
    candidate.supporting_incident_sys_ids.clear()

    analysis.root_cause = "Modified root cause"
    analysis.evidence_incident_sys_ids.clear()

    assert snapshot.short_description == ("Database authentication failure")
    assert snapshot.root_cause == "Expired database credentials"
    assert len(snapshot.supporting_incident_sys_ids) == 5


def test_optional_fields_can_be_omitted(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
) -> None:

    snapshot = ProblemCreationContract.build_snapshot(
        candidate=replace(
            candidate,
            category=None,
            business_service=None,
            configuration_item=None,
        ),
        analysis=replace(
            analysis,
            workaround=None,
            fix_recommendation=None,
        ),
        supporting_incidents=incidents,
    )

    assert snapshot.category is None
    assert snapshot.business_service is None
    assert snapshot.configuration_item is None
    assert snapshot.workaround is None
    assert snapshot.fix_recommendation is None


# ============================================================
# Problem Field Validation
# ============================================================


@pytest.mark.parametrize(
    "overrides",
    [
        {"short_description": ""},
        {"short_description": "   "},
        {"short_description": "x" * 161},
        {"description": ""},
        {"description": "   "},
        {"description": "x" * 4001},
        {"category": "x" * 41},
        {"category": ""},
        {"business_service": "invalid"},
        {"business_service": "a" * 31},
        {"configuration_item": "g" * 32},
        {"configuration_item": ""},
        {"configuration_item": "A" * 32},
        {"servicenow_sys_id": "c" * 32},
        {"servicenow_number": "PRB0000001"},
    ],
)
def test_invalid_problem_fields(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
    overrides: dict[str, Any],
) -> None:

    invalid_candidate = replace(
        candidate,
        **overrides,
    )

    with pytest.raises(ValueError):
        ProblemCreationContract.build_snapshot(
            candidate=invalid_candidate,
            analysis=analysis,
            supporting_incidents=incidents,
        )


def test_field_length_boundaries(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
) -> None:

    snapshot = ProblemCreationContract.build_snapshot(
        candidate=replace(
            candidate,
            short_description="x" * 160,
            description="x" * 4000,
            category="x" * 40,
        ),
        analysis=analysis,
        supporting_incidents=incidents,
    )

    assert len(snapshot.short_description) == 160
    assert len(snapshot.description) == 4000
    assert snapshot.category is not None
    assert len(snapshot.category) == 40


# ============================================================
# RCA Validation
# ============================================================


@pytest.mark.parametrize(
    "overrides",
    [
        {"status": RCAStatus.PENDING},
        {"status": RCAStatus.INCONCLUSIVE},
        {"outcome": (AnalysisOutcome.WORKAROUND_IDENTIFIED)},
        {"root_cause": None},
        {"root_cause": "Unknown"},
        {"cause_notes": None},
        {"confidence": -0.1},
        {"confidence": 1.1},
        {"evidence_incident_sys_ids": []},
        {"evidence_incident_sys_ids": ["a" * 32]},
        {"workaround": "x" * 65537},
    ],
)
def test_invalid_rca(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
    overrides: dict[str, Any],
) -> None:

    invalid_analysis = replace(
        analysis,
        **overrides,
    )

    with pytest.raises(ValueError):
        ProblemCreationContract.build_snapshot(
            candidate=candidate,
            analysis=invalid_analysis,
            supporting_incidents=incidents,
        )


# ============================================================
# Minimum Incident Threshold
# ============================================================


@pytest.mark.parametrize(
    "minimum_incidents",
    [True, 0, 4, 5.0, "5", 6],
)
def test_invalid_or_unmet_threshold(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
    minimum_incidents: object,
) -> None:

    with pytest.raises(ValueError):
        ProblemCreationContract.build_snapshot(
            candidate=candidate,
            analysis=analysis,
            supporting_incidents=incidents,
            minimum_incidents=cast(
                int,
                minimum_incidents,
            ),
        )


# ============================================================
# Incident Evidence Integrity
# ============================================================


def test_duplicate_candidate_incident_ids(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
) -> None:

    candidate.supporting_incident_sys_ids.append(
        candidate.supporting_incident_sys_ids[0]
    )

    with pytest.raises(ValueError):
        ProblemCreationContract.build_snapshot(
            candidate=candidate,
            analysis=analysis,
            supporting_incidents=incidents,
        )


def test_missing_supporting_incident(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
) -> None:

    with pytest.raises(ValueError):
        ProblemCreationContract.build_snapshot(
            candidate=candidate,
            analysis=analysis,
            supporting_incidents=incidents[:-1],
        )


def test_duplicate_supporting_records(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
) -> None:

    with pytest.raises(ValueError):
        ProblemCreationContract.build_snapshot(
            candidate=candidate,
            analysis=analysis,
            supporting_incidents=incidents + [incidents[0]],
        )


def test_unknown_rca_evidence_identifier(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
) -> None:

    analysis.evidence_incident_sys_ids[-1] = "e" * 32

    with pytest.raises(ValueError):
        ProblemCreationContract.build_snapshot(
            candidate=candidate,
            analysis=analysis,
            supporting_incidents=incidents,
        )


def test_exact_evidence_match_is_required(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
) -> None:

    extra_incident = {
        **incidents[0],
        "sys_id": f"{6:032x}",
    }

    candidate.supporting_incident_sys_ids.append(extra_incident["sys_id"])

    # RCA still identifies only the original five incidents.
    # The sixth incident must not silently become evidence.

    with pytest.raises(ValueError):
        ProblemCreationContract.build_snapshot(
            candidate=candidate,
            analysis=analysis,
            supporting_incidents=incidents + [extra_incident],
        )


# ============================================================
# Evidence Fingerprint
# ============================================================


def test_fingerprint_is_order_independent(
    incidents: list[dict],
) -> None:

    original = ProblemCreationContract.build_evidence_fingerprint(incidents)

    reordered = ProblemCreationContract.build_evidence_fingerprint(
        list(reversed(incidents))
    )

    assert original == reordered


def test_fingerprint_is_key_order_independent(
    incidents: list[dict],
) -> None:

    reordered = [dict(reversed(list(incident.items()))) for incident in incidents]

    assert ProblemCreationContract.build_evidence_fingerprint(
        incidents
    ) == ProblemCreationContract.build_evidence_fingerprint(reordered)


def test_fingerprint_changes_when_evidence_changes(
    incidents: list[dict],
) -> None:

    original = ProblemCreationContract.build_evidence_fingerprint(incidents)

    incidents[0]["close_notes"] = "Different resolution"

    updated = ProblemCreationContract.build_evidence_fingerprint(incidents)

    assert original != updated


@pytest.mark.parametrize(
    "invalid_id",
    ["", None, 123, True, "invalid", "g" * 32],
)
def test_fingerprint_rejects_invalid_incident_ids(
    incidents: list[dict],
    invalid_id: object,
) -> None:

    incidents[0]["sys_id"] = invalid_id

    with pytest.raises(ValueError):
        ProblemCreationContract.build_evidence_fingerprint(incidents)


def test_fingerprint_rejects_non_json_evidence(
    incidents: list[dict],
) -> None:

    incidents[0]["invalid_value"] = object()

    with pytest.raises(ValueError):
        ProblemCreationContract.build_evidence_fingerprint(incidents)


# ============================================================
# Domain Reconstruction
# ============================================================


def test_domain_reconstruction(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
) -> None:

    snapshot = ProblemCreationContract.build_snapshot(
        candidate=candidate,
        analysis=analysis,
        supporting_incidents=incidents,
    )

    reconstructed_problem = snapshot.to_problem()
    reconstructed_analysis = snapshot.to_rca_analysis()

    assert reconstructed_problem == candidate
    assert reconstructed_analysis == analysis


def test_reconstructed_entities_are_independent(
    candidate: Problem,
    analysis: RCAAnalysis,
    incidents: list[dict],
) -> None:

    snapshot = ProblemCreationContract.build_snapshot(
        candidate=candidate,
        analysis=analysis,
        supporting_incidents=incidents,
    )

    reconstructed_problem = snapshot.to_problem()
    reconstructed_analysis = snapshot.to_rca_analysis()

    reconstructed_problem.supporting_incident_sys_ids.clear()
    reconstructed_analysis.evidence_incident_sys_ids.clear()

    assert len(snapshot.supporting_incident_sys_ids) == 5

    assert len(snapshot.to_problem().supporting_incident_sys_ids) == 5
