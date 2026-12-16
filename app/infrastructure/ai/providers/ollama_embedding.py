"""
Ollama Embedding Provider

Purpose:
- Generate semantic embeddings using local Ollama models.
- Support batch embedding generation.
- Validate embedding responses.
- Keep embedding generation independent of RCA generation.
"""

import math

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.exceptions.ai import OllamaAPIError

logger = get_logger(__name__)


class OllamaEmbeddingProvider:
    """Local semantic embedding provider using Ollama."""

    def __init__(self) -> None:
        self._base_url = settings.ai.ollama_base_url.rstrip("/")
        self._model_name = settings.ai.ollama_embedding_model
        self._timeout = settings.ai.embedding_timeout

        logger.info(
            "Ollama embedding provider initialized using model '%s'.",
            self._model_name,
        )

    @property
    def provider_name(self) -> str:
        """Return the provider name."""
        return "ollama"

    @property
    def model_name(self) -> str:
        """Return the embedding model name."""
        return self._model_name

    @staticmethod
    def _validate_embeddings(
        embeddings: object,
        expected_count: int,
    ) -> list[list[float]]:
        """Validate embedding count, dimensions and values."""

        if not isinstance(embeddings, list):
            raise ValueError("Invalid embedding response format.")

        if len(embeddings) != expected_count:
            raise ValueError("Embedding count does not match input count.")

        validated_embeddings: list[list[float]] = []
        expected_dimension: int | None = None

        for vector in embeddings:
            if not isinstance(vector, list) or not vector:
                raise ValueError("Invalid or empty embedding vector.")

            if expected_dimension is None:
                expected_dimension = len(vector)

            if len(vector) != expected_dimension:
                raise ValueError("Inconsistent embedding dimensions.")

            validated_vector: list[float] = []

            for value in vector:
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    raise ValueError("Embedding contains a non-numeric value.")

                numeric_value = float(value)

                if not math.isfinite(numeric_value):
                    raise ValueError("Embedding contains a non-finite value.")

                validated_vector.append(numeric_value)

            if not any(validated_vector):
                raise ValueError("Embedding contains a zero vector.")

            validated_embeddings.append(validated_vector)

        return validated_embeddings

    def embed(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """Generate embeddings for a batch of input texts."""

        if not texts:
            return []

        if any(not isinstance(text, str) or not text.strip() for text in texts):
            raise ValueError("Embedding inputs must be non-empty strings.")

        logger.info(
            "Generating Ollama embeddings for %s texts.",
            len(texts),
        )

        try:
            with httpx.Client(timeout=self._timeout) as client:
                response = client.post(
                    f"{self._base_url}/api/embed",
                    json={
                        "model": self._model_name,
                        "input": texts,
                        "truncate": False,
                    },
                )

                response.raise_for_status()

                response_data = response.json()

                embeddings = self._validate_embeddings(
                    embeddings=response_data.get("embeddings"),
                    expected_count=len(texts),
                )

        except Exception as exc:
            logger.warning(
                "Ollama embedding generation failed: %s",
                type(exc).__name__,
            )
            raise OllamaAPIError() from exc

        logger.info(
            "Generated %s embeddings with %s dimensions.",
            len(embeddings),
            len(embeddings[0]),
        )

        return embeddings
