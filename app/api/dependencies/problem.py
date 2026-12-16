"""
Problem Management Dependencies

Purpose:
- Provide ProblemManagementService instances.
- Configure the RCA provider pipeline.
- Configure semantic embedding infrastructure.
- Initialize hybrid incident pattern detection.
- Preserve deterministic pattern detection fallback.
"""

from app.api.dependencies.servicenow import get_servicenow_client
from app.application.problem.hybrid_pattern_detector import (
    HybridIncidentPatternDetector,
)
from app.application.problem.rca_orchestrator import RCAOrchestrator
from app.application.problem.resilient_pattern_detector import (
    ResilientIncidentPatternDetector,
)
from app.application.problem.service import ProblemManagementService
from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.ai.embedding_factory import get_embedding_orchestrator
from app.infrastructure.ai.rca_factory import get_rca_providers
from app.infrastructure.servicenow.problem_service import ServiceNowProblemService

logger = get_logger(__name__)


# ============================================================
# Pattern Detector Dependencies
# ============================================================


def get_problem_pattern_detector() -> ResilientIncidentPatternDetector:
    """Configure hybrid detection with deterministic fallback."""

    hybrid_detector: HybridIncidentPatternDetector | None = None

    if settings.ai.embedding_enabled:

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
# Problem Management Dependencies
# ============================================================


def get_problem_management_service() -> ProblemManagementService:
    """
    Return a ProblemManagementService with:
    - ServiceNow access.
    - RCA provider pipeline.
    - Resilient incident pattern detection.
    """

    servicenow_client = get_servicenow_client()

    servicenow_service = ServiceNowProblemService(
        client=servicenow_client,
    )

    rca_orchestrator = RCAOrchestrator(
        providers=get_rca_providers(),
    )

    pattern_detector = get_problem_pattern_detector()

    return ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_orchestrator,
        pattern_detector=pattern_detector,
    )
