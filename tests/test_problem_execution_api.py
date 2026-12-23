"""
Problem Execution API Tests.

Verify request validation, dependency wiring,
response serialization and application error mapping.
"""

from types import SimpleNamespace
from unittest.mock import create_autospec
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies.auth import get_current_user_id
from app.api.dependencies.problem import (
    get_problem_candidate_execution_service,
    get_problem_candidate_reconciliation_service,
)
from app.api.v1.endpoints.problem import router
from app.application.problem.access_policy import ProblemAccessDeniedError
from app.application.problem.candidate_approval_service import (
    ProblemCandidateConflictError,
    ProblemCandidateIntegrityError,
    ProblemCandidateNotFoundError,
)
from app.application.problem.execution_service import ProblemCandidateExecutionService

REVIEWER_ID = uuid4()
CANDIDATE_ID = uuid4()
SNAPSHOT_DIGEST = "a" * 64

BASE_URL = f"/api/v1/problems/candidates/{CANDIDATE_ID}"

REQUEST_BODY = {
    "expected_snapshot_digest": SNAPSHOT_DIGEST,
}


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def execution_service():

    return create_autospec(
        ProblemCandidateExecutionService,
        instance=True,
    )


@pytest.fixture
def client(execution_service):

    app = FastAPI()

    app.include_router(
        router,
        prefix="/api/v1",
    )

    app.dependency_overrides[get_current_user_id] = lambda: REVIEWER_ID

    app.dependency_overrides[get_problem_candidate_execution_service] = (
        lambda: execution_service
    )

    app.dependency_overrides[get_problem_candidate_reconciliation_service] = (
        lambda: execution_service
    )

    with TestClient(app) as test_client:

        yield test_client


def build_result(
    execution_status="created",
):

    return SimpleNamespace(
        candidate_id=CANDIDATE_ID,
        snapshot_digest=SNAPSHOT_DIGEST,
        review_status="approved",
        execution_status=execution_status,
        servicenow_sys_id="b" * 32,
        servicenow_number="PRB0010001",
        supporting_incidents_count=5,
        linked_incidents_count=0,
        execution_error=None,
    )


# ============================================================
# Successful Execution Operations
# ============================================================


@pytest.mark.parametrize(
    "operation, method_name",
    [
        ("execute", "execute_candidate"),
        ("reconcile", "reconcile_candidate"),
    ],
)
def test_successful_operation(
    client,
    execution_service,
    operation,
    method_name,
):

    method = getattr(
        execution_service,
        method_name,
    )

    method.return_value = build_result()

    response = client.post(
        f"{BASE_URL}/{operation}",
        json=REQUEST_BODY,
    )

    assert response.status_code == 200

    payload = response.json()

    assert payload["candidate_id"] == str(CANDIDATE_ID)
    assert payload["snapshot_digest"] == SNAPSHOT_DIGEST
    assert payload["review_status"] == "approved"
    assert payload["execution_status"] == "created"
    assert payload["servicenow_number"] == "PRB0010001"
    assert payload["supporting_incidents_count"] == 5
    assert payload["linked_incidents_count"] == 0

    method.assert_awaited_once_with(
        reviewer_id=REVIEWER_ID,
        candidate_id=CANDIDATE_ID,
        expected_snapshot_digest=SNAPSHOT_DIGEST,
    )


# ============================================================
# Request Validation
# ============================================================


@pytest.mark.parametrize(
    "operation",
    ["execute", "reconcile"],
)
@pytest.mark.parametrize(
    "body",
    [
        {},
        {"expected_snapshot_digest": "invalid"},
        {"expected_snapshot_digest": "g" * 64},
        {
            "expected_snapshot_digest": SNAPSHOT_DIGEST,
            "force": True,
        },
    ],
)
def test_invalid_request_rejected(
    client,
    execution_service,
    operation,
    body,
):

    response = client.post(
        f"{BASE_URL}/{operation}",
        json=body,
    )

    assert response.status_code == 422

    execution_service.execute_candidate.assert_not_awaited()

    execution_service.reconcile_candidate.assert_not_awaited()


# ============================================================
# Application Error Mapping
# ============================================================


@pytest.mark.parametrize(
    "operation, method_name",
    [
        ("execute", "execute_candidate"),
        ("reconcile", "reconcile_candidate"),
    ],
)
@pytest.mark.parametrize(
    "exception, expected_status",
    [
        (ProblemAccessDeniedError("Access denied"), 403),
        (ProblemCandidateNotFoundError("Not found"), 404),
        (ProblemCandidateConflictError("Conflict"), 409),
        (ProblemCandidateIntegrityError("Invalid snapshot"), 409),
        (RuntimeError("Unexpected error"), 500),
    ],
)
def test_application_error_mapping(
    client,
    execution_service,
    operation,
    method_name,
    exception,
    expected_status,
):

    method = getattr(
        execution_service,
        method_name,
    )

    method.side_effect = exception

    response = client.post(
        f"{BASE_URL}/{operation}",
        json=REQUEST_BODY,
    )

    assert response.status_code == expected_status
