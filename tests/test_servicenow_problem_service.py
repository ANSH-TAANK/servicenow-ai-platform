"""
ServiceNow Problem Service Infrastructure Tests

Purpose:
- Validate historical incident query construction.
- Validate incident source and current-state filtering conditions.
- Validate pagination and maximum record limits.
- Validate incident deduplication and sorting.
- Validate existing Problem retrieval.
- Validate invalid response and parameter handling.

The ServiceNow HTTP client is mocked.
No actual ServiceNow records are created or updated.
"""

from unittest.mock import Mock

import pytest

from app.exceptions.servicenow import ServiceNowAPIError
from app.infrastructure.servicenow.client import ServiceNowClient
from app.infrastructure.servicenow.endpoints import INCIDENT, PROBLEM
from app.infrastructure.servicenow.problem_service import ServiceNowProblemService

# ============================================================
# Test Data Factories
# ============================================================


def make_response(result: object) -> Mock:
    """Create a simulated ServiceNow HTTP response."""

    response = Mock()
    response.json.return_value = {"result": result}

    return response


def make_incident(
    incident_id: int,
    updated_on: str = "2026-12-01 10:00:00",
    state: str = "6",
) -> dict:
    """Create a simulated historical incident."""

    return {
        "sys_id": f"{incident_id:032x}",
        "number": f"INC{incident_id:07d}",
        "short_description": "Database connection failure",
        "description": "Production database connection exhausted.",
        "category": "database",
        "subcategory": "sql server",
        "state": state,
        "incident_state": state,
        "u_created_from": "fastapi_ai_platform",
        "resolved_at": "2026-12-01 09:00:00",
        "closed_at": ("2026-12-01 09:30:00" if state == "7" else ""),
        "sys_updated_on": updated_on,
    }


def make_problem(problem_id: int) -> dict:
    """Create a simulated ServiceNow Problem."""

    return {
        "sys_id": f"{problem_id:032x}",
        "number": f"PRB{problem_id:07d}",
        "short_description": "Recurring database connection failure",
        "description": "Recurring database connection exhaustion.",
        "state": "1",
    }


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def client() -> Mock:
    """Provide a mocked ServiceNow HTTP client."""

    mock_client = Mock(spec=ServiceNowClient)
    mock_client.get.return_value = make_response([])

    return mock_client


@pytest.fixture
def service(client: Mock) -> ServiceNowProblemService:
    """Provide the actual infrastructure service."""

    return ServiceNowProblemService(client=client)


# ============================================================
# Test 1 - Incident Source Query
# ============================================================


def test_historical_queries_include_source_filter(
    client: Mock,
    service: ServiceNowProblemService,
):

    service.get_historical_incidents()

    assert client.get.call_count == 2

    for request in client.get.call_args_list:
        arguments = request.kwargs

        assert arguments["endpoint"] == INCIDENT

        query = arguments["params"]["sysparm_query"]

        assert "u_created_from=fastapi_ai_platform" in (query.split("^"))


# ============================================================
# Test 2 - Current-State Query Guard
# ============================================================


def test_historical_queries_include_current_state_guard(
    client: Mock,
    service: ServiceNowProblemService,
):

    service.get_historical_incidents()

    assert client.get.call_count == 2

    for request in client.get.call_args_list:

        query = request.kwargs["params"]["sysparm_query"]

        assert "stateIN6,7" in query.split("^")


# ============================================================
# Test 3 - Resolution Timestamp Query
# ============================================================


def test_resolved_query_contains_timestamp_conditions(
    client: Mock,
    service: ServiceNowProblemService,
):

    service.get_historical_incidents(lookback_days=90)

    query = client.get.call_args_list[0].kwargs["params"]["sysparm_query"]

    assert "resolved_at>=" in query
    assert "resolved_atISNOTEMPTY" in query.split("^")
    assert "ORDERBYDESCresolved_at" in query.split("^")


# ============================================================
# Test 4 - Closure Timestamp Query
# ============================================================


def test_closed_query_contains_timestamp_conditions(
    client: Mock,
    service: ServiceNowProblemService,
):

    service.get_historical_incidents(lookback_days=90)

    query = client.get.call_args_list[1].kwargs["params"]["sysparm_query"]

    assert "closed_at>=" in query
    assert "closed_atISNOTEMPTY" in query.split("^")
    assert "ORDERBYDESCclosed_at" in query.split("^")


# ============================================================
# Test 5 - Historical Incident Pagination
# ============================================================


def test_historical_incident_pagination(
    client: Mock,
    service: ServiceNowProblemService,
):

    client.get.side_effect = [
        make_response(
            [
                make_incident(1),
                make_incident(2),
            ]
        ),
        make_response(
            [
                make_incident(3),
            ]
        ),
        make_response([]),
    ]

    incidents = service.get_historical_incidents(
        batch_size=2,
        max_records=10,
    )

    assert len(incidents) == 3
    assert client.get.call_count == 3

    first_request = client.get.call_args_list[0].kwargs["params"]
    second_request = client.get.call_args_list[1].kwargs["params"]
    third_request = client.get.call_args_list[2].kwargs["params"]

    assert first_request["sysparm_limit"] == "2"
    assert first_request["sysparm_offset"] == "0"

    assert second_request["sysparm_limit"] == "2"
    assert second_request["sysparm_offset"] == "2"

    # The closed incident query starts with a fresh offset.
    assert third_request["sysparm_offset"] == "0"


# ============================================================
# Test 6 - Incident Deduplication
# ============================================================


def test_duplicate_incidents_are_removed(
    client: Mock,
    service: ServiceNowProblemService,
):

    incident_1 = make_incident(1)
    incident_2 = make_incident(2, state="7")
    incident_3 = make_incident(3, state="7")

    client.get.side_effect = [
        make_response([incident_1, incident_2]),
        make_response([incident_2, incident_3]),
    ]

    incidents = service.get_historical_incidents()

    assert len(incidents) == 3

    assert {incident["sys_id"] for incident in incidents} == {
        incident_1["sys_id"],
        incident_2["sys_id"],
        incident_3["sys_id"],
    }


# ============================================================
# Test 7 - Incident Sorting
# ============================================================


def test_incidents_are_sorted_by_latest_update(
    client: Mock,
    service: ServiceNowProblemService,
):

    oldest = make_incident(
        1,
        updated_on="2026-12-01 10:00:00",
    )

    newest = make_incident(
        2,
        updated_on="2026-12-03 10:00:00",
    )

    middle = make_incident(
        3,
        updated_on="2026-12-02 10:00:00",
        state="7",
    )

    client.get.side_effect = [
        make_response([oldest, newest]),
        make_response([middle]),
    ]

    incidents = service.get_historical_incidents()

    assert [incident["sys_id"] for incident in incidents] == [
        newest["sys_id"],
        middle["sys_id"],
        oldest["sys_id"],
    ]


# ============================================================
# Test 8 - Maximum Historical Record Limit
# ============================================================


def test_historical_incidents_respect_max_records(
    client: Mock,
    service: ServiceNowProblemService,
):

    incident_1 = make_incident(
        1,
        updated_on="2026-12-01 10:00:00",
    )

    incident_2 = make_incident(
        2,
        updated_on="2026-12-02 10:00:00",
    )

    incident_3 = make_incident(
        3,
        updated_on="2026-12-03 10:00:00",
        state="7",
    )

    incident_4 = make_incident(
        4,
        updated_on="2026-12-04 10:00:00",
        state="7",
    )

    client.get.side_effect = [
        make_response([incident_1, incident_2]),
        make_response([incident_3, incident_4]),
    ]

    incidents = service.get_historical_incidents(
        batch_size=100,
        max_records=2,
    )

    assert len(incidents) == 2
    assert client.get.call_count == 2

    assert [incident["sys_id"] for incident in incidents] == [
        incident_4["sys_id"],
        incident_3["sys_id"],
    ]

    for request in client.get.call_args_list:

        params = request.kwargs["params"]

        assert params["sysparm_limit"] == "2"


# ============================================================
# Test 9 - Empty Historical Response
# ============================================================


def test_empty_historical_incident_response(
    client: Mock,
    service: ServiceNowProblemService,
):

    incidents = service.get_historical_incidents()

    assert incidents == []
    assert client.get.call_count == 2


# ============================================================
# Test 10 - Invalid Historical Response
# ============================================================


def test_invalid_historical_incident_response(
    client: Mock,
    service: ServiceNowProblemService,
):

    client.get.return_value = make_response({"unexpected": "response"})

    with pytest.raises(
        ServiceNowAPIError,
        match="Invalid historical incident response",
    ):

        service.get_historical_incidents()


# ============================================================
# Test 11 - Invalid Lookback Period
# ============================================================


def test_invalid_lookback_period(
    client: Mock,
    service: ServiceNowProblemService,
):

    with pytest.raises(
        ValueError,
        match="Lookback days must be greater than zero",
    ):

        service.get_historical_incidents(
            lookback_days=0,
        )

    client.get.assert_not_called()


# ============================================================
# Test 12 - Invalid Pagination Parameters
# ============================================================


def test_invalid_pagination_parameters(
    client: Mock,
    service: ServiceNowProblemService,
):

    with pytest.raises(
        ValueError,
        match="Record limits must be greater than zero",
    ):

        service.get_historical_incidents(batch_size=0)

    with pytest.raises(
        ValueError,
        match="Record limits must be greater than zero",
    ):

        service.get_historical_incidents(max_records=0)

    with pytest.raises(
        ValueError,
        match="Record limits must be greater than zero",
    ):

        service.get_existing_problems(batch_size=0)

    with pytest.raises(
        ValueError,
        match="Record limits must be greater than zero",
    ):

        service.get_existing_problems(max_records=0)

    client.get.assert_not_called()


# ============================================================
# Test 13 - Existing Problem Retrieval
# ============================================================


def test_existing_problems_are_retrieved(
    client: Mock,
    service: ServiceNowProblemService,
):

    expected_problems = [
        make_problem(1),
        make_problem(2),
    ]

    client.get.return_value = make_response(expected_problems)

    problems = service.get_existing_problems()

    assert problems == expected_problems

    client.get.assert_called_once()

    arguments = client.get.call_args.kwargs

    assert arguments["endpoint"] == PROBLEM

    params = arguments["params"]

    assert params["sysparm_display_value"] == "false"

    fields = params["sysparm_fields"].split(",")

    assert "sys_id" in fields
    assert "number" in fields
    assert "short_description" in fields
    assert "cause_notes" in fields
    assert "workaround" in fields
    assert "fix_notes" in fields


# ============================================================
# Test 14 - Existing Problem Pagination
# ============================================================


def test_existing_problem_pagination(
    client: Mock,
    service: ServiceNowProblemService,
):

    client.get.side_effect = [
        make_response(
            [
                make_problem(1),
                make_problem(2),
            ]
        ),
        make_response(
            [
                make_problem(3),
            ]
        ),
    ]

    problems = service.get_existing_problems(
        batch_size=2,
        max_records=10,
    )

    assert len(problems) == 3
    assert client.get.call_count == 2

    first_request = client.get.call_args_list[0].kwargs["params"]
    second_request = client.get.call_args_list[1].kwargs["params"]

    assert first_request["sysparm_limit"] == "2"
    assert first_request["sysparm_offset"] == "0"

    assert second_request["sysparm_limit"] == "2"
    assert second_request["sysparm_offset"] == "2"


# ============================================================
# Test 15 - Invalid Existing Problem Response
# ============================================================


def test_invalid_existing_problem_response(
    client: Mock,
    service: ServiceNowProblemService,
):

    client.get.return_value = make_response(None)

    with pytest.raises(
        ServiceNowAPIError,
        match="Invalid existing Problem response",
    ):

        service.get_existing_problems()
