"""
Ollama Causal Provider

Purpose:
- Extract documented causal evidence using a local AI model.
- Group incidents using validated causal evidence.
- Provide a local fallback for Gemini causal analysis.

This module DOES NOT:
- Confirm root causes.
- Authorize Problem creation.
- Modify ServiceNow records.
"""

import httpx
from pydantic import TypeAdapter
from typing_extensions import TypedDict

from app.application.problem.causal_evidence import (
    CausalEvidenceContract,
    IncidentCausalEvidence,
)
from app.core.config import settings
from app.core.logging import get_logger
from app.exceptions.ai import OllamaAPIError
from app.infrastructure.ai.causal_evidence_prompts import (
    build_causal_evidence_prompt,
    prepare_causal_evidence_incidents,
)
from app.infrastructure.ai.causal_grouping_prompts import build_causal_grouping_prompt

logger = get_logger(__name__)


# ============================================================
# Structured Response Schemas
# ============================================================


class CausalEvidenceOutput(TypedDict):
    incidents: list[IncidentCausalEvidence]


class CausalGroupOutput(TypedDict):
    cause_signature: str
    incident_sys_ids: list[str]


class CausalGroupingOutput(TypedDict):
    groups: list[CausalGroupOutput]
    unassigned_incident_sys_ids: list[str]


CAUSAL_EVIDENCE_RESPONSE_SCHEMA = TypeAdapter(CausalEvidenceOutput).json_schema()

CAUSAL_GROUPING_RESPONSE_SCHEMA = TypeAdapter(CausalGroupingOutput).json_schema()


# ============================================================
# Ollama Causal Provider
# ============================================================


class OllamaCausalProvider:
    """
    Local provider implementing both causal evidence
    extraction and causal grouping.
    """

    DEFAULT_BATCH_SIZE = 2
    REQUEST_TIMEOUT = 180.0
    CONTEXT_WINDOW = 8192
    GENERATION_TEMPERATURE = 0.0

    # ========================================================
    # Initialization
    # ========================================================

    def __init__(
        self,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ) -> None:

        if (
            isinstance(batch_size, bool)
            or not isinstance(batch_size, int)
            or batch_size < 1
        ):
            raise ValueError("Batch size must be a positive integer.")

        self._base_url = settings.ai.ollama_base_url.strip().rstrip("/")
        self._model_name = settings.ai.ollama_model.strip()

        if not self._base_url:
            raise ValueError("Ollama base URL is not configured.")

        if not self._model_name:
            raise ValueError("Ollama model is not configured.")

        self._batch_size = batch_size

        logger.info(
            "Ollama causal provider initialized. " "Model: %s, Batch size: %s.",
            self._model_name,
            self._batch_size,
        )

    # ========================================================
    # Provider Metadata
    # ========================================================

    @property
    def provider_name(self) -> str:
        return "ollama"

    @property
    def model_name(self) -> str:
        return self._model_name

    # ========================================================
    # Shared JSON Generation
    # ========================================================

    def _generate_json(
        self,
        prompt: str,
        *,
        response_schema: dict,
    ) -> str:

        try:

            with httpx.Client(
                timeout=self.REQUEST_TIMEOUT,
            ) as client:

                response = client.post(
                    f"{self._base_url}/api/generate",
                    json={
                        "model": self._model_name,
                        "prompt": prompt,
                        "stream": False,
                        "format": response_schema,
                        "options": {
                            "temperature": self.GENERATION_TEMPERATURE,
                            "num_ctx": self.CONTEXT_WINDOW,
                        },
                    },
                )

                response.raise_for_status()

                payload = response.json()

        except httpx.HTTPError as exc:

            logger.warning(
                "Ollama causal request failed: %s.",
                type(exc).__name__,
            )

            raise OllamaAPIError() from exc

        if not isinstance(payload, dict):
            raise ValueError("Invalid Ollama response structure.")

        if payload.get("done") is not True:
            raise ValueError("Ollama generation did not complete.")

        if payload.get("done_reason") == "length":
            raise ValueError("Ollama causal response was truncated.")

        response_text = payload.get("response")

        if not isinstance(response_text, str) or not response_text.strip():
            raise ValueError("Ollama returned an empty causal response.")

        return response_text

    # ========================================================
    # Causal Evidence Extraction
    # ========================================================

    def extract(
        self,
        incidents: list[dict],
    ) -> tuple[IncidentCausalEvidence, ...]:

        prepared = prepare_causal_evidence_incidents(incidents)

        results: list[IncidentCausalEvidence] = []

        logger.info(
            "Starting Ollama causal evidence extraction. Incidents: %s.",
            len(prepared),
        )

        for start in range(
            0,
            len(prepared),
            self._batch_size,
        ):

            batch = prepared[start : start + self._batch_size]

            prompt = build_causal_evidence_prompt(batch)

            response_text = self._generate_json(
                prompt,
                response_schema=CAUSAL_EVIDENCE_RESPONSE_SCHEMA,
            )

            # Schema-constrained generation does not replace strict
            # incident identity and original quotation validation.
            evidence = CausalEvidenceContract.parse_response(
                response_text=response_text,
                incidents=batch,
            )

            results.extend(evidence)

        logger.info(
            "Ollama causal evidence extraction completed. "
            "Incidents: %s, Explicit causes: %s.",
            len(results),
            sum(item.has_explicit_cause for item in results),
        )

        return tuple(results)

    # ========================================================
    # Causal Grouping
    # ========================================================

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
            "Starting Ollama causal grouping. Incidents: %s.",
            len(incidents),
        )

        return self._generate_json(
            prompt,
            response_schema=CAUSAL_GROUPING_RESPONSE_SCHEMA,
        )
