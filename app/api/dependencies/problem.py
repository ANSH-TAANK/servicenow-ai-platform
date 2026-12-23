"""
Problem Management Dependencies

Purpose:
- Provide ProblemManagementService instances.
- Configure the RCA provider pipeline.
- Configure semantic embedding infrastructure.
- Configure causal or hybrid incident pattern detection.
- Configure advanced Problem duplicate detection.
- Share embedding infrastructure within each analysis dependency.
- Preserve deterministic behavior when embeddings are disabled.
- Provide candidate approval application services.
- Enforce authorization for historical Problem analysis.
"""

from uuid import UUID

from fastapi import Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.ai import get_ai_provider_dependency
from app.api.dependencies.auth import get_current_user_id
from app.api.dependencies.servicenow import get_servicenow_client
from app.application.problem.access_policy import (
    ProblemAccessDeniedError,
    ProblemAccessPolicy,
)
from app.application.problem.candidate_approval_service import (
    ProblemCandidateApprovalService,
)
from app.application.problem.duplicate_detector import ProblemDuplicateDetector
from app.application.problem.embedding_orchestrator import EmbeddingOrchestrator
from app.application.problem.execution_service import ProblemCandidateExecutionService
from app.application.problem.hybrid_pattern_detector import (
    HybridIncidentPatternDetector,
)
from app.application.problem.rca_orchestrator import RCAOrchestrator
from app.application.problem.resilient_pattern_detector import (
    ResilientIncidentPatternDetector,
)
from app.application.problem.routing_service import ProblemRoutingService
from app.application.problem.service import PatternDetector, ProblemManagementService
from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.ai.causal_factory import get_causal_pattern_detector
from app.infrastructure.ai.embedding_factory import get_embedding_orchestrator
from app.infrastructure.ai.providers.gemini_duplicate_relevance import (
    GeminiDuplicateRelevanceProvider,
)
from app.infrastructure.ai.rca_factory import get_rca_providers
from app.infrastructure.database.session import get_db
from app.infrastructure.servicenow.assignment_service import ServiceNowAssignmentService
from app.infrastructure.servicenow.incident_link_service import (
    ServiceNowIncidentLinkService,
)
from app.infrastructure.servicenow.problem_service import ServiceNowProblemService
from app.infrastructure.servicenow.problem_write_service import (
    ServiceNowProblemWriteService,
)

logger = get_logger(__name__)


# ============================================================
# Problem Analysis Authorization
# ============================================================


async def require_problem_analysis_access(
    user_id: UUID = Depends(get_current_user_id),
    db: AsyncSession = Depends(get_db),
) -> None:
    """
    Require authorized submitter access before allowing
    historical incident analysis.
    """

    policy = ProblemAccessPolicy(db)

    try:

        await policy.require_submitter(
            user_id,
        )

    except ProblemAccessDeniedError as exc:

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Problem Management access denied.",
        ) from exc

    finally:

        await db.rollback()


# ============================================================
# Shared Embedding Dependency
# ============================================================


def _get_problem_embedding_orchestrator() -> EmbeddingOrchestrator | None:
    """
    Create one embedding orchestrator for an enabled
    analysis workflow.
    """

    if not settings.ai.embedding_enabled:

        return None

    return get_embedding_orchestrator(
        batch_size=32,
    )


# ============================================================
# Pattern Detector Dependencies
# ============================================================


def get_problem_pattern_detector(
    *,
    embedding_orchestrator: EmbeddingOrchestrator | None = None,
) -> PatternDetector:
    """
    Configure experimental Gemini causal detection
    or the existing resilient incident pattern detector.
    """

    # ========================================================
    # Experimental Causal Pattern Detection
    # ========================================================

    if settings.ai.problem_causal_detection_enabled:

        logger.info("Gemini causal incident pattern detector configured.")

        return get_causal_pattern_detector(
            enable_ollama_fallback=False,
        )

    # ========================================================
    # Existing Hybrid Pattern Detection
    # ========================================================

    hybrid_detector: HybridIncidentPatternDetector | None = None

    if settings.ai.embedding_enabled:

        if embedding_orchestrator is None:

            embedding_orchestrator = get_embedding_orchestrator(
                batch_size=32,
            )

        hybrid_detector = HybridIncidentPatternDetector(
            embedding_orchestrator=embedding_orchestrator,
        )

        logger.info("Hybrid incident pattern detector configured.")

    else:

        logger.info(
            "Semantic embeddings are disabled. "
            "Using deterministic incident pattern detection."
        )

    return ResilientIncidentPatternDetector(
        hybrid_detector=hybrid_detector,
    )


# ============================================================
# Duplicate Detector Dependencies
# ============================================================


def get_problem_duplicate_detector(
    *,
    embedding_orchestrator: EmbeddingOrchestrator | None = None,
) -> ProblemDuplicateDetector:
    """
    Configure deterministic, semantic and optional
    AI-assisted duplicate relevance screening.
    """

    if not settings.ai.embedding_enabled:

        logger.info(
            "Semantic embeddings are disabled. "
            "Using advanced deterministic Problem duplicate screening."
        )

        return ProblemDuplicateDetector()

    if embedding_orchestrator is None:

        embedding_orchestrator = get_embedding_orchestrator(
            batch_size=32,
        )

    relevance_provider = None

    if settings.ai.problem_causal_detection_enabled:

        relevance_provider = GeminiDuplicateRelevanceProvider()

        logger.info("Automatic Gemini duplicate relevance review configured.")

    logger.info("Semantic Problem duplicate detector configured.")

    return ProblemDuplicateDetector(
        embedding_orchestrator=embedding_orchestrator,
        relevance_provider=relevance_provider,
    )


# ============================================================
# Problem Management Dependencies
# ============================================================


def get_problem_management_service() -> ProblemManagementService:
    """
    Return a ProblemManagementService with:

    - ServiceNow access.
    - RCA provider pipeline.
    - Causal or resilient incident pattern detection.
    - Advanced duplicate detection.
    - Shared embedding infrastructure.
    """

    servicenow_client = get_servicenow_client()

    servicenow_service = ServiceNowProblemService(
        client=servicenow_client,
    )

    rca_orchestrator = RCAOrchestrator(
        providers=get_rca_providers(),
    )

    embedding_orchestrator = _get_problem_embedding_orchestrator()

    pattern_detector = get_problem_pattern_detector(
        embedding_orchestrator=embedding_orchestrator,
    )

    duplicate_detector = get_problem_duplicate_detector(
        embedding_orchestrator=embedding_orchestrator,
    )

    return ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_orchestrator,
        pattern_detector=pattern_detector,
        duplicate_detector=duplicate_detector,
    )


# ============================================================
# Candidate Submission Dependency
# ============================================================


async def get_problem_candidate_submission_service(
    db: AsyncSession = Depends(get_db),
    analysis_service: ProblemManagementService = Depends(
        get_problem_management_service,
    ),
) -> ProblemCandidateApprovalService:
    """
    Provide a candidate submission service with
    historical analysis and AI capabilities.
    """

    return ProblemCandidateApprovalService(
        db=db,
        analysis_service=analysis_service,
    )


# ============================================================
# Candidate Review Dependency
# ============================================================


async def get_problem_candidate_approval_service(
    db: AsyncSession = Depends(get_db),
) -> ProblemCandidateApprovalService:
    """
    Provide candidate retrieval and approval operations.

    AI providers are not required for these operations.
    """

    return ProblemCandidateApprovalService(
        db=db,
    )


# ============================================================
# Candidate Execution Dependency
# ============================================================


# ============================================================
# Candidate Execution Dependency
# ============================================================


async def get_problem_candidate_execution_service(
    db: AsyncSession = Depends(get_db),
) -> ProblemCandidateExecutionService:
    """
    Execute approved Problem candidates with automatic
    incident linking and RCA-based assignment routing.
    """

    client = get_servicenow_client()

    assignment_service = ServiceNowAssignmentService(
        client=client,
    )

    routing_service = ProblemRoutingService(
        provider=get_ai_provider_dependency(),
        servicenow=client,
        assignment_service=assignment_service,
    )

    return ProblemCandidateExecutionService(
        db=db,
        servicenow_service=ServiceNowProblemService(
            client=client,
        ),
        write_service=ServiceNowProblemWriteService(
            client=client,
        ),
        duplicate_detector=get_problem_duplicate_detector(),
        incident_link_service=ServiceNowIncidentLinkService(
            client=client,
        ),
        routing_service=routing_service,
    )


# ============================================================
# Candidate Reconciliation Dependency
# ============================================================


async def get_problem_candidate_reconciliation_service(
    db: AsyncSession = Depends(get_db),
) -> ProblemCandidateExecutionService:
    """
    Recover uncertain Problem creation outcomes.

    Reconciliation requires ServiceNow access but does not
    require RCA or semantic embedding providers.
    """

    client = get_servicenow_client()

    return ProblemCandidateExecutionService(
        db=db,
        servicenow_service=ServiceNowProblemService(
            client=client,
        ),
        write_service=ServiceNowProblemWriteService(
            client=client,
        ),
    )
