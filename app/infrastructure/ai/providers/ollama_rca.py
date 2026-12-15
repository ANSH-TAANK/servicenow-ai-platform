import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.domain.problem.entities import Problem, RCAAnalysis
from app.exceptions.ai import OllamaAPIError
from app.infrastructure.ai.rca_models import parse_rca_response
from app.infrastructure.ai.rca_prompts import build_rca_prompt

logger = get_logger(__name__)


class OllamaRCAProvider:
    """Ollama provider for root cause analysis."""

    def __init__(self) -> None:
        logger.info("Initializing Ollama RCA provider.")

        self._base_url = settings.ai.ollama_base_url
        self._model_name = settings.ai.ollama_model

        self._client = httpx.Client(timeout=60)

        logger.info(
            "Ollama RCA provider initialized using model '%s'.",
            self._model_name,
        )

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
                },
            )

            response.raise_for_status()
            response_data = response.json()
            response_text = response_data.get("response")

            if not response_text:
                raise ValueError("Ollama returned an empty RCA response")

        except Exception as exc:
            logger.warning("Ollama RCA request failed: %s", exc)
            raise OllamaAPIError() from exc

        valid_incident_sys_ids = {
            incident["sys_id"] for incident in incidents if incident.get("sys_id")
        }

        return parse_rca_response(
            response_text=response_text,
            valid_incident_sys_ids=valid_incident_sys_ids,
        )
