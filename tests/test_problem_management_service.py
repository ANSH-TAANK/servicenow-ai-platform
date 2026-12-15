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

from app.application.problem.requests import ProblemAnalysisRequest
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
):

    servicenow_service.get_historical_incidents.return_value = related_incidents

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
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
    )

    response = service.run_analysis(analysis_request)

    assert response.recurring_patterns_found == 1
    assert response.problems_identified == []
    assert response.problems_created == 0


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
# Test 7 - Duplicate Problem Skips RCA
# ============================================================


def test_duplicate_problem_skips_rca(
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
    assert response.analyses == []

    rca_provider.analyze.assert_not_called()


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
    assert len(response.problems_identified) == 1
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
):

    servicenow_service.get_historical_incidents.return_value = related_incidents

    service = ProblemManagementService(
        servicenow_service=servicenow_service,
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
