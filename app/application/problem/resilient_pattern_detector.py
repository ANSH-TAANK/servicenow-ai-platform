"""
Resilient Incident Pattern Detector

Purpose:
- Coordinate hybrid and deterministic pattern detection.
- Preserve incident pattern detection when semantic
  embeddings are unavailable.
- Handle unsupported semantic model configurations.
- Avoid unnecessary fallback when hybrid detection
  completes successfully.

This component does not modify ServiceNow records.
"""

from app.application.problem.hybrid_pattern_detector import (
    HybridIncidentPatternDetector,
)
from app.application.problem.hybrid_similarity_config import (
    UnsupportedSemanticModelError,
)
from app.application.problem.pattern_detector import IncidentPatternDetector
from app.core.logging import get_logger
from app.exceptions.ai import AIProviderUnavailableError

logger = get_logger(__name__)


class ResilientIncidentPatternDetector:
    """Coordinate hybrid detection and deterministic fallback."""

    def __init__(
        self,
        hybrid_detector: HybridIncidentPatternDetector | None = None,
        deterministic_detector: IncidentPatternDetector | None = None,
    ) -> None:

        self._hybrid_detector = hybrid_detector

        self._deterministic_detector = (
            deterministic_detector
            if deterministic_detector is not None
            else IncidentPatternDetector()
        )

    # --------------------------------------------------------
    # Deterministic Fallback
    # --------------------------------------------------------

    def _run_deterministic_detection(
        self,
        incidents: list[dict],
        minimum_incidents: int,
    ) -> list[list[dict]]:
        """Run the existing deterministic pattern detector."""

        logger.info("Running deterministic incident pattern detection.")

        patterns = self._deterministic_detector.detect_patterns(
            incidents=incidents,
            minimum_incidents=minimum_incidents,
        )

        logger.info(
            "Deterministic pattern detection completed. " "Recurring patterns: %s.",
            len(patterns),
        )

        return patterns

    # --------------------------------------------------------
    # Resilient Pattern Detection
    # --------------------------------------------------------

    def detect_patterns(
        self,
        incidents: list[dict],
        minimum_incidents: int = 5,
    ) -> list[list[dict]]:
        """Run hybrid detection with deterministic fallback."""

        if (
            isinstance(minimum_incidents, bool)
            or not isinstance(minimum_incidents, int)
            or minimum_incidents < 5
        ):
            raise ValueError(
                "Minimum incident threshold must be " "an integer of at least 5."
            )

        # Semantic detection may be disabled or
        # unavailable during dependency initialization.

        if self._hybrid_detector is None:

            logger.info(
                "Hybrid pattern detector is not configured. "
                "Using deterministic detection."
            )

            return self._run_deterministic_detection(
                incidents=incidents,
                minimum_incidents=minimum_incidents,
            )

        try:

            logger.info("Running hybrid incident pattern detection.")

            patterns = self._hybrid_detector.detect_patterns(
                incidents=incidents,
                minimum_incidents=minimum_incidents,
            )

            logger.info(
                "Hybrid pattern detection succeeded. " "Recurring patterns: %s.",
                len(patterns),
            )

            # An empty result is a valid successful result.
            # Do not run deterministic fallback.

            return patterns

        except AIProviderUnavailableError:

            logger.warning(
                "Semantic embedding providers are unavailable. "
                "Falling back to deterministic detection."
            )

            return self._run_deterministic_detection(
                incidents=incidents,
                minimum_incidents=minimum_incidents,
            )

        except UnsupportedSemanticModelError as exc:

            logger.warning(
                "Unsupported semantic model configuration: %s. "
                "Falling back to deterministic detection.",
                exc,
            )

            return self._run_deterministic_detection(
                incidents=incidents,
                minimum_incidents=minimum_incidents,
            )
