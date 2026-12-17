"""
Problem Management Dependencies

Purpose:
- Provide ProblemManagementService instances.
- Configure the RCA provider pipeline.
- Configure semantic embedding infrastructure.
- Initialize hybrid incident pattern detection.
- Configure advanced Problem duplicate detection.
- Share embedding infrastructure within each analysis dependency.
- Preserve deterministic behavior when embeddings are disabled.
"""

from app.api.dependencies.servicenow import get_servicenow_client
from app.application.problem.duplicate_detector import ProblemDuplicateDetector
from app.application.problem.embedding_orchestrator import EmbeddingOrchestrator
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
# Shared Embedding Dependency
# ============================================================


def _get_problem_embedding_orchestrator() -> EmbeddingOrchestrator | None:
    """Create one embedding orchestrator for an enabled analysis workflow."""

    if not settings.ai.embedding_enabled:
        return None

    return get_embedding_orchestrator(batch_size=32)


# ============================================================
# Pattern Detector Dependencies
# ============================================================


def get_problem_pattern_detector(
    *,
    embedding_orchestrator: EmbeddingOrchestrator | None = None,
) -> ResilientIncidentPatternDetector:
    """Configure hybrid detection with deterministic fallback."""

    hybrid_detector: HybridIncidentPatternDetector | None = None

    if settings.ai.embedding_enabled:

        if embedding_orchestrator is None:
            embedding_orchestrator = get_embedding_orchestrator(batch_size=32)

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
    """Configure advanced duplicate detection with optional semantics."""

    if not settings.ai.embedding_enabled:
        logger.info(
            "Semantic embeddings are disabled. "
            "Using advanced deterministic Problem duplicate screening."
        )

        return ProblemDuplicateDetector()

    if embedding_orchestrator is None:
        embedding_orchestrator = get_embedding_orchestrator(batch_size=32)

    logger.info("Semantic Problem duplicate detector configured.")

    # Do not silently remove semantic screening if the enabled
    # orchestrator has no available providers. The duplicate detector
    # handles runtime unavailability conservatively.
    return ProblemDuplicateDetector(
        embedding_orchestrator=embedding_orchestrator,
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
    - Advanced duplicate detection.
    - A shared embedding orchestrator when embeddings are enabled.
    """

    servicenow_client = get_servicenow_client()

    servicenow_service = ServiceNowProblemService(
        client=servicenow_client,
    )

    rca_orchestrator = RCAOrchestrator(
        providers=get_rca_providers(),
    )

    # Both detectors receive the same orchestrator instance. Each
    # embedding request still uses one provider/model for its whole batch.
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
