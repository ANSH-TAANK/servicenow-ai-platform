
"""
Embedding Orchestrator

Purpose:
- Manage embedding providers in priority order.
- Support automatic provider failover.
- Process large input batches in smaller chunks.
- Prevent mixing embeddings from different providers.
- Return provider and model information with embeddings.
"""

import math
from dataclasses import dataclass

from app.application.problem.embedding_provider import (
    EmbeddingProvider,
)
from app.core.logging import get_logger
from app.exceptions.ai import AIProviderUnavailableError

logger = get_logger(__name__)


# ============================================================
# Embedding Result
# ============================================================


@dataclass
class EmbeddingResult:
    """Result of successful embedding generation."""

    provider_name: str
    model_name: str
    embeddings: list[list[float]]

    @property
    def dimensions(self) -> int:
        """Return embedding vector dimensions."""

        if not self.embeddings:
            return 0

        return len(self.embeddings[0])

    @property
    def count(self) -> int:
        """Return the number of generated embeddings."""

        return len(self.embeddings)


# ============================================================
# Embedding Orchestrator
# ============================================================


class EmbeddingOrchestrator:
    """Orchestrate embedding providers with automatic failover."""

    def __init__(
        self,
        providers: list[EmbeddingProvider],
        batch_size: int = 32,
    ) -> None:

        if batch_size <= 0:
            raise ValueError(
                "Embedding batch size must be greater than zero."
            )

        self._providers = list(providers)
        self._batch_size = batch_size

        logger.info(
            "Embedding orchestrator initialized with %s providers "
            "and batch size %s.",
            len(self._providers),
            self._batch_size,
        )

    # ========================================================
    # Embedding Validation
    # ========================================================

    @staticmethod
    def _validate_batch(
        embeddings: list[list[float]],
        expected_count: int,
        expected_dimension: int | None = None,
    ) -> int:
        """Validate a batch and return its embedding dimension."""

        if not isinstance(embeddings, list):
            raise ValueError(
                "Invalid embedding batch format."
            )

        if len(embeddings) != expected_count:
            raise ValueError(
                "Embedding count does not match input count."
            )

        for vector in embeddings:

            if not isinstance(vector, list) or not vector:
                raise ValueError(
                    "Invalid or empty embedding vector."
                )

            if expected_dimension is None:
                expected_dimension = len(vector)

            if len(vector) != expected_dimension:
                raise ValueError(
                    "Inconsistent embedding dimensions."
                )

            for value in vector:

                if isinstance(value, bool) or not isinstance(
                    value, (int, float)
                ):
                    raise ValueError(
                        "Embedding contains a non-numeric value."
                    )

                if not math.isfinite(value):
                    raise ValueError(
                        "Embedding contains a non-finite value."
                    )

            if not any(vector):
                raise ValueError(
                    "Embedding contains a zero vector."
                )

        if expected_dimension is None:
            raise ValueError(
                "Unable to determine embedding dimensions."
            )

        return expected_dimension

    # ========================================================
    # Provider Batch Processing
    # ========================================================

    def _generate_with_provider(
        self,
        provider: EmbeddingProvider,
        texts: list[str],
    ) -> list[list[float]]:
        """Generate the complete embedding batch using one provider."""

        all_embeddings: list[list[float]] = []

        expected_dimension: int | None = None

        for start in range(
            0,
            len(texts),
            self._batch_size,
        ):

            batch = texts[
                start : start + self._batch_size
            ]

            batch_embeddings = provider.embed(batch)

            expected_dimension = self._validate_batch(
                embeddings=batch_embeddings,
                expected_count=len(batch),
                expected_dimension=expected_dimension,
            )

            all_embeddings.extend(batch_embeddings)

        return all_embeddings

    # ========================================================
    # Public Embedding Workflow
    # ========================================================

    def embed(
        self,
        texts: list[str],
    ) -> EmbeddingResult:
        """Generate embeddings with automatic provider fallback."""

        if not texts:
            return EmbeddingResult(
                provider_name="none",
                model_name="none",
                embeddings=[],
            )

        if any(
            not isinstance(text, str) or not text.strip()
            for text in texts
        ):
            raise ValueError(
                "Embedding inputs must be non-empty strings."
            )

        if not self._providers:
            raise AIProviderUnavailableError(
                "No embedding providers are configured."
            )

        last_exception: Exception | None = None

        for provider in self._providers:

            provider_name = provider.__class__.__name__

            try:

                provider_name = provider.provider_name
                model_name = provider.model_name

                logger.info(
                    "Generating embeddings using provider '%s' "
                    "and model '%s'. Input count: %s.",
                    provider_name,
                    model_name,
                    len(texts),
                )

                embeddings = self._generate_with_provider(
                    provider=provider,
                    texts=texts,
                )

                result = EmbeddingResult(
                    provider_name=provider_name,
                    model_name=model_name,
                    embeddings=embeddings,
                )

                logger.info(
                    "Embedding generation completed using '%s'. "
                    "Count: %s. Dimensions: %s.",
                    result.provider_name,
                    result.count,
                    result.dimensions,
                )

                return result

            except Exception as exc:

                last_exception = exc

                logger.warning(
                    "Embedding provider '%s' failed: %s. "
                    "Discarding its batch and trying the next provider.",
                    provider_name,
                    type(exc).__name__,
                )

        logger.error(
            "All configured embedding providers failed."
        )

        raise AIProviderUnavailableError(
            "All embedding providers failed."
        ) from last_exception
