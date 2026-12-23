"""
Tests for Problem Routing Service.

Verify RCA-based assignment, severity selection,
existing assignment protection and remote update verification.

All AI and ServiceNow interactions are mocked.
"""

from types import SimpleNamespace
from unittest.mock import Mock
from uuid import UUID

import pytest

from app.application.problem.routing_service import ProblemRoutingService
from app.infrastructure.servicenow.endpoints import CATEGORY, INCIDENT, PROBLEM

# ============================================================
# Test Constants
# ============================================================


PROBLEM_ID = "a" * 32
GROUP_ID = "b" * 32
AGENT_ID = "c" * 32

INCIDENT_ONE = "d" * 32
INCIDENT_TWO = "e" * 32

PROBLEM_NUMBER = "PRB0000001"

IDEMPOTENCY_KEY = UUID("00000000-0000-4000-8000-000000000001")


# ============================================================
# Test Helpers
# ============================================================


def make_response(result):

    response = Mock()

    response.json.return_value = {
        "result": result,
    }

    return response


def make_incident(
    incident_id,
    *,
    impact="2",
    urgency="2",
    priority="3",
):

    return {
        "sys_id": incident_id,
        "impact": impact,
        "urgency": urgency,
        "priority": priority,
        "state": "6",
        "problem_id": {
            "value": PROBLEM_ID,
        },
        "u_created_from": "fastapi_ai_platform",
    }


# ============================================================
# Routing Test Fixture
# ============================================================


class RoutingCase:

    def __init__(self):

        self.provider = Mock()

        self.client = Mock()

        self.assignment = Mock()

        self.snapshot = Mock()

        self.snapshot.root_cause = (
            "Stale DNS cache retained a retired service endpoint."
        )

        self.snapshot.supporting_incident_sys_ids = (
            INCIDENT_ONE,
            INCIDENT_TWO,
        )

        self.provider.predict.return_value = SimpleNamespace(
            prediction=SimpleNamespace(
                category="network",
                subcategory="dns",
                assignment_group="Network Support",
            ),
        )

        self.assignment.resolve.return_value = SimpleNamespace(
            sys_id=GROUP_ID,
            name="Network Support",
        )

        self.assignment.resolve_assignee.return_value = AGENT_ID

        self.current = {
            "sys_id": PROBLEM_ID,
            "number": PROBLEM_NUMBER,
            "correlation_id": str(IDEMPOTENCY_KEY),
            "state": "101",
            "assignment_group": "",
            "assigned_to": "",
            "category": "",
            "impact": "3",
            "urgency": "3",
            "priority": "5",
            "sys_mod_count": "0",
            "sys_updated_on": "2026-12-23 10:00:00",
        }

        self.updated = {
            **self.current,
            "assignment_group": {
                "value": GROUP_ID,
            },
            "assigned_to": {
                "value": AGENT_ID,
            },
            "category": "network",
            "impact": "2",
            "urgency": "2",
            "priority": "3",
            "sys_mod_count": "1",
            "sys_updated_on": "2026-12-23 10:01:00",
        }

        self.categories = [
            {"value": "hardware"},
            {"value": "network"},
            {"value": "database"},
            {"value": "software"},
        ]

        self.incidents = [
            make_incident(INCIDENT_ONE),
            make_incident(INCIDENT_TWO),
        ]

        self.problem_reads = [
            self.current,
            self.current,
            self.updated,
        ]

        self.client.get.side_effect = self._get

        self.service = ProblemRoutingService(
            provider=self.provider,
            servicenow=self.client,
            assignment_service=self.assignment,
        )

    def _get(self, *, endpoint, params):

        if endpoint == f"{PROBLEM}/{PROBLEM_ID}":

            return make_response(self.problem_reads.pop(0))

        if endpoint == CATEGORY:

            return make_response(self.categories)

        if endpoint == INCIDENT:

            return make_response(self.incidents)

        raise AssertionError(f"Unexpected endpoint: {endpoint}")

    def route(self):

        return self.service.route(
            snapshot=self.snapshot,
            problem_sys_id=PROBLEM_ID,
            problem_number=PROBLEM_NUMBER,
            idempotency_key=IDEMPOTENCY_KEY,
        )


@pytest.fixture
def case():

    return RoutingCase()


# ============================================================
# Successful Routing
# ============================================================


def test_successful_routing(case):

    result = case.route()

    assert result.status == "assigned"

    assert result.assignment_group_sys_id == GROUP_ID

    assert result.assigned_to_sys_id == AGENT_ID

    assert result.category == "network"

    assert result.impact == "2"

    assert result.urgency == "2"

    assert result.priority == "3"

    assert result.error is None

    case.client.patch.assert_called_once_with(
        endpoint=f"{PROBLEM}/{PROBLEM_ID}",
        json={
            "assignment_group": GROUP_ID,
            "assigned_to": AGENT_ID,
            "category": "network",
            "impact": "2",
            "urgency": "2",
        },
    )

    case.client.post.assert_not_called()


def test_routing_uses_documented_root_cause(case):

    case.route()

    request = case.provider.predict.call_args.args[0]

    assert case.snapshot.root_cause in request.issue

    case.assignment.resolve.assert_called_once_with(
        suggested_group="Network Support",
        category="network",
        subcategory="dns",
    )

    case.assignment.resolve_assignee.assert_called_once_with(
        group_sys_id=GROUP_ID,
    )


# ============================================================
# Existing Assignment Protection
# ============================================================


def test_already_assigned_problem_is_preserved(case):

    case.current.update(
        assignment_group=GROUP_ID,
        assigned_to=AGENT_ID,
        category="network",
    )

    result = case.route()

    assert result.status == "already_assigned"

    assert result.assignment_group_sys_id == GROUP_ID

    assert result.assigned_to_sys_id == AGENT_ID

    case.provider.predict.assert_not_called()

    case.client.patch.assert_not_called()


@pytest.mark.parametrize(
    "state",
    ["102", "103", "104", "107"],
)
def test_non_new_problem_requires_review(case, state):

    case.current["state"] = state

    result = case.route()

    assert result.status == "review_required"

    case.provider.predict.assert_not_called()

    case.client.patch.assert_not_called()


def test_independently_assigned_agent_is_preserved(case):

    case.current["assigned_to"] = AGENT_ID

    result = case.route()

    assert result.status == "review_required"

    case.provider.predict.assert_not_called()

    case.client.patch.assert_not_called()


# ============================================================
# Agent Allocation
# ============================================================


def test_group_assignment_without_eligible_agent(case):

    case.assignment.resolve_assignee.return_value = None

    case.updated["assigned_to"] = ""

    result = case.route()

    assert result.status == "assigned"

    assert result.assignment_group_sys_id == GROUP_ID

    assert result.assigned_to_sys_id is None

    payload = case.client.patch.call_args.kwargs["json"]

    assert "assigned_to" not in payload


def test_agent_resolution_failure_preserves_group_routing(case):

    case.assignment.resolve_assignee.side_effect = RuntimeError("Agent lookup failed")

    case.updated["assigned_to"] = ""

    result = case.route()

    assert result.status == "assigned"

    assert result.assigned_to_sys_id is None

    payload = case.client.patch.call_args.kwargs["json"]

    assert "assigned_to" not in payload


def test_invalid_agent_reference_is_not_written(case):

    case.assignment.resolve_assignee.return_value = "invalid-agent-id"

    case.updated["assigned_to"] = ""

    result = case.route()

    assert result.status == "assigned"

    assert result.assigned_to_sys_id is None

    payload = case.client.patch.call_args.kwargs["json"]

    assert "assigned_to" not in payload


def test_invalid_group_reference_blocks_routing(case):

    case.assignment.resolve.return_value.sys_id = "invalid-group-id"

    with pytest.raises(
        ValueError,
        match="Invalid ServiceNow reference",
    ):

        case.route()

    case.client.patch.assert_not_called()


def test_group_resolution_failure_blocks_routing(case):

    case.assignment.resolve.side_effect = RuntimeError("Group resolution failed")

    with pytest.raises(RuntimeError):

        case.route()

    case.client.patch.assert_not_called()


# ============================================================
# Native Category Validation
# ============================================================


def test_unsupported_category_is_not_written(case):

    case.provider.predict.return_value.prediction.category = "unsupported"

    case.updated["category"] = ""

    result = case.route()

    assert result.status == "assigned"

    assert result.category is None

    payload = case.client.patch.call_args.kwargs["json"]

    assert "category" not in payload


def test_existing_category_and_severity_are_preserved(case):

    existing_fields = {
        "category": "software",
        "impact": "1",
        "urgency": "2",
        "priority": "2",
    }

    case.current.update(existing_fields)

    case.updated.update(existing_fields)

    result = case.route()

    assert result.status == "assigned"

    assert result.category == "software"

    assert result.impact == "1"

    assert result.urgency == "2"

    assert result.priority == "2"

    case.client.patch.assert_called_once_with(
        endpoint=f"{PROBLEM}/{PROBLEM_ID}",
        json={
            "assignment_group": GROUP_ID,
            "assigned_to": AGENT_ID,
        },
    )

    # Initial Problem, pre-update verification and readback.
    assert case.client.get.call_count == 3


# ============================================================
# Evidence-Based Severity
# ============================================================


def test_severity_uses_most_severe_supporting_incident(case):

    case.incidents = [
        make_incident(
            INCIDENT_ONE,
            impact="3",
            urgency="1",
            priority="3",
        ),
        make_incident(
            INCIDENT_TWO,
            impact="1",
            urgency="2",
            priority="2",
        ),
    ]

    case.updated.update(
        impact="1",
        urgency="2",
        priority="2",
    )

    result = case.route()

    assert result.impact == "1"

    assert result.urgency == "2"

    assert result.priority == "2"

    payload = case.client.patch.call_args.kwargs["json"]

    # Use impact and urgency from the same historical incident.
    assert payload["impact"] == "1"

    assert payload["urgency"] == "2"

    # ServiceNow calculates priority.
    assert "priority" not in payload


@pytest.mark.parametrize(
    "field,value",
    [
        ("impact", "9"),
        ("urgency", "0"),
        ("priority", "6"),
    ],
)
def test_invalid_severity_blocks_routing(
    case,
    field,
    value,
):

    case.incidents[0][field] = value

    with pytest.raises(
        ValueError,
        match="Invalid incident severity",
    ):

        case.route()

    case.client.patch.assert_not_called()


def test_missing_supporting_incident_blocks_routing(case):

    case.incidents.pop()

    with pytest.raises(
        ValueError,
        match="Supporting incidents are missing",
    ):

        case.route()

    case.client.patch.assert_not_called()


def test_duplicate_incident_response_blocks_routing(case):

    case.incidents.append(make_incident(INCIDENT_ONE))

    with pytest.raises(
        ValueError,
        match="Supporting incident evidence is invalid",
    ):

        case.route()

    case.client.patch.assert_not_called()


@pytest.mark.parametrize(
    "field,value",
    [
        ("problem_id", "f" * 32),
        ("state", "2"),
        ("u_created_from", "external_source"),
        ("sys_id", "f" * 32),
    ],
)
def test_invalid_supporting_evidence_blocks_routing(
    case,
    field,
    value,
):

    case.incidents[0][field] = value

    with pytest.raises(
        ValueError,
        match="Supporting incident evidence is invalid",
    ):

        case.route()

    case.client.patch.assert_not_called()


def test_duplicate_snapshot_incidents_are_rejected(case):

    case.snapshot.supporting_incident_sys_ids = (
        INCIDENT_ONE,
        INCIDENT_ONE,
    )

    with pytest.raises(
        ValueError,
        match="Invalid supporting incident identities",
    ):

        case.route()

    case.client.patch.assert_not_called()


# ============================================================
# Native Problem Identity Verification
# ============================================================


@pytest.mark.parametrize(
    "field,value",
    [
        ("sys_id", "f" * 32),
        ("number", "PRB9999999"),
        ("correlation_id", "different-correlation"),
    ],
)
def test_invalid_problem_identity_blocks_routing(
    case,
    field,
    value,
):

    case.current[field] = value

    with pytest.raises(
        ValueError,
        match="Native Problem identity could not be verified",
    ):

        case.route()

    case.provider.predict.assert_not_called()

    case.client.patch.assert_not_called()


# ============================================================
# Concurrent Update Protection
# ============================================================


def test_changed_problem_blocks_remote_update(case):

    case.problem_reads[1] = {
        **case.current,
        "sys_mod_count": "1",
        "assignment_group": "f" * 32,
    }

    result = case.route()

    assert result.status == "review_required"

    assert result.error == "Problem changed during routing."

    case.client.patch.assert_not_called()


# ============================================================
# Remote Update Verification
# ============================================================


def test_uncertain_patch_recovered_by_readback(case):

    case.client.patch.side_effect = TimeoutError("ServiceNow request timed out")

    result = case.route()

    assert result.status == "assigned"

    assert result.assignment_group_sys_id == GROUP_ID

    case.client.patch.assert_called_once()


def test_unverified_remote_update_requires_review(case):

    case.updated["assignment_group"] = ""

    result = case.route()

    assert result.status == "review_required"

    assert result.error == ("Routing field not verified: assignment_group.")

    case.client.patch.assert_called_once()


def test_unverified_agent_assignment_requires_review(case):

    case.updated["assigned_to"] = ""

    result = case.route()

    assert result.status == "review_required"

    assert result.error == ("Routing field not verified: assigned_to.")

    case.client.patch.assert_called_once()


def test_ai_failure_prevents_remote_update(case):

    case.provider.predict.side_effect = RuntimeError("AI provider unavailable")

    with pytest.raises(RuntimeError):

        case.route()

    case.client.patch.assert_not_called()


def test_initial_read_failure_prevents_remote_update(case):

    case.client.get.side_effect = RuntimeError("ServiceNow unavailable")

    with pytest.raises(RuntimeError):

        case.route()

    case.provider.predict.assert_not_called()

    case.client.patch.assert_not_called()
