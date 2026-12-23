"""
Problem Management Application Service Integration Tests

Purpose:
- Validate pattern detector integration.
- Validate Problem candidate construction.
- Validate advanced duplicate Problem screening and semantic dependency wiring.
- Validate RCA provider integration.
- Validate ServiceNow reference handling.
- Validate dry-run safety.

External ServiceNow and AI providers are mocked.
Actual application and pattern detection logic is executed.
"""

from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import Mock, patch

import pytest

from app.application.problem.duplicate_detector import (
    DuplicateDecision,
    DuplicateDetectionResult,
    ProblemDuplicateDetector,
)
from app.application.problem.embedding_orchestrator import (
    EmbeddingOrchestrator,
    EmbeddingResult,
)
from app.application.problem.hybrid_pattern_detector import (
    HybridIncidentPatternDetector,
)
from app.application.problem.pattern_detector import IncidentPatternDetector
from app.application.problem.requests import ProblemAnalysisRequest
from app.application.problem.resilient_pattern_detector import (
    ResilientIncidentPatternDetector,
)
from app.application.problem.service import ProblemManagementService
from app.domain.problem.entities import RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, RCAStatus
from app.exceptions.ai import AIProviderUnavailableError
from app.infrastructure.servicenow.problem_service import ServiceNowProblemService

# ============================================================
# Test Data Factory
# ============================================================


def make_incident(
    incident_id: int,
    short_description: str = ("Database connection pool exhausted"),
    description: str = (
        "Production database connection pool exhausted "
        "because of unoptimized reporting queries."
    ),
    close_notes: str = (
        "Optimized reporting queries and restored " "database connection pool."
    ),
) -> dict:

    return {
        "sys_id": f"{incident_id:032x}",
        "number": f"INC{incident_id:07d}",
        "short_description": short_description,
        "description": description,
        "close_notes": close_notes,
        "category": "database",
        "subcategory": "sql server",
        "assignment_group": "database_support",
        "cmdb_ci": "production_database",
        "business_service": "payment_service",
        "u_created_from": "fastapi_ai_platform",
        "state": "6",
    }


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def related_incidents() -> list[dict]:

    return [make_incident(i) for i in range(1, 6)]


@pytest.fixture
def servicenow_service():

    service = Mock(spec=ServiceNowProblemService)

    service.get_historical_incidents.return_value = []
    service.get_existing_problems.return_value = []

    return service


@pytest.fixture
def analysis_request():

    return ProblemAnalysisRequest(
        lookback_days=90,
        minimum_incidents=5,
        batch_size=100,
        dry_run=True,
    )


@pytest.fixture
def rca_provider(related_incidents):

    provider = Mock(spec=["analyze"])

    provider.analyze.return_value = RCAAnalysis(
        status=RCAStatus.COMPLETED,
        outcome=AnalysisOutcome.ROOT_CAUSE_IDENTIFIED,
        root_cause=(
            "Unoptimized reporting queries exhausted " "the database connection pool."
        ),
        cause_notes=(
            "Supporting incidents indicate recurring "
            "database connection exhaustion during reporting."
        ),
        workaround=("Temporarily suspend resource-intensive " "reporting queries."),
        fix_recommendation=(
            "Optimize reporting queries and configure "
            "appropriate database connection pool limits."
        ),
        confidence=0.90,
        evidence_incident_sys_ids=[
            incident["sys_id"] for incident in related_incidents
        ],
    )

    return provider


# ============================================================
# Test 1 - No Historical Incidents
# ============================================================


def test_no_historical_incidents(
    servicenow_service,
    analysis_request,
):

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
    )

    response = service.run_analysis(analysis_request)

    assert response.incidents_analyzed == 0
    assert response.recurring_patterns_found == 0
    assert response.problems_identified == []
    assert response.analyses == []


# ============================================================
# Test 2 - Five Related Incidents
# ============================================================


def test_five_related_incidents_create_candidate(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):

    servicenow_service.get_historical_incidents.return_value = related_incidents

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    )

    response = service.run_analysis(analysis_request)

    assert response.incidents_analyzed == 5
    assert response.recurring_patterns_found == 1
    assert len(response.problems_identified) == 1

    candidate = response.problems_identified[0]

    assert candidate.short_description == ("Database connection pool exhausted")

    assert candidate.description == (
        "Recurring incident pattern identified from " "5 supporting incidents."
    )

    assert candidate.servicenow_sys_id is None
    assert candidate.servicenow_number is None


# ============================================================
# Test 3 - Four Related Incidents
# ============================================================


def test_four_incidents_do_not_create_candidate(
    servicenow_service,
    analysis_request,
    related_incidents,
):

    servicenow_service.get_historical_incidents.return_value = related_incidents[:4]

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
    )

    response = service.run_analysis(analysis_request)

    assert response.incidents_analyzed == 4
    assert response.recurring_patterns_found == 0
    assert response.problems_identified == []


# ============================================================
# Test 4 - Five Unrelated Incidents
# ============================================================


def test_unrelated_incidents_do_not_create_candidate(
    servicenow_service,
    analysis_request,
):

    descriptions = [
        "Database connection failure",
        "Printer paper jam",
        "VPN authentication rejected",
        "Laptop battery damaged",
        "Mailbox storage exceeded",
    ]

    incidents = [
        make_incident(
            incident_id=i,
            short_description=text,
            description=text,
            close_notes="",
        )
        for i, text in enumerate(descriptions, start=1)
    ]

    servicenow_service.get_historical_incidents.return_value = incidents

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
    )

    response = service.run_analysis(analysis_request)

    assert response.incidents_analyzed == 5
    assert response.recurring_patterns_found == 0
    assert response.problems_identified == []


# ============================================================
# Test 5 - Existing Problem Duplicate Prevention
# ============================================================


def test_existing_problem_is_not_duplicated(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):

    servicenow_service.get_historical_incidents.return_value = related_incidents

    servicenow_service.get_existing_problems.return_value = [
        {
            "sys_id": "existing_problem_sys_id",
            "number": "PRB0000001",
            "short_description": ("DATABASE CONNECTION POOL EXHAUSTED"),
        }
    ]

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    )

    response = service.run_analysis(analysis_request)

    assert response.recurring_patterns_found == 1
    assert response.problems_identified == []
    assert response.problems_created == 0

    rca_provider.analyze.assert_called_once()
    assert len(response.analyses) == 1


# ============================================================
# Test 6 - RCA Provider Invocation
# ============================================================


def test_rca_provider_is_invoked(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):

    servicenow_service.get_historical_incidents.return_value = related_incidents

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    )

    response = service.run_analysis(analysis_request)

    assert len(response.problems_identified) == 1
    assert len(response.analyses) == 1

    rca_provider.analyze.assert_called_once()

    call_arguments = rca_provider.analyze.call_args.kwargs

    assert call_arguments["problem"] == (response.problems_identified[0])

    assert {incident["sys_id"] for incident in call_arguments["incidents"]} == {
        incident["sys_id"] for incident in related_incidents
    }

    analysis = response.analyses[0]

    assert analysis.status == RCAStatus.COMPLETED

    assert analysis.outcome == (AnalysisOutcome.ROOT_CAUSE_IDENTIFIED)

    assert analysis.confidence == pytest.approx(0.90)

    assert analysis.root_cause is not None
    assert analysis.workaround is not None
    assert analysis.fix_recommendation is not None

    assert set(analysis.evidence_incident_sys_ids) == {
        incident["sys_id"] for incident in related_incidents
    }


# ============================================================
# Test 7 - Duplicate Problem Rejected After RCA
# ============================================================


def test_duplicate_problem_is_rejected_after_rca(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):

    servicenow_service.get_historical_incidents.return_value = related_incidents

    servicenow_service.get_existing_problems.return_value = [
        {
            "sys_id": "existing_problem_sys_id",
            "number": "PRB0000001",
            "short_description": ("Database connection pool exhausted"),
        }
    ]

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    )

    response = service.run_analysis(analysis_request)

    assert response.recurring_patterns_found == 1
    assert response.problems_identified == []
    assert len(response.analyses) == 1

    rca_provider.analyze.assert_called_once()


# ============================================================
# Test 8 - RCA Provider Failure Handling
# ============================================================


def test_rca_failure_does_not_break_workflow(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):

    servicenow_service.get_historical_incidents.return_value = related_incidents

    rca_provider.analyze.side_effect = RuntimeError("Simulated RCA provider failure")

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    )

    response = service.run_analysis(analysis_request)

    assert response.incidents_analyzed == 5
    assert response.recurring_patterns_found == 1
    assert response.problems_identified == []
    assert response.analyses == []
    assert response.problems_created == 0
    assert response.dry_run is True

    rca_provider.analyze.assert_called_once()


# ============================================================
# Test 9 - Supporting Incident IDs
# ============================================================


def test_supporting_incident_ids_are_preserved(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):

    servicenow_service.get_historical_incidents.return_value = related_incidents

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    )

    response = service.run_analysis(analysis_request)

    candidate = response.problems_identified[0]

    expected_ids = {incident["sys_id"] for incident in related_incidents}

    assert len(candidate.supporting_incident_sys_ids) == 5

    assert set(candidate.supporting_incident_sys_ids) == expected_ids


# ============================================================
# Test 10 - Shared ServiceNow Reference Mapping
# ============================================================


def test_shared_servicenow_references_are_mapped(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):

    # Simulate mixed ServiceNow reference formats.
    related_incidents[0]["cmdb_ci"] = {
        "link": "https://example.com/api/now/table/cmdb_ci/123",
        "value": "production_database",
    }

    related_incidents[1]["business_service"] = {
        "link": "https://example.com/api/now/table/cmdb_ci_service/456",
        "value": "payment_service",
    }

    servicenow_service.get_historical_incidents.return_value = related_incidents

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    )

    response = service.run_analysis(analysis_request)

    candidate = response.problems_identified[0]

    assert candidate.category == "database"

    assert candidate.configuration_item == ("production_database")

    assert candidate.business_service == ("payment_service")


# ============================================================
# Test 11 - Reject Live Execution
# ============================================================


def test_live_execution_is_rejected(
    servicenow_service,
    rca_provider,
):

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    )

    with pytest.raises(
        ValueError,
        match="Live Problem creation is not implemented",
    ):

        service.run_analysis(
            ProblemAnalysisRequest(
                lookback_days=90,
                minimum_incidents=5,
                batch_size=100,
                dry_run=False,
            )
        )

    servicenow_service.get_historical_incidents.assert_not_called()
    servicenow_service.get_existing_problems.assert_not_called()
    rca_provider.analyze.assert_not_called()


# ============================================================
# Test 12 - Dry-Run Safety
# ============================================================


def test_dry_run_does_not_create_records(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):

    servicenow_service.get_historical_incidents.return_value = related_incidents

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    )

    response = service.run_analysis(analysis_request)

    assert response.dry_run is True
    assert response.problems_created == 0

    assert len(response.problems_identified) == 1
    assert len(response.analyses) == 1

    assert response.message is not None
    assert "No ServiceNow records were created" in response.message

    servicenow_service.get_historical_incidents.assert_called_once_with(
        lookback_days=90,
        batch_size=100,
    )

    servicenow_service.get_existing_problems.assert_called_once_with(
        batch_size=100,
    )

    # Verify that the only ServiceNow service calls
    # were the two expected read operations.
    assert [call[0] for call in servicenow_service.mock_calls] == [
        "get_historical_incidents",
        "get_existing_problems",
    ]


# ============================================================
# RCA Evidence Safety Gate Regression Tests
# ============================================================


def test_no_rca_provider_does_not_promote_candidate(
    servicenow_service,
    analysis_request,
    related_incidents,
):
    servicenow_service.get_historical_incidents.return_value = related_incidents
    service = ProblemManagementService(servicenow_service=servicenow_service)
    response = service.run_analysis(analysis_request)
    assert response.recurring_patterns_found == 1
    assert response.problems_identified == []
    assert response.analyses == []
    assert response.problems_created == 0


@pytest.mark.parametrize(
    "scenario",
    [
        "insufficient_count",
        "duplicate_ids",
        "unknown_id",
        "blank_id",
        "whitespace_id",
        "empty_evidence",
        "inconclusive",
        "workaround_only",
        "pending_status",
        "missing_root_cause",
        "placeholder_root_cause",
        "missing_cause_notes",
        "invalid_confidence",
    ],
)
def test_invalid_rca_is_not_promoted(
    scenario,
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):
    servicenow_service.get_historical_incidents.return_value = related_incidents
    analysis = rca_provider.analyze.return_value
    ids = analysis.evidence_incident_sys_ids
    if scenario == "insufficient_count":
        analysis.evidence_incident_sys_ids = ids[:4]
    elif scenario == "duplicate_ids":
        analysis.evidence_incident_sys_ids = ids[:4] + [ids[0]]
    elif scenario == "unknown_id":
        analysis.evidence_incident_sys_ids = ids[:4] + ["unknown_id"]
    elif scenario == "blank_id":
        analysis.evidence_incident_sys_ids = ids[:4] + [""]
    elif scenario == "whitespace_id":
        analysis.evidence_incident_sys_ids = ids[:4] + [ids[4] + " "]
    elif scenario == "empty_evidence":
        analysis.evidence_incident_sys_ids = []
    elif scenario == "inconclusive":
        analysis.status = RCAStatus.INCONCLUSIVE
        analysis.outcome = AnalysisOutcome.INSUFFICIENT_EVIDENCE
        analysis.root_cause = None
    elif scenario == "workaround_only":
        analysis.outcome = AnalysisOutcome.WORKAROUND_IDENTIFIED
        analysis.root_cause = None
    elif scenario == "pending_status":
        analysis.status = RCAStatus.PENDING
    elif scenario == "missing_root_cause":
        analysis.root_cause = None
    elif scenario == "placeholder_root_cause":
        analysis.root_cause = "Identified root cause"
    elif scenario == "missing_cause_notes":
        analysis.cause_notes = " "
    elif scenario == "invalid_confidence":
        analysis.confidence = 1.5
    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    )
    response = service.run_analysis(analysis_request)
    assert response.recurring_patterns_found == 1
    assert response.problems_identified == []
    assert response.analyses == [analysis]
    assert response.problems_created == 0
    rca_provider.analyze.assert_called_once()


def test_candidate_rebuilt_from_retained_evidence(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):
    excluded = make_incident(6)
    excluded["cmdb_ci"] = "different_database"
    incidents = related_incidents + [excluded]
    servicenow_service.get_historical_incidents.return_value = incidents
    detector = Mock(spec=["detect_patterns"])
    detector.detect_patterns.return_value = [incidents]
    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        pattern_detector=detector,
    )
    response = service.run_analysis(analysis_request)
    assert len(response.problems_identified) == 1
    candidate = response.problems_identified[0]
    assert candidate.supporting_incident_sys_ids == [
        i["sys_id"] for i in related_incidents
    ]
    assert candidate.configuration_item == "production_database"
    assert (
        candidate.description
        == "Recurring incident pattern identified from 5 supporting incidents."
    )
    original = rca_provider.analyze.call_args.kwargs["problem"]
    assert len(original.supporting_incident_sys_ids) == 6
    assert original.configuration_item is None
    rca_provider.analyze.assert_called_once()
    assert response.problems_created == 0


def test_requested_threshold_is_enforced_after_rca(
    servicenow_service,
    related_incidents,
    rca_provider,
):
    incidents = related_incidents + [make_incident(6)]
    servicenow_service.get_historical_incidents.return_value = incidents
    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    )
    response = service.run_analysis(
        ProblemAnalysisRequest(
            lookback_days=90,
            minimum_incidents=6,
            batch_size=100,
            dry_run=True,
        )
    )
    assert response.recurring_patterns_found == 1
    assert response.problems_identified == []
    assert len(response.analyses) == 1


def test_duplicate_source_ids_are_rejected(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):
    incidents = related_incidents + [related_incidents[0].copy()]
    servicenow_service.get_historical_incidents.return_value = incidents
    detector = Mock(spec=["detect_patterns"])
    detector.detect_patterns.return_value = [incidents]
    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        pattern_detector=detector,
    )
    response = service.run_analysis(analysis_request)
    assert response.recurring_patterns_found == 1
    assert response.problems_identified == []
    assert len(response.analyses) == 1


def test_default_pattern_detector_is_preserved(
    servicenow_service,
):
    service = ProblemManagementService(
        servicenow_service=servicenow_service,
    )

    assert isinstance(
        service._pattern_detector,
        IncidentPatternDetector,
    )


def test_resilient_detector_integration(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):
    servicenow_service.get_historical_incidents.return_value = related_incidents

    hybrid_detector = Mock(
        spec=HybridIncidentPatternDetector,
    )

    hybrid_detector.detect_patterns.return_value = [related_incidents]

    deterministic_detector = Mock(
        spec=IncidentPatternDetector,
    )

    resilient_detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid_detector,
        deterministic_detector=deterministic_detector,
    )

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        pattern_detector=resilient_detector,
    )

    response = service.run_analysis(analysis_request)

    assert response.incidents_analyzed == 5
    assert response.recurring_patterns_found == 1
    assert len(response.problems_identified) == 1
    assert len(response.analyses) == 1
    assert response.problems_created == 0
    assert response.dry_run is True

    hybrid_detector.detect_patterns.assert_called_once_with(
        incidents=related_incidents,
        minimum_incidents=5,
    )

    deterministic_detector.detect_patterns.assert_not_called()

    rca_provider.analyze.assert_called_once()


def test_resilient_detector_fallback_integration(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):
    servicenow_service.get_historical_incidents.return_value = related_incidents

    deterministic_detector = Mock(
        spec=IncidentPatternDetector,
        wraps=IncidentPatternDetector(),
    )

    resilient_detector = ResilientIncidentPatternDetector(
        hybrid_detector=None,
        deterministic_detector=deterministic_detector,
    )

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        pattern_detector=resilient_detector,
    )

    response = service.run_analysis(analysis_request)

    assert response.incidents_analyzed == 5
    assert response.recurring_patterns_found == 1
    assert len(response.problems_identified) == 1
    assert len(response.analyses) == 1
    assert response.problems_created == 0
    assert response.dry_run is True

    deterministic_detector.detect_patterns.assert_called_once_with(
        incidents=related_incidents,
        minimum_incidents=5,
    )

    rca_provider.analyze.assert_called_once()


def test_empty_hybrid_result_does_not_trigger_fallback(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):
    servicenow_service.get_historical_incidents.return_value = related_incidents

    hybrid_detector = Mock(
        spec=HybridIncidentPatternDetector,
    )

    hybrid_detector.detect_patterns.return_value = []

    deterministic_detector = Mock(
        spec=IncidentPatternDetector,
    )

    resilient_detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid_detector,
        deterministic_detector=deterministic_detector,
    )

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        pattern_detector=resilient_detector,
    )

    response = service.run_analysis(analysis_request)

    assert response.incidents_analyzed == 5
    assert response.recurring_patterns_found == 0
    assert response.problems_identified == []
    assert response.analyses == []
    assert response.problems_created == 0
    assert response.dry_run is True

    hybrid_detector.detect_patterns.assert_called_once_with(
        incidents=related_incidents,
        minimum_incidents=5,
    )

    deterministic_detector.detect_patterns.assert_not_called()

    rca_provider.analyze.assert_not_called()


# ============================================================
# Advanced Duplicate Screening Integration
# ============================================================


def test_default_advanced_duplicate_detector_is_preserved(servicenow_service):
    service = ProblemManagementService(servicenow_service=servicenow_service)

    detector = service._duplicate_detector
    assert isinstance(detector, ProblemDuplicateDetector)
    assert detector._embedding_orchestrator is None


@pytest.mark.parametrize(
    "decision, promoted, message_fragment",
    [
        (DuplicateDecision.DISTINCT, True, "1 distinct"),
        (DuplicateDecision.DUPLICATE, False, "1 duplicate"),
        (DuplicateDecision.REQUIRES_REVIEW, False, "1 require review"),
    ],
)
def test_injected_duplicate_decision_controls_promotion(
    decision,
    promoted,
    message_fragment,
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):
    servicenow_service.get_historical_incidents.return_value = related_incidents

    detector = Mock(spec=ProblemDuplicateDetector)
    detector.detect_duplicate.return_value = DuplicateDetectionResult(
        decision=decision,
        reasons=["Synthetic screening decision."],
    )

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        duplicate_detector=detector,
    )
    response = service.run_analysis(analysis_request)

    assert service._duplicate_detector is detector
    assert len(response.problems_identified) == int(promoted)
    assert response.analyses == [rca_provider.analyze.return_value]
    assert response.problems_created == 0
    assert response.dry_run is True
    assert response.message is not None
    assert message_fragment in response.message
    detector.detect_duplicate.assert_called_once()


def test_duplicate_screening_receives_rebuilt_candidate_and_retained_evidence(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):
    # The first cluster member is an outlier, excluded by the RCA.
    # Its different CI and missing Problem association must not leak
    # into the rebuilt candidate or retained comparison evidence.
    excluded = make_incident(6, short_description="Unrelated cluster member")
    excluded["cmdb_ci"] = "different_database"
    excluded["problem_id"] = "a" * 32

    incidents = [excluded, *related_incidents]
    existing_problems = [
        {
            "sys_id": "b" * 32,
            "short_description": "Printer paper jam",
            "cause_notes": "Damaged mechanical roller",
            "state": "103",
        }
    ]

    servicenow_service.get_historical_incidents.return_value = incidents
    servicenow_service.get_existing_problems.return_value = existing_problems

    pattern_detector = Mock(spec=["detect_patterns"])
    pattern_detector.detect_patterns.return_value = [incidents]

    duplicate_detector = Mock(spec=ProblemDuplicateDetector)
    duplicate_detector.detect_duplicate.return_value = DuplicateDetectionResult(
        decision=DuplicateDecision.DISTINCT,
        reasons=["Validated retained candidate is distinct."],
    )

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        pattern_detector=pattern_detector,
        duplicate_detector=duplicate_detector,
    )

    response = service.run_analysis(analysis_request)
    assert len(response.problems_identified) == 1

    candidate = response.problems_identified[0]
    assert candidate.short_description == related_incidents[0]["short_description"]
    assert candidate.configuration_item == "production_database"
    assert candidate.supporting_incident_sys_ids == [
        incident["sys_id"] for incident in related_incidents
    ]

    original_candidate = rca_provider.analyze.call_args.kwargs["problem"]
    assert original_candidate.short_description == "Unrelated cluster member"
    assert original_candidate.configuration_item is None

    duplicate_detector.detect_duplicate.assert_called_once_with(
        candidate=candidate,
        analysis=rca_provider.analyze.return_value,
        supporting_incidents=related_incidents,
        existing_problems=existing_problems,
    )


def test_invalid_rca_never_reaches_duplicate_screening(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):
    servicenow_service.get_historical_incidents.return_value = related_incidents
    analysis = rca_provider.analyze.return_value
    analysis.evidence_incident_sys_ids = analysis.evidence_incident_sys_ids[:4]
    detector = Mock(spec=ProblemDuplicateDetector)

    response = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        duplicate_detector=detector,
    ).run_analysis(analysis_request)

    assert response.problems_identified == []
    assert response.analyses == [analysis]
    detector.detect_duplicate.assert_not_called()


def test_no_rca_provider_never_reaches_duplicate_screening(
    servicenow_service, analysis_request, related_incidents
):
    servicenow_service.get_historical_incidents.return_value = related_incidents
    detector = Mock(spec=ProblemDuplicateDetector)

    response = ProblemManagementService(
        servicenow_service=servicenow_service,
        duplicate_detector=detector,
    ).run_analysis(analysis_request)

    assert response.problems_identified == []
    assert response.analyses == []
    detector.detect_duplicate.assert_not_called()


@pytest.mark.parametrize("bad_result", [None, object()])
def test_invalid_duplicate_result_fails_closed(
    bad_result,
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):
    servicenow_service.get_historical_incidents.return_value = related_incidents
    detector = Mock(spec=ProblemDuplicateDetector)
    detector.detect_duplicate.return_value = bad_result

    response = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        duplicate_detector=detector,
    ).run_analysis(analysis_request)

    assert response.problems_identified == []
    assert response.analyses == [rca_provider.analyze.return_value]
    assert response.message is not None
    assert "1 failed" in response.message
    assert response.problems_created == 0


def test_malformed_duplicate_decision_fails_closed(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):
    servicenow_service.get_historical_incidents.return_value = related_incidents
    malformed = DuplicateDetectionResult(
        decision=DuplicateDecision.DISTINCT,
        reasons=["Intentionally malformed decision in test."],
    )
    # Simulate an injected detector violating its runtime result contract.
    object.__setattr__(malformed, "decision", "distinct")
    detector = Mock(spec=ProblemDuplicateDetector)
    detector.detect_duplicate.return_value = malformed

    response = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        duplicate_detector=detector,
    ).run_analysis(analysis_request)

    assert response.problems_identified == []
    assert response.message is not None
    assert "1 failed" in response.message
    assert response.problems_created == 0


def test_duplicate_screening_failure_does_not_break_other_candidates(
    servicenow_service,
    analysis_request,
    related_incidents,
    rca_provider,
):
    second_group = [make_incident(i) for i in range(6, 11)]
    servicenow_service.get_historical_incidents.return_value = [
        *related_incidents,
        *second_group,
    ]

    pattern_detector = Mock(spec=["detect_patterns"])
    pattern_detector.detect_patterns.return_value = [related_incidents, second_group]

    first_analysis = rca_provider.analyze.return_value
    second_analysis = replace(
        first_analysis,
        evidence_incident_sys_ids=[incident["sys_id"] for incident in second_group],
    )
    rca_provider.analyze.side_effect = [first_analysis, second_analysis]

    detector = Mock(spec=ProblemDuplicateDetector)
    detector.detect_duplicate.side_effect = [
        RuntimeError("Synthetic duplicate screening failure."),
        DuplicateDetectionResult(
            decision=DuplicateDecision.DISTINCT,
            reasons=["Second comparison succeeded."],
        ),
    ]

    response = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        pattern_detector=pattern_detector,
        duplicate_detector=detector,
    ).run_analysis(analysis_request)

    assert len(response.problems_identified) == 1
    assert response.problems_identified[0].supporting_incident_sys_ids == [
        incident["sys_id"] for incident in second_group
    ]
    assert response.analyses == [first_analysis, second_analysis]
    assert response.message is not None
    assert "1 failed" in response.message
    assert detector.detect_duplicate.call_count == 2
    assert response.problems_created == 0


def test_real_duplicate_screening_blocks_exact_active_problem(
    servicenow_service, analysis_request, related_incidents, rca_provider
):
    servicenow_service.get_historical_incidents.return_value = related_incidents
    servicenow_service.get_existing_problems.return_value = [
        {
            "sys_id": "a" * 32,
            "number": "PRB0000001",
            "short_description": related_incidents[0]["short_description"],
            "cause_notes": rca_provider.analyze.return_value.root_cause,
            "cmdb_ci": related_incidents[0]["cmdb_ci"],
            "business_service": related_incidents[0]["business_service"],
            "category": related_incidents[0]["category"],
            "state": "103",
        }
    ]

    response = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    ).run_analysis(analysis_request)

    assert response.problems_identified == []
    assert response.message is not None
    assert "1 duplicate" in response.message
    assert len(response.analyses) == 1
    assert response.problems_created == 0


def test_real_duplicate_screening_blocks_missing_linked_problem(
    servicenow_service, analysis_request, related_incidents, rca_provider
):
    related_incidents[0]["problem_id"] = {"value": "a" * 32}
    servicenow_service.get_historical_incidents.return_value = related_incidents

    response = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    ).run_analysis(analysis_request)

    assert response.problems_identified == []
    assert response.message is not None
    assert "1 require review" in response.message
    assert len(response.analyses) == 1


def test_real_semantic_duplicate_review_blocks_candidate(
    servicenow_service, analysis_request, related_incidents, rca_provider
):
    # No shared lexical tokens or CI across the two Problem records.
    # Only controlled semantic evidence should escalate this comparison.
    existing_problem = {
        "sys_id": "a" * 32,
        "short_description": "SQL sessions unavailable",
        "cause_notes": "Inefficient analytics jobs depleted session capacity",
        "category": "database",
        "state": "103",
    }

    servicenow_service.get_historical_incidents.return_value = related_incidents
    servicenow_service.get_existing_problems.return_value = [existing_problem]

    baseline = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
    ).run_analysis(analysis_request)
    assert len(baseline.problems_identified) == 1

    orchestrator = Mock(spec=EmbeddingOrchestrator)
    orchestrator.embed.return_value = EmbeddingResult(
        provider_name="ollama",
        model_name="nomic-embed-text",
        embeddings=[
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
            [0.99, 0.0, 0.1],
            [0.0, 0.99, 0.1],
        ],
    )

    response = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        duplicate_detector=ProblemDuplicateDetector(
            embedding_orchestrator=orchestrator
        ),
    ).run_analysis(analysis_request)

    assert response.problems_identified == []
    assert response.message is not None
    assert "1 require review" in response.message
    assert len(response.analyses) == 1
    assert response.problems_created == 0

    orchestrator.embed.assert_called_once_with(
        [
            related_incidents[0]["short_description"],
            rca_provider.analyze.return_value.root_cause,
            existing_problem["short_description"],
            existing_problem["cause_notes"],
        ]
    )


def test_semantic_outage_blocks_otherwise_distinct_candidate(
    servicenow_service, analysis_request, related_incidents, rca_provider
):
    servicenow_service.get_historical_incidents.return_value = related_incidents
    servicenow_service.get_existing_problems.return_value = [
        {
            "sys_id": "a" * 32,
            "short_description": "Printer paper jam",
            "cause_notes": "Damaged mechanical roller",
            "category": "hardware",
            "state": "103",
        }
    ]

    orchestrator = Mock(spec=EmbeddingOrchestrator)
    orchestrator.embed.side_effect = AIProviderUnavailableError(
        "Synthetic embedding outage."
    )

    response = ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_provider,
        duplicate_detector=ProblemDuplicateDetector(
            embedding_orchestrator=orchestrator
        ),
    ).run_analysis(analysis_request)

    assert response.problems_identified == []
    assert response.message is not None
    assert "1 require review" in response.message
    assert response.message is not None
    assert "0 failed" in response.message
    assert len(response.analyses) == 1
    assert response.problems_created == 0
    orchestrator.embed.assert_called_once()


# ============================================================
# Problem Management Dependency Wiring
# ============================================================


@pytest.mark.parametrize("embedding_enabled", [True, False])
def test_problem_dependencies_share_embedding_orchestrator(embedding_enabled):
    # Import here so existing service-only unit tests need not initialize
    # API dependencies. Patch all factories before calling the dependency.
    from app.api.dependencies import problem as problem_dependencies

    orchestrator = Mock(spec=EmbeddingOrchestrator)
    mock_settings = SimpleNamespace(
        ai=SimpleNamespace(
            embedding_enabled=embedding_enabled,
            problem_causal_detection_enabled=False,
        )
    )

    with (
        patch.object(problem_dependencies, "settings", mock_settings),
        patch.object(problem_dependencies, "get_servicenow_client"),
        patch.object(problem_dependencies, "get_rca_providers", return_value=[Mock()]),
        patch.object(
            problem_dependencies,
            "get_embedding_orchestrator",
            return_value=orchestrator,
        ) as factory,
    ):
        service = problem_dependencies.get_problem_management_service()

    pattern_detector = service._pattern_detector
    duplicate_detector = service._duplicate_detector

    assert isinstance(pattern_detector, ResilientIncidentPatternDetector)
    assert isinstance(duplicate_detector, ProblemDuplicateDetector)

    if embedding_enabled:
        factory.assert_called_once_with(batch_size=32)
        hybrid_detector = pattern_detector._hybrid_detector
        assert isinstance(hybrid_detector, HybridIncidentPatternDetector)
        assert hybrid_detector._embedding_orchestrator is orchestrator
        assert duplicate_detector._embedding_orchestrator is orchestrator
    else:
        factory.assert_not_called()
        assert pattern_detector._hybrid_detector is None
        assert duplicate_detector._embedding_orchestrator is None

    assert isinstance(pattern_detector._deterministic_detector, IncidentPatternDetector)
    orchestrator.embed.assert_not_called()


@pytest.mark.parametrize("embedding_enabled", [True, False])
def test_standalone_problem_dependency_helpers(embedding_enabled):
    from app.api.dependencies import problem as problem_dependencies

    orchestrator = Mock(spec=EmbeddingOrchestrator)
    mock_settings = SimpleNamespace(
        ai=SimpleNamespace(
            embedding_enabled=embedding_enabled,
            problem_causal_detection_enabled=False,
        )
    )

    with (
        patch.object(problem_dependencies, "settings", mock_settings),
        patch.object(
            problem_dependencies,
            "get_embedding_orchestrator",
            return_value=orchestrator,
        ) as factory,
    ):
        pattern_detector = problem_dependencies.get_problem_pattern_detector()
        duplicate_detector = problem_dependencies.get_problem_duplicate_detector()

    assert isinstance(
        pattern_detector,
        ResilientIncidentPatternDetector,
    )

    if embedding_enabled:
        assert factory.call_count == 2
        hybrid_detector = pattern_detector._hybrid_detector
        assert isinstance(hybrid_detector, HybridIncidentPatternDetector)
        assert hybrid_detector._embedding_orchestrator is orchestrator
        assert duplicate_detector._embedding_orchestrator is orchestrator
    else:
        factory.assert_not_called()
        assert pattern_detector._hybrid_detector is None
        assert duplicate_detector._embedding_orchestrator is None


@pytest.mark.parametrize("embedding_enabled", [True, False])
def test_causal_pattern_detector_dependency(embedding_enabled):

    from app.api.dependencies import problem as problem_dependencies

    detector = Mock()

    mock_settings = SimpleNamespace(
        ai=SimpleNamespace(
            embedding_enabled=embedding_enabled,
            problem_causal_detection_enabled=True,
        )
    )

    with (
        patch.object(
            problem_dependencies,
            "settings",
            mock_settings,
        ),
        patch.object(
            problem_dependencies,
            "get_causal_pattern_detector",
            return_value=detector,
        ) as causal_factory,
        patch.object(
            problem_dependencies,
            "get_embedding_orchestrator",
        ) as embedding_factory,
    ):

        result = problem_dependencies.get_problem_pattern_detector()

        assert result is detector

        causal_factory.assert_called_once_with(
            enable_ollama_fallback=False,
        )

        embedding_factory.assert_not_called()
