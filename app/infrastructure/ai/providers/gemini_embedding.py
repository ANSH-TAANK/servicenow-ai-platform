"""
Gemini Embedding Provider

Purpose:
- Generate semantic embeddings using Gemini.
- Provide an optional cloud-based embedding provider.
- Support batch embedding generation.
- Validate embedding responses.
"""

import math

from google import genai
from google.genai import types

from app.core.config import settings
from app.core.logging import get_logger
from app.exceptions.ai import AIProviderConfigurationError, GeminiAPIError

logger = get_logger(__name__)


class GeminiEmbeddingProvider:
    """Cloud-based semantic embedding provider using Gemini."""

    SUPPORTED_MODEL = "gemini-embedding-001"
    OUTPUT_DIMENSION = 768

    def __init__(self) -> None:

        if not settings.ai.embedding_enabled:
            raise AIProviderConfigurationError("Semantic embeddings are disabled.")

        if not settings.ai.gemini_embedding_enabled:
            raise AIProviderConfigurationError("Gemini embeddings are disabled.")

        if not settings.ai.gemini_api_key.strip():
            raise AIProviderConfigurationError("Gemini API key is not configured.")

        model_name = settings.ai.gemini_embedding_model

        if not model_name or not model_name.strip():
            raise AIProviderConfigurationError(
                "Gemini embedding model is not configured."
            )

        if model_name != self.SUPPORTED_MODEL:
            raise AIProviderConfigurationError("Unsupported Gemini embedding model.")

        self._model_name = model_name
        self._api_key = settings.ai.gemini_api_key
        self._timeout = settings.ai.embedding_timeout

        logger.info(
            "Gemini embedding provider initialized using model '%s'.",
            self._model_name,
        )

    @property
    def provider_name(self) -> str:
        """Return the provider name."""
        return "gemini"

    @property
    def model_name(self) -> str:
        """Return the embedding model name."""
        return self._model_name

    @classmethod
    def _validate_embeddings(
        cls,
        embeddings: object,
        expected_count: int,
    ) -> list[list[float]]:
        """Validate embedding count, dimensions and values."""

        if not isinstance(embeddings, list):
            raise ValueError("Invalid Gemini embedding response format.")

        if len(embeddings) != expected_count:
            raise ValueError("Embedding count does not match input count.")

        validated_embeddings: list[list[float]] = []

        for vector in embeddings:

            if not isinstance(vector, list) or not vector:
                raise ValueError("Invalid or empty embedding vector.")

            if len(vector) != cls.OUTPUT_DIMENSION:
                raise ValueError("Unexpected Gemini embedding dimensions.")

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
            "Generating Gemini embeddings for %s texts.",
            len(texts),
        )

        try:
            with genai.Client(
                api_key=self._api_key,
                vertexai=False,
                http_options=types.HttpOptions(
                    timeout=self._timeout * 1000,
                ),
            ) as client:

                response = client.models.embed_content(
                    model=self._model_name,
                    contents=texts,
                    config=types.EmbedContentConfig(
                        task_type="CLUSTERING",
                        output_dimensionality=self.OUTPUT_DIMENSION,
                    ),
                )

                if response.embeddings is None:
                    raise ValueError("Gemini returned no embeddings.")

                raw_embeddings = [embedding.values for embedding in response.embeddings]

                embeddings = self._validate_embeddings(
                    embeddings=raw_embeddings,
                    expected_count=len(texts),
                )

        except Exception as exc:
            logger.warning(
                "Gemini embedding generation failed: %s",
                type(exc).__name__,
            )

            raise GeminiAPIError("Gemini embedding generation failed.") from exc

        logger.info(
            "Generated %s Gemini embeddings with %s dimensions.",
            len(embeddings),
            len(embeddings[0]),
        )

        return embeddings
