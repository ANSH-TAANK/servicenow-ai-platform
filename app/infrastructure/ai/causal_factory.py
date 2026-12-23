"""
Causal Pattern Detector Factory

Purpose:
- Configure Gemini as the primary causal analysis provider.
- Configure Ollama as the local fallback.
- Restart causal analysis following eligible provider failures.
- Preserve validation and minimum incident requirements.
"""

import httpx
from google.genai import errors

from app.application.problem.causal_pattern_detector import (
    CausalIncidentPatternDetector,
)
from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.ai.providers.gemini_causal_evidence import (
    GeminiCausalEvidenceProvider,
)
from app.infrastructure.ai.providers.gemini_causal_grouping import (
    GeminiCausalGroupingProvider,
)
from app.infrastructure.ai.providers.ollama_causal import OllamaCausalProvider

logger = get_logger(__name__)


# ============================================================
# Resilient Causal Pattern Detector
# ============================================================


class CausalPatternDetectorWithFallback:

    RETRYABLE_STATUS_CODES = frozenset(
        {
            429,
            500,
            502,
            503,
            504,
        }
    )

    def __init__(
        self,
        primary: CausalIncidentPatternDetector,
        fallback: CausalIncidentPatternDetector,
    ) -> None:

        self._primary = primary
        self._fallback = fallback

    # ========================================================
    # Pattern Detection
    # ========================================================

    def detect_patterns(
        self,
        incidents: list[dict],
        minimum_incidents: int = 5,
    ) -> list[list[dict]]:

        try:

            return self._primary.detect_patterns(
                incidents=incidents,
                minimum_incidents=minimum_incidents,
            )

        except errors.APIError as exc:

            if exc.code not in self.RETRYABLE_STATUS_CODES:
                raise

            logger.warning(
                "Gemini causal analysis unavailable. "
                "Status: %s. Switching to Ollama.",
                exc.code,
            )

        except httpx.TransportError as exc:

            logger.warning(
                "Gemini causal transport failure: %s. " "Switching to Ollama.",
                type(exc).__name__,
            )

        return self._fallback.detect_patterns(
            incidents=incidents,
            minimum_incidents=minimum_incidents,
        )


# ============================================================
# Causal Pattern Detector Factory
# ============================================================


def get_causal_pattern_detector(
    *,
    enable_ollama_fallback: bool = False,
) -> CausalIncidentPatternDetector | CausalPatternDetectorWithFallback:

    if not settings.ai.gemini_rca_enabled:

        raise ValueError("Gemini must be enabled for causal pattern detection.")

    gemini_detector = CausalIncidentPatternDetector(
        evidence_provider=GeminiCausalEvidenceProvider(),
        grouping_provider=GeminiCausalGroupingProvider(),
    )

    if not enable_ollama_fallback:

        logger.info(
            "Gemini causal detector configured. "
            "Experimental Ollama causal fallback disabled."
        )

        return gemini_detector

    ollama_provider = OllamaCausalProvider()

    ollama_detector = CausalIncidentPatternDetector(
        evidence_provider=ollama_provider,
        grouping_provider=ollama_provider,
    )

    logger.info(
        "Gemini causal detector configured with " "experimental Ollama fallback."
    )

    return CausalPatternDetectorWithFallback(
        primary=gemini_detector,
        fallback=ollama_detector,
    )
