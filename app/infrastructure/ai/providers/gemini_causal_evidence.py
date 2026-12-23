"""
Gemini Causal Evidence Provider

Purpose:
- Extract documented causal evidence using Gemini.
- Process historical incidents in controlled batches.
- Validate structured responses and evidence quotations.
- Preserve incident identity and input ordering.

This module DOES NOT:
- Perform incident clustering.
- Confirm root causes.
- Authorize Problem creation.
- Modify ServiceNow records.
"""

from app.application.problem.causal_evidence import (
    CausalEvidenceContract,
    IncidentCausalEvidence,
)
from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.ai.causal_evidence_prompts import (
    build_causal_evidence_prompt,
    prepare_causal_evidence_incidents,
)
from app.infrastructure.ai.gemini_causal_client import (
    create_causal_gemini_client,
    generate_causal_content,
)

logger = get_logger(__name__)


# ============================================================
# Gemini Causal Evidence Provider
# ============================================================


class GeminiCausalEvidenceProvider:
    """
    Experimental Gemini provider for incident-level
    causal evidence extraction.
    """

    DEFAULT_BATCH_SIZE = 8

    def __init__(
        self,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ) -> None:

        if not settings.ai.gemini_rca_enabled:
            raise ValueError("Gemini causal analysis is disabled.")

        if not settings.ai.gemini_api_key.strip():
            raise ValueError("Gemini API key is not configured.")

        if not settings.ai.gemini_model.strip():
            raise ValueError("Gemini model is not configured.")

        if (
            isinstance(batch_size, bool)
            or not isinstance(batch_size, int)
            or batch_size < 1
        ):
            raise ValueError("Batch size must be a positive integer.")

        self._api_key = settings.ai.gemini_api_key

        self._model = settings.ai.gemini_model

        self._batch_size = batch_size

        logger.info(
            "Gemini causal evidence provider initialized. "
            "Model: %s, Batch size: %s.",
            self._model,
            self._batch_size,
        )

    # ========================================================
    # Provider Metadata
    # ========================================================

    @property
    def provider_name(self) -> str:

        return "gemini"

    @property
    def model_name(self) -> str:

        return self._model

    # ========================================================
    # Causal Evidence Extraction
    # ========================================================

    def extract(
        self,
        incidents: list[dict],
    ) -> tuple[IncidentCausalEvidence, ...]:
        """
        Extract and validate causal evidence for all incidents.

        No partial extraction results are returned if any
        batch fails validation.
        """

        # Validate all source identities before making
        # external API requests.

        prepared_incidents = prepare_causal_evidence_incidents(incidents)

        prompts = []

        for start in range(
            0,
            len(prepared_incidents),
            self._batch_size,
        ):

            batch = prepared_incidents[start : start + self._batch_size]

            prompt = build_causal_evidence_prompt(batch)

            prompts.append((batch, prompt))

        results: list[IncidentCausalEvidence] = []

        logger.info(
            "Starting Gemini causal evidence extraction. "
            "Incidents: %s, Batches: %s.",
            len(prepared_incidents),
            len(prompts),
        )

        try:

            with create_causal_gemini_client(
                api_key=self._api_key,
            ) as client:

                for batch, prompt in prompts:

                    response = generate_causal_content(
                        client=client,
                        model=self._model,
                        prompt=prompt,
                    )

                    response_text = response.text

                    if not response_text:
                        raise ValueError(
                            "Gemini returned an empty " "causal evidence response."
                        )

                    extracted = CausalEvidenceContract.parse_response(
                        response_text=response_text,
                        incidents=batch,
                    )

                    results.extend(extracted)

                    logger.info(
                        "Causal evidence batch validated. "
                        "Incidents: %s, Explicit causes: %s.",
                        len(extracted),
                        sum(item.has_explicit_cause for item in extracted),
                    )

        except Exception as exc:

            logger.error(
                "Gemini causal evidence extraction failed: %s.",
                type(exc).__name__,
            )

            raise

        logger.info(
            "Gemini causal evidence extraction completed. "
            "Total incidents: %s, Explicit causes: %s.",
            len(results),
            sum(item.has_explicit_cause for item in results),
        )

        return tuple(results)
