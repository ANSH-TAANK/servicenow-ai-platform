"""
Gemini Causal Grouping Provider
"""

from app.application.problem.causal_evidence import (
    IncidentCausalEvidence,
)
from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.ai.causal_grouping_prompts import (
    build_causal_grouping_prompt,
)
from app.infrastructure.ai.gemini_causal_client import (
    create_causal_gemini_client,
    generate_causal_content,
)

logger = get_logger(__name__)


class GeminiCausalGroupingProvider:

    def __init__(self) -> None:

        if not settings.ai.gemini_rca_enabled:
            raise ValueError("Gemini causal analysis is disabled.")

        if not settings.ai.gemini_api_key.strip():
            raise ValueError("Gemini API key is not configured.")

        if not settings.ai.gemini_model.strip():
            raise ValueError("Gemini model is not configured.")

        self._api_key = settings.ai.gemini_api_key
        self._model = settings.ai.gemini_model

    def group(
        self,
        *,
        incidents: list[dict],
        evidence: tuple[IncidentCausalEvidence, ...],
    ) -> str:

        prompt = build_causal_grouping_prompt(
            incidents=incidents,
            evidence=evidence,
        )

        logger.info(
            "Starting Gemini causal grouping. Incidents: %s.",
            len(evidence),
        )

        try:

            with create_causal_gemini_client(
                api_key=self._api_key,
            ) as client:

                response = generate_causal_content(
                    client=client,
                    model=self._model,
                    prompt=prompt,
                )

                if not response.text:
                    raise ValueError(
                        "Gemini returned an empty causal grouping response."
                    )

                return response.text

        except Exception as exc:

            logger.error(
                "Gemini causal grouping failed: %s.",
                type(exc).__name__,
            )

            raise
