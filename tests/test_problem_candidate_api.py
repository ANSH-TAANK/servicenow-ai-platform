"""
Problem Management API Tests.

Purpose:
- Verify Problem Management route registration.
- Verify HTTP authentication requirements.
- Verify candidate submission and review APIs.
- Verify request validation and response serialization.
- Verify application exception mapping.

These tests use an isolated FastAPI application
and mocked application dependencies.
"""

from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import create_autospec
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies import problem as problem_dependencies
from app.api.dependencies.auth import get_current_user_id
from app.api.dependencies.problem import (
    get_problem_candidate_approval_service,
    get_problem_candidate_submission_service,
    get_problem_management_service,
)
from app.api.v1.endpoints.problem import router
from app.application.problem.access_policy import (
    ProblemAccessDeniedError,
    ProblemAccessPolicy,
)
from app.application.problem.candidate_approval_service import (
    ProblemCandidateApprovalService,
    ProblemCandidateConflictError,
    ProblemCandidateIntegrityError,
    ProblemCandidateNotFoundError,
    ProblemCandidateSubmissionResult,
    ProblemCandidateView,
)
from app.application.problem.creation_contract import ProblemCreationSnapshot
from app.application.problem.responses import ProblemAnalysisResponse
from app.application.problem.service import ProblemManagementService
from app.application.problem.snapshot_codec import ProblemSnapshotCodec
from app.domain.problem.enums import ProblemExecutionStatus, ProblemReviewStatus
from app.infrastructure.database.session import get_db

BASE_URL = "/api/v1/problems"

INSTANCE_URL = "https://example.service-now.com"


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def context(monkeypatch):
    user_id = uuid4()
    submitter_id = uuid4()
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

    candidate = ProblemCandidateView(
        candidate_id=candidate_id,
        instance_url=INSTANCE_URL,
        submitted_by_id=submitter_id,
        snapshot=snapshot,
        snapshot_digest=serialized.snapshot_digest,
        review_status=ProblemReviewStatus.PENDING,
        execution_status=ProblemExecutionStatus.NOT_STARTED,
        created_at=datetime.now(timezone.utc),
    )

    db = create_autospec(
        AsyncSession,
        instance=True,
    )

    access_policy = create_autospec(
        ProblemAccessPolicy,
        instance=True,
    )

    monkeypatch.setattr(
        problem_dependencies,
        "ProblemAccessPolicy",
        lambda db: access_policy,
    )

    analysis_service = create_autospec(
        ProblemManagementService,
        instance=True,
    )

    analysis_service.run_analysis.return_value = ProblemAnalysisResponse(
        incidents_analyzed=5,
        recurring_patterns_found=0,
        problems_created=0,
        dry_run=True,
    )

    submission_service = create_autospec(
        ProblemCandidateApprovalService,
        instance=True,
    )

    submission_service.submit_analysis.return_value = ProblemCandidateSubmissionResult(
        incidents_analyzed=5,
        recurring_patterns_found=1,
        candidates=(candidate,),
        created_count=1,
        already_registered_count=0,
        skipped_count=0,
        snapshot_failures=0,
    )

    approval_service = create_autospec(
        ProblemCandidateApprovalService,
        instance=True,
    )

    approval_service.get_candidate.return_value = candidate

    approval_service.list_pending_review.return_value = (candidate,)

    app = FastAPI()

    app.include_router(
        router,
        prefix="/api/v1",
    )

    async def override_user_id():
        return user_id

    async def override_db():
        return db

    app.dependency_overrides[get_current_user_id] = override_user_id

    app.dependency_overrides[get_db] = override_db

    app.dependency_overrides[get_problem_management_service] = lambda: analysis_service

    app.dependency_overrides[get_problem_candidate_submission_service] = (
        lambda: submission_service
    )

    app.dependency_overrides[get_problem_candidate_approval_service] = (
        lambda: approval_service
    )

    with TestClient(app) as client:
        yield SimpleNamespace(
            app=app,
            client=client,
            user_id=user_id,
            candidate_id=candidate_id,
            candidate=candidate,
            snapshot=snapshot,
            serialized=serialized,
            db=db,
            access_policy=access_policy,
            analysis_service=analysis_service,
            submission_service=submission_service,
            approval_service=approval_service,
        )


# ============================================================
# Helpers
# ============================================================


def candidate_url(context):
    return f"{BASE_URL}/candidates/" f"{context.candidate_id}"


def review_payload(context):
    return {
        "expected_snapshot_digest": (context.serialized.snapshot_digest),
        "review_notes": "Supporting evidence reviewed.",
    }


# ============================================================
# OpenAPI Registration
# ============================================================


def test_problem_api_routes_registered(context):
    schema = context.app.openapi()

    expected = [
        ("post", f"{BASE_URL}/analyze"),
        ("post", f"{BASE_URL}/candidates/submit"),
        ("get", f"{BASE_URL}/candidates/pending"),
        (
            "get",
            f"{BASE_URL}/candidates/{{candidate_id}}",
        ),
        (
            "post",
            f"{BASE_URL}/candidates/{{candidate_id}}/approve",
        ),
        (
            "post",
            f"{BASE_URL}/candidates/{{candidate_id}}/reject",
        ),
    ]

    for method, path in expected:
        assert path in schema["paths"]

        assert schema["paths"][path][method].get(
            "security",
        )


# ============================================================
# Authentication
# ============================================================


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("POST", "/analyze"),
        ("POST", "/candidates/submit"),
        ("GET", "/candidates/pending"),
        ("GET", "/candidates/{candidate_id}"),
        ("POST", "/candidates/{candidate_id}/approve"),
        ("POST", "/candidates/{candidate_id}/reject"),
    ],
)
def test_authentication_required(
    context,
    method,
    path,
):
    # Remove the authenticated-user override so that the
    # actual OAuth2 bearer-token dependency is exercised.

    context.app.dependency_overrides.pop(
        get_current_user_id,
    )

    path = path.format(
        candidate_id=context.candidate_id,
    )

    url = f"{BASE_URL}{path}"

    if method == "POST":

        payload = (
            review_payload(context) if path.endswith(("/approve", "/reject")) else {}
        )

        response = context.client.post(
            url,
            json=payload,
        )

    else:
        response = context.client.get(url)

    assert response.status_code == 401

    context.analysis_service.run_analysis.assert_not_called()

    context.submission_service.submit_analysis.assert_not_awaited()


# ============================================================
# Historical Analysis
# ============================================================


def test_authorized_dry_run_analysis(context):
    response = context.client.post(
        f"{BASE_URL}/analyze",
        json={
            "lookback_days": 90,
            "minimum_incidents": 5,
            "batch_size": 100,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["dry_run"] is True
    assert data["problems_created"] == 0
    assert data["incidents_analyzed"] == 5

    context.access_policy.require_submitter.assert_awaited_once_with(
        context.user_id,
    )

    request = context.analysis_service.run_analysis.call_args.args[0]

    assert request.dry_run is True


def test_analysis_access_denied(context):
    context.access_policy.require_submitter.side_effect = ProblemAccessDeniedError(
        "Access denied."
    )

    response = context.client.post(
        f"{BASE_URL}/analyze",
        json={},
    )

    assert response.status_code == 403

    context.analysis_service.run_analysis.assert_not_called()

    context.db.rollback.assert_awaited_once()


# ============================================================
# Candidate Submission
# ============================================================


def test_submit_problem_candidates(context):
    response = context.client.post(
        f"{BASE_URL}/candidates/submit",
        json={
            "lookback_days": 90,
            "minimum_incidents": 5,
            "batch_size": 100,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["created_count"] == 1
    assert data["already_registered_count"] == 0
    assert data["snapshot_failures"] == 0

    assert len(data["candidates"]) == 1

    candidate = data["candidates"][0]

    assert candidate["candidate_id"] == str(
        context.candidate_id,
    )

    assert candidate["review_status"] == "pending"

    assert candidate["execution_status"] == "not_started"

    assert candidate["snapshot_digest"] == (context.serialized.snapshot_digest)

    assert candidate["snapshot"]["supporting_incident_sys_ids"] == list(
        context.snapshot.supporting_incident_sys_ids,
    )

    arguments = context.submission_service.submit_analysis.call_args.kwargs

    assert arguments["user_id"] == context.user_id

    assert arguments["request"].dry_run is True


def test_unauthorized_submission(context):
    context.access_policy.require_submitter.side_effect = ProblemAccessDeniedError(
        "Access denied."
    )

    response = context.client.post(
        f"{BASE_URL}/candidates/submit",
        json={},
    )

    assert response.status_code == 403

    context.submission_service.submit_analysis.assert_not_awaited()


@pytest.mark.parametrize(
    "payload",
    [
        {"minimum_incidents": 4},
        {"lookback_days": 0},
        {"lookback_days": 3651},
        {"batch_size": 0},
        {"batch_size": 1001},
        {"dry_run": False},
        {"user_id": str(uuid4())},
        {"instance_url": "https://other.service-now.com"},
        {"snapshot": {"root_cause": "Untrusted cause"}},
    ],
)
def test_invalid_submission_request(
    context,
    payload,
):
    response = context.client.post(
        f"{BASE_URL}/candidates/submit",
        json=payload,
    )

    assert response.status_code == 422

    context.submission_service.submit_analysis.assert_not_awaited()


# ============================================================
# Candidate Retrieval
# ============================================================


def test_get_candidate(context):
    response = context.client.get(
        candidate_url(context),
    )

    assert response.status_code == 200

    assert response.json()["candidate_id"] == str(
        context.candidate_id,
    )

    context.approval_service.get_candidate.assert_awaited_once_with(
        user_id=context.user_id,
        candidate_id=context.candidate_id,
    )


def test_invalid_candidate_identifier(context):
    response = context.client.get(
        f"{BASE_URL}/candidates/not-a-uuid",
    )

    assert response.status_code == 422

    context.approval_service.get_candidate.assert_not_awaited()


def test_candidate_not_found(context):
    context.approval_service.get_candidate.side_effect = ProblemCandidateNotFoundError(
        "Candidate not found."
    )

    response = context.client.get(
        candidate_url(context),
    )

    assert response.status_code == 404


# ============================================================
# Pending Review Queue
# ============================================================


def test_pending_candidates(context):
    response = context.client.get(
        f"{BASE_URL}/candidates/pending",
        params={
            "limit": 10,
            "offset": 2,
        },
    )

    assert response.status_code == 200

    candidates = response.json()

    assert len(candidates) == 1

    assert candidates[0]["candidate_id"] == str(
        context.candidate_id,
    )

    context.approval_service.list_pending_review.assert_awaited_once_with(
        reviewer_id=context.user_id,
        limit=10,
        offset=2,
    )

    context.approval_service.get_candidate.assert_not_awaited()


@pytest.mark.parametrize(
    "params",
    [
        {"limit": 0},
        {"limit": 101},
        {"offset": -1},
    ],
)
def test_invalid_queue_pagination(
    context,
    params,
):
    response = context.client.get(
        f"{BASE_URL}/candidates/pending",
        params=params,
    )

    assert response.status_code == 422

    context.approval_service.list_pending_review.assert_not_awaited()


def test_pending_queue_requires_reviewer(context):
    context.approval_service.list_pending_review.side_effect = ProblemAccessDeniedError(
        "Reviewer permission required."
    )

    response = context.client.get(
        f"{BASE_URL}/candidates/pending",
    )

    assert response.status_code == 403


# ============================================================
# Review Decisions
# ============================================================


@pytest.mark.parametrize(
    ("action", "decision"),
    [
        ("approve", ProblemReviewStatus.APPROVED),
        ("reject", ProblemReviewStatus.REJECTED),
    ],
)
def test_review_candidate(
    context,
    action,
    decision,
):
    from dataclasses import replace

    updated = replace(
        context.candidate,
        review_status=decision,
        reviewed_by_id=context.user_id,
        reviewed_at=datetime.now(timezone.utc),
        review_notes="Supporting evidence reviewed.",
    )

    method = getattr(
        context.approval_service,
        f"{action}_candidate",
    )

    method.return_value = updated

    response = context.client.post(
        f"{candidate_url(context)}/{action}",
        json=review_payload(context),
    )

    assert response.status_code == 200

    data = response.json()

    assert data["review_status"] == decision.value

    assert data["reviewed_by_id"] == str(
        context.user_id,
    )

    assert data["execution_status"] == "not_started"

    assert data["servicenow_sys_id"] is None

    method.assert_awaited_once_with(
        reviewer_id=context.user_id,
        candidate_id=context.candidate_id,
        expected_snapshot_digest=(context.serialized.snapshot_digest),
        review_notes="Supporting evidence reviewed.",
    )


@pytest.mark.parametrize(
    "notes",
    [
        "",
        "   ",
        "a" * 501,
    ],
)
def test_invalid_review_notes(context, notes):
    payload = review_payload(context)

    payload["review_notes"] = notes

    response = context.client.post(
        f"{candidate_url(context)}/approve",
        json=payload,
    )

    assert response.status_code == 422

    context.approval_service.approve_candidate.assert_not_awaited()


@pytest.mark.parametrize(
    "digest",
    [
        "",
        "invalid",
        "g" * 64,
        "a" * 63,
    ],
)
def test_invalid_review_digest(context, digest):
    payload = review_payload(context)

    payload["expected_snapshot_digest"] = digest

    response = context.client.post(
        f"{candidate_url(context)}/approve",
        json=payload,
    )

    assert response.status_code == 422

    context.approval_service.approve_candidate.assert_not_awaited()


def test_reviewer_identity_cannot_be_supplied(context):
    payload = {
        **review_payload(context),
        "reviewer_id": str(uuid4()),
    }

    response = context.client.post(
        f"{candidate_url(context)}/approve",
        json=payload,
    )

    assert response.status_code == 422

    context.approval_service.approve_candidate.assert_not_awaited()


# ============================================================
# Application Exception Mapping
# ============================================================


@pytest.mark.parametrize(
    ("exception", "expected_status"),
    [
        (
            ProblemAccessDeniedError("Access denied."),
            403,
        ),
        (
            ProblemCandidateNotFoundError("Not found."),
            404,
        ),
        (
            ProblemCandidateConflictError("Candidate already reviewed."),
            409,
        ),
        (
            ProblemCandidateIntegrityError("Snapshot verification failed."),
            409,
        ),
        (
            RuntimeError("Internal failure."),
            500,
        ),
    ],
)
def test_review_exception_mapping(
    context,
    exception,
    expected_status,
):
    context.approval_service.approve_candidate.side_effect = exception

    response = context.client.post(
        f"{candidate_url(context)}/approve",
        json=review_payload(context),
    )

    assert response.status_code == expected_status

    assert "detail" in response.json()


def test_internal_error_details_not_exposed(context):
    context.approval_service.get_candidate.side_effect = RuntimeError(
        "Internal database connection details."
    )

    response = context.client.get(
        candidate_url(context),
    )

    assert response.status_code == 500

    assert response.json()["detail"] == ("Problem candidate operation failed.")
