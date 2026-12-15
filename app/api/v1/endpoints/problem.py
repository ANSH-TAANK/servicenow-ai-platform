"""
Problem Management API Endpoints

Purpose:
- Analyse historical incidents.
- Identify recurring incident patterns.
- Perform root cause analysis.
- Support dry-run Problem Management.
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field

from app.api.dependencies.problem import get_problem_management_service
from app.application.problem.requests import ProblemAnalysisRequest
from app.application.problem.service import ProblemManagementService
from app.core.logging import get_logger

logger = get_logger(__name__)

router = APIRouter(
    prefix="/problems",
    tags=["Problem Management"],
)


class ProblemAnalysisRequestSchema(BaseModel):
    """API request for historical Problem analysis."""

    lookback_days: int = Field(default=90, ge=1, le=3650)
    minimum_incidents: int = Field(default=5, ge=5)
    batch_size: int = Field(default=100, ge=1, le=1000)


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


class ProblemCandidateResponseSchema(BaseModel):
    """Potential ServiceNow Problem identified during analysis."""

    short_description: str
    description: str
    category: str | None = None
    business_service: str | None = None
    configuration_item: str | None = None
    supporting_incident_sys_ids: list[str]


class ProblemAnalysisResponseSchema(BaseModel):
    """Response for dry-run Problem analysis."""

    problems_identified: list[ProblemCandidateResponseSchema]
    analyses: list[RCAAnalysisResponseSchema]
    incidents_analyzed: int
    recurring_patterns_found: int
    problems_created: int
    dry_run: bool
    message: str | None = None


@router.post(
    "/analyze",
    response_model=ProblemAnalysisResponseSchema,
    status_code=status.HTTP_200_OK,
    summary="Analyse Recurring Incidents",
    description=(
        "Identify recurring incident patterns and perform RCA. "
        "This endpoint runs in dry-run mode and does not modify ServiceNow."
    ),
)
def analyze_problems(
    request: ProblemAnalysisRequestSchema,
    service: ProblemManagementService = Depends(
        get_problem_management_service,
    ),
) -> ProblemAnalysisResponseSchema:
    """Run historical incident analysis without creating Problems."""

    logger.info("Received Problem Management analysis request.")

    application_request = ProblemAnalysisRequest(
        lookback_days=request.lookback_days,
        minimum_incidents=request.minimum_incidents,
        batch_size=request.batch_size,
        dry_run=True,
    )

    try:
        result = service.run_analysis(application_request)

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
                supporting_incident_sys_ids=problem.supporting_incident_sys_ids,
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
                evidence_incident_sys_ids=analysis.evidence_incident_sys_ids,
            )
            for analysis in result.analyses
        ],
        incidents_analyzed=result.incidents_analyzed,
        recurring_patterns_found=result.recurring_patterns_found,
        problems_created=result.problems_created,
        dry_run=result.dry_run,
        message=result.message,
    )
