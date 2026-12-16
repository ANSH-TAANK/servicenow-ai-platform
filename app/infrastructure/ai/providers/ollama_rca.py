"""
Ollama RCA Provider

Purpose:
- Perform local AI-powered root cause analysis.
- Generate structured JSON responses.
- Validate RCA output and supporting incident evidence.
- Support longer RCA generation requests.
"""

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.domain.problem.entities import Problem, RCAAnalysis
from app.exceptions.ai import OllamaAPIError
from app.infrastructure.ai.rca_models import RCAProviderOutput, parse_rca_response
from app.infrastructure.ai.rca_prompts import build_rca_prompt

logger = get_logger(__name__)


class OllamaRCAProvider:
    """Ollama provider for root cause analysis."""

    # --------------------------------------------------------
    # Provider Configuration
    # --------------------------------------------------------

    REQUEST_TIMEOUT = 180.0

    GENERATION_TEMPERATURE = 0.0

    # --------------------------------------------------------
    # Initialization
    # --------------------------------------------------------

    def __init__(self) -> None:

        logger.info("Initializing Ollama RCA provider.")

        self._base_url = settings.ai.ollama_base_url
        self._model_name = settings.ai.ollama_model

        self._client = httpx.Client(
            timeout=self.REQUEST_TIMEOUT,
        )

        logger.info(
            "Ollama RCA provider initialized using model '%s'.",
            self._model_name,
        )

    # --------------------------------------------------------
    # Root Cause Analysis
    # --------------------------------------------------------

    def analyze(
        self,
        problem: Problem,
        incidents: list[dict],
    ) -> RCAAnalysis:
        """Analyse supporting incidents and return validated RCA."""

        logger.info("Generating RCA using Ollama.")

        prompt = build_rca_prompt(problem, incidents)

        try:

            response = self._client.post(
                f"{self._base_url}/api/generate",
                json={
                    "model": self._model_name,
                    "prompt": prompt,
                    "stream": False,
                    # Enforce structured RCA JSON generation.
                    "format": RCAProviderOutput.model_json_schema(),
                    # Reduce variability during RCA generation.
                    "options": {
                        "temperature": self.GENERATION_TEMPERATURE,
                    },
                },
            )

            response.raise_for_status()

            response_data = response.json()

            response_text = response_data.get("response")

            if not response_text:
                raise ValueError("Ollama returned an empty RCA response")

        except Exception as exc:

            logger.warning(
                "Ollama RCA request failed: %s",
                exc,
            )

            raise OllamaAPIError() from exc

        # ----------------------------------------------------
        # Collect valid supporting incident identifiers
        # ----------------------------------------------------

        valid_incident_sys_ids = {
            incident["sys_id"] for incident in incidents if incident.get("sys_id")
        }

        # ----------------------------------------------------
        # Validate and return structured RCA output
        # ----------------------------------------------------

        return parse_rca_response(
            response_text=response_text,
            valid_incident_sys_ids=valid_incident_sys_ids,
        )
