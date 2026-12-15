from google import genai

from app.core.config import settings
from app.core.logging import get_logger
from app.domain.problem.entities import Problem, RCAAnalysis
from app.infrastructure.ai.rca_models import parse_rca_response
from app.infrastructure.ai.rca_prompts import build_rca_prompt

logger = get_logger(__name__)


class GeminiRCAProvider:
    """Gemini provider for root cause analysis."""

    def __init__(self):
        if not settings.ai.gemini_api_key:
            raise ValueError("Gemini API key is not configured")

        self.client = genai.Client(api_key=settings.ai.gemini_api_key)
        self.model = settings.ai.gemini_model

    def analyze(
        self,
        problem: Problem,
        incidents: list[dict],
    ) -> RCAAnalysis:
        """Analyse supporting incidents and return validated RCA."""

        prompt = build_rca_prompt(problem, incidents)

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
            )

            if not response.text:
                raise ValueError("Gemini returned an empty RCA response")

            valid_incident_sys_ids = {
                incident["sys_id"] for incident in incidents if incident.get("sys_id")
            }

            return parse_rca_response(
                response_text=response.text,
                valid_incident_sys_ids=valid_incident_sys_ids,
            )

        except Exception:
            logger.exception("Gemini RCA analysis failed")
            raise
