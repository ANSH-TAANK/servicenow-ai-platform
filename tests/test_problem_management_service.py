"""
Problem Management Application Service Integration Tests

Purpose:
- Validate pattern detector integration.
- Validate Problem candidate construction.
- Validate duplicate Problem prevention.
- Validate RCA provider integration.
- Validate ServiceNow reference handling.
- Validate dry-run safety.

External ServiceNow and AI providers are mocked.
Actual application and pattern detection logic is executed.
"""

from unittest.mock import Mock

import pytest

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
