"""
Problem Management API Endpoints

Purpose:
- Analyse historical incidents.
- Identify recurring incident patterns.
- Perform root cause analysis.
- Support dry-run Problem Management.
- Submit validated Problem candidates.
- Retrieve authorized Problem candidates.
- Support human approval and rejection.

This module DOES NOT:
- Create ServiceNow Problems.
- Associate incidents with Problems.
- Execute approved Problem candidates.
"""

from collections.abc import Awaitable
from datetime import datetime
from typing import Annotated, TypeVar
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.api.dependencies.auth import get_current_user_id
from app.api.dependencies.problem import (
    get_problem_candidate_approval_service,
    get_problem_candidate_execution_service,
    get_problem_candidate_reconciliation_service,
    get_problem_candidate_submission_service,
    get_problem_management_service,
    require_problem_analysis_access,
)
from app.application.problem.access_policy import ProblemAccessDeniedError
from app.application.problem.candidate_approval_service import (
    ProblemCandidateApprovalService,
    ProblemCandidateConflictError,
    ProblemCandidateIntegrityError,
    ProblemCandidateNotFoundError,
)
from app.application.problem.execution_service import ProblemCandidateExecutionService
from app.application.problem.requests import ProblemAnalysisRequest
from app.application.problem.service import ProblemManagementService
from app.core.logging import get_logger
from app.domain.problem.enums import ProblemExecutionStatus, ProblemReviewStatus

logger = get_logger(__name__)

router = APIRouter(
    prefix="/problems",
    tags=["Problem Management"],
)

T = TypeVar("T")


# ============================================================
# Analysis Request Schema
# ============================================================


class ProblemAnalysisRequestSchema(BaseModel):
    """API request for historical Problem analysis."""

    lookback_days: int = Field(default=90, ge=1, le=3650)

    minimum_incidents: int = Field(default=5, ge=5)

    batch_size: int = Field(default=100, ge=1, le=1000)


# ============================================================
# RCA Response Schema
# ============================================================


class RCAAnalysisResponseSchema(BaseModel):
    """RCA result returned by the analysis."""

    status: str

    outcome: str

    root_cause: str | None = None

    cause_notes: str | None = None

    workaround: str | None = None

    fix_recommendation: str | None = None

    confidence: float

    evidence_incident_sys_ids: list[str]


# ============================================================
# Analysis Candidate Response Schema
# ============================================================


class ProblemCandidateResponseSchema(BaseModel):
    """Potential ServiceNow Problem identified during analysis."""

    short_description: str

    description: str

    category: str | None = None

    business_service: str | None = None

    configuration_item: str | None = None

    supporting_incident_sys_ids: list[str]


# ============================================================
# Analysis Response Schema
# ============================================================


class ProblemAnalysisResponseSchema(BaseModel):
    """Response for dry-run Problem analysis."""

    problems_identified: list[ProblemCandidateResponseSchema]

    analyses: list[RCAAnalysisResponseSchema]

    incidents_analyzed: int

    recurring_patterns_found: int

    problems_created: int

    dry_run: bool

    message: str | None = None


# ============================================================
# Candidate Submission Request
# ============================================================


class ProblemCandidateSubmissionRequestSchema(
    ProblemAnalysisRequestSchema,
):
    """Request to analyse incidents and submit validated candidates."""

    model_config = ConfigDict(
        extra="forbid",
    )


# ============================================================
# Creation Snapshot Response
# ============================================================


class DuplicateReviewMatchResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    problem_sys_id: str
    number: str
    state: str
    short_description: str
    description: str
    cause_notes: str
    reasons: list[str]


class DuplicateReviewEvidenceResponseSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    existing_problems_fingerprint: str
    comparisons: list[DuplicateReviewMatchResponseSchema]


class ProblemCreationSnapshotResponseSchema(BaseModel):
    """Immutable evidence and RCA information for human review."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    short_description: str

    description: str

    root_cause: str

    cause_notes: str

    confidence: float

    supporting_incident_sys_ids: list[str]

    minimum_incidents: int

    evidence_fingerprint: str

    category: str | None = None

    business_service: str | None = None

    configuration_item: str | None = None

    workaround: str | None = None

    fix_recommendation: str | None = None

    duplicate_review: DuplicateReviewEvidenceResponseSchema | None = None


# ============================================================
# Persisted Candidate Response
# ============================================================


class ProblemCandidateViewResponseSchema(BaseModel):
    """Authorized persisted Problem candidate."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    candidate_id: UUID

    instance_url: str

    submitted_by_id: UUID

    snapshot: ProblemCreationSnapshotResponseSchema

    snapshot_digest: str

    review_status: ProblemReviewStatus

    execution_status: ProblemExecutionStatus

    created_at: datetime

    reviewed_by_id: UUID | None = None

    reviewed_at: datetime | None = None

    review_notes: str | None = None

    servicenow_sys_id: str | None = None

    servicenow_number: str | None = None


# ============================================================
# Candidate Submission Response
# ============================================================


class ProblemCandidateSubmissionResponseSchema(BaseModel):
    """Result of candidate analysis and registration."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    incidents_analyzed: int

    recurring_patterns_found: int

    candidates: list[ProblemCandidateViewResponseSchema]

    created_count: int

    already_registered_count: int

    skipped_count: int

    snapshot_failures: int


# ============================================================
# Review Decision Request
# ============================================================


class ProblemReviewRequestSchema(BaseModel):
    """Approval or rejection of an exact candidate snapshot."""

    model_config = ConfigDict(
        extra="forbid",
    )

    expected_snapshot_digest: str = Field(
        min_length=64,
        max_length=64,
        pattern=r"^[0-9a-f]{64}$",
    )

    review_notes: Annotated[
        str,
        StringConstraints(
            strip_whitespace=True,
            min_length=1,
            max_length=500,
        ),
    ]

    duplicate_review_confirmed: bool = Field(
        default=False,
        strict=True,
        description=(
            "Required only when the candidate snapshot contains duplicate_review. "
            "Confirm that the remaining comparisons were reviewed and do not "
            "prevent this candidate from proceeding."
        ),
    )


# ============================================================
# Candidate Execution Request
# ============================================================


class ProblemExecutionRequestSchema(BaseModel):
    """Execute or reconcile an exact approved candidate snapshot."""

    model_config = ConfigDict(
        extra="forbid",
    )

    expected_snapshot_digest: str = Field(
        min_length=64,
        max_length=64,
        pattern=r"^[0-9a-f]{64}$",
    )


class ProblemRoutingResponseSchema(BaseModel):

    model_config = ConfigDict(
        from_attributes=True,
    )

    status: str

    assignment_group_sys_id: str | None = None

    assigned_to_sys_id: str | None = None

    category: str | None = None

    impact: str | None = None

    urgency: str | None = None

    priority: str | None = None

    error: str | None = None


# ============================================================
# Candidate Execution Response
# ============================================================


class ProblemExecutionResponseSchema(BaseModel):
    """Persisted outcome of a Problem execution operation."""

    model_config = ConfigDict(
        from_attributes=True,
    )

    candidate_id: UUID

    snapshot_digest: str

    review_status: ProblemReviewStatus

    execution_status: ProblemExecutionStatus

    servicenow_sys_id: str | None = None

    servicenow_number: str | None = None

    supporting_incidents_count: int

    linked_incidents_count: int

    execution_error: str | None = None

    routing: ProblemRoutingResponseSchema | None = None


# ============================================================
# Analysis Request Mapping
# ============================================================


def _build_analysis_request(
    request: ProblemAnalysisRequestSchema,
) -> ProblemAnalysisRequest:
    """Convert the API request into a dry-run application request."""

    return ProblemAnalysisRequest(
        lookback_days=request.lookback_days,
        minimum_incidents=request.minimum_incidents,
        batch_size=request.batch_size,
        dry_run=True,
    )


# ============================================================
# Candidate Operation Error Mapping
# ============================================================


async def _run_candidate_operation(
    operation: Awaitable[T],
) -> T:
    """
    Execute a candidate application operation and translate
    application exceptions into HTTP responses.
    """

    try:
        return await operation

    except ProblemAccessDeniedError as exc:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Problem Management access denied.",
        ) from exc

    except ProblemCandidateNotFoundError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Problem candidate not found.",
        ) from exc

    except ProblemCandidateIntegrityError as exc:
        logger.error("Problem candidate snapshot integrity verification failed.")

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Problem candidate snapshot integrity check failed.",
        ) from exc

    except ProblemCandidateConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc

    except Exception as exc:
        logger.exception("Problem candidate operation failed.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Problem candidate operation failed.",
        ) from exc


# ============================================================
# Historical Incident Analysis
# ============================================================


@router.post(
    "/analyze",
    response_model=ProblemAnalysisResponseSchema,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(require_problem_analysis_access),
    ],
    summary="Analyse Recurring Incidents",
    description=(
        "Identify recurring incident patterns and perform RCA. "
        "This endpoint runs in dry-run mode and does not modify "
        "ServiceNow or register Problem candidates."
    ),
)
def analyze_problems(
    request: ProblemAnalysisRequestSchema,
    service: ProblemManagementService = Depends(
        get_problem_management_service,
    ),
) -> ProblemAnalysisResponseSchema:
    """Run authorized historical incident analysis."""

    logger.info("Received Problem Management analysis request.")

    application_request = _build_analysis_request(
        request,
    )

    try:
        result = service.run_analysis(
            application_request,
        )

    except Exception as exc:
        logger.exception("Problem Management analysis failed.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Problem Management analysis failed.",
        ) from exc

    logger.info(
        "Problem analysis completed. Candidates: %s, RCA analyses: %s",
        len(result.problems_identified),
        len(result.analyses),
    )

    return ProblemAnalysisResponseSchema(
        problems_identified=[
            ProblemCandidateResponseSchema(
                short_description=problem.short_description,
                description=problem.description,
                category=problem.category,
                business_service=problem.business_service,
                configuration_item=problem.configuration_item,
                supporting_incident_sys_ids=(problem.supporting_incident_sys_ids),
            )
            for problem in result.problems_identified
        ],
        analyses=[
            RCAAnalysisResponseSchema(
                status=analysis.status.value,
                outcome=analysis.outcome.value,
                root_cause=analysis.root_cause,
                cause_notes=analysis.cause_notes,
                workaround=analysis.workaround,
                fix_recommendation=analysis.fix_recommendation,
                confidence=analysis.confidence,
                evidence_incident_sys_ids=(analysis.evidence_incident_sys_ids),
            )
            for analysis in result.analyses
        ],
        incidents_analyzed=result.incidents_analyzed,
        recurring_patterns_found=result.recurring_patterns_found,
        problems_created=result.problems_created,
        dry_run=result.dry_run,
        message=result.message,
    )


# ============================================================
# Submit Problem Candidates
# ============================================================


@router.post(
    "/candidates/submit",
    response_model=ProblemCandidateSubmissionResponseSchema,
    status_code=status.HTTP_200_OK,
    dependencies=[
        Depends(require_problem_analysis_access),
    ],
    summary="Submit Problem Candidates",
    description=(
        "Analyse historical incidents and register validated, "
        "distinct Problem candidates for human review. "
        "No ServiceNow records are modified."
    ),
)
async def submit_problem_candidates(
    request: ProblemCandidateSubmissionRequestSchema,
    user_id: UUID = Depends(get_current_user_id),
    service: ProblemCandidateApprovalService = Depends(
        get_problem_candidate_submission_service,
    ),
) -> ProblemCandidateSubmissionResponseSchema:
    """Submit authorized Problem candidates."""

    application_request = _build_analysis_request(
        request,
    )

    result = await _run_candidate_operation(
        service.submit_analysis(
            user_id=user_id,
            request=application_request,
        )
    )

    return ProblemCandidateSubmissionResponseSchema.model_validate(
        result,
    )


# ============================================================
# List Pending Review Candidates
# ============================================================


@router.get(
    "/candidates/pending",
    response_model=list[ProblemCandidateViewResponseSchema],
    summary="List Pending Problem Candidates",
    description=(
        "Retrieve candidates awaiting review for an " "authorized Problem reviewer."
    ),
)
async def list_pending_problem_candidates(
    limit: int = Query(
        default=100,
        ge=1,
        le=100,
    ),
    offset: int = Query(
        default=0,
        ge=0,
    ),
    user_id: UUID = Depends(get_current_user_id),
    service: ProblemCandidateApprovalService = Depends(
        get_problem_candidate_approval_service,
    ),
) -> list[ProblemCandidateViewResponseSchema]:
    """Return the authorized reviewer queue."""

    candidates = await _run_candidate_operation(
        service.list_pending_review(
            reviewer_id=user_id,
            limit=limit,
            offset=offset,
        )
    )

    return [
        ProblemCandidateViewResponseSchema.model_validate(
            candidate,
        )
        for candidate in candidates
    ]


# ============================================================
# Retrieve Problem Candidate
# ============================================================


@router.get(
    "/candidates/{candidate_id}",
    response_model=ProblemCandidateViewResponseSchema,
    summary="Get Problem Candidate",
    description=(
        "Retrieve a candidate accessible to its submitter " "or an authorized reviewer."
    ),
)
async def get_problem_candidate(
    candidate_id: UUID,
    user_id: UUID = Depends(get_current_user_id),
    service: ProblemCandidateApprovalService = Depends(
        get_problem_candidate_approval_service,
    ),
) -> ProblemCandidateViewResponseSchema:
    """Retrieve an authorized candidate."""

    candidate = await _run_candidate_operation(
        service.get_candidate(
            user_id=user_id,
            candidate_id=candidate_id,
        )
    )

    return ProblemCandidateViewResponseSchema.model_validate(
        candidate,
    )


# ============================================================
# Approve Problem Candidate
# ============================================================


@router.post(
    "/candidates/{candidate_id}/approve",
    response_model=ProblemCandidateViewResponseSchema,
    summary="Approve Problem Candidate",
    description=(
        "Approve the exact candidate snapshot reviewed by an "
        "authorized human reviewer. Approval does not create "
        "a ServiceNow Problem."
    ),
)
async def approve_problem_candidate(
    candidate_id: UUID,
    request: ProblemReviewRequestSchema,
    user_id: UUID = Depends(get_current_user_id),
    service: ProblemCandidateApprovalService = Depends(
        get_problem_candidate_approval_service,
    ),
) -> ProblemCandidateViewResponseSchema:
    """Record a human approval decision."""

    if request.duplicate_review_confirmed:
        operation = service.approve_candidate(
            reviewer_id=user_id,
            candidate_id=candidate_id,
            expected_snapshot_digest=request.expected_snapshot_digest,
            review_notes=request.review_notes,
            duplicate_review_confirmed=True,
        )
    else:
        operation = service.approve_candidate(
            reviewer_id=user_id,
            candidate_id=candidate_id,
            expected_snapshot_digest=request.expected_snapshot_digest,
            review_notes=request.review_notes,
        )
    candidate = await _run_candidate_operation(operation)

    return ProblemCandidateViewResponseSchema.model_validate(
        candidate,
    )


# ============================================================
# Reject Problem Candidate
# ============================================================


@router.post(
    "/candidates/{candidate_id}/reject",
    response_model=ProblemCandidateViewResponseSchema,
    summary="Reject Problem Candidate",
    description=(
        "Reject a pending Problem candidate and preserve "
        "the review decision and justification."
    ),
)
async def reject_problem_candidate(
    candidate_id: UUID,
    request: ProblemReviewRequestSchema,
    user_id: UUID = Depends(get_current_user_id),
    service: ProblemCandidateApprovalService = Depends(
        get_problem_candidate_approval_service,
    ),
) -> ProblemCandidateViewResponseSchema:
    """Record a human rejection decision."""

    candidate = await _run_candidate_operation(
        service.reject_candidate(
            reviewer_id=user_id,
            candidate_id=candidate_id,
            expected_snapshot_digest=(request.expected_snapshot_digest),
            review_notes=request.review_notes,
        )
    )

    return ProblemCandidateViewResponseSchema.model_validate(
        candidate,
    )


# ============================================================
# Execute Approved Problem Candidate
# ============================================================


@router.post(
    "/candidates/{candidate_id}/execute",
    response_model=ProblemExecutionResponseSchema,
    summary="Execute Approved Problem Candidate",
    description=(
        "Validate an approved candidate against current evidence "
        "and create or recover its corresponding ServiceNow Problem. "
        "Repeated execution must not create another Problem."
    ),
)
async def execute_problem_candidate(
    candidate_id: UUID,
    request: ProblemExecutionRequestSchema,
    user_id: UUID = Depends(get_current_user_id),
    service: ProblemCandidateExecutionService = Depends(
        get_problem_candidate_execution_service,
    ),
) -> ProblemExecutionResponseSchema:

    result = await _run_candidate_operation(
        service.execute_candidate(
            reviewer_id=user_id,
            candidate_id=candidate_id,
            expected_snapshot_digest=(request.expected_snapshot_digest),
        )
    )

    return ProblemExecutionResponseSchema.model_validate(
        result,
    )


# ============================================================
# Reconcile Uncertain Problem Creation
# ============================================================


@router.post(
    "/candidates/{candidate_id}/reconcile",
    response_model=ProblemExecutionResponseSchema,
    summary="Reconcile Problem Creation",
    description=(
        "Recover an uncertain creation outcome by locating and "
        "verifying an existing ServiceNow Problem using its "
        "execution correlation identifier. "
        "This operation does not create another ServiceNow Problem."
    ),
)
async def reconcile_problem_candidate(
    candidate_id: UUID,
    request: ProblemExecutionRequestSchema,
    user_id: UUID = Depends(get_current_user_id),
    service: ProblemCandidateExecutionService = Depends(
        get_problem_candidate_reconciliation_service,
    ),
) -> ProblemExecutionResponseSchema:

    result = await _run_candidate_operation(
        service.reconcile_candidate(
            reviewer_id=user_id,
            candidate_id=candidate_id,
            expected_snapshot_digest=(request.expected_snapshot_digest),
        )
    )

    return ProblemExecutionResponseSchema.model_validate(
        result,
    )
