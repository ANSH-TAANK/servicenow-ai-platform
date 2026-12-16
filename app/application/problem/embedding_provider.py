"""
Embedding Provider Abstraction

Purpose:
- Define a common contract for semantic embedding providers.
- Keep application logic independent of AI infrastructure.
- Support batch embedding generation.
- Enable interchangeable embedding providers.
"""

from typing import Protocol


class EmbeddingProvider(Protocol):
    """Common interface for semantic embedding providers."""

    @property
    def provider_name(self) -> str:
        """Return the embedding provider name."""
        ...

    @property
    def model_name(self) -> str:
        """Return the embedding model name."""
        ...

    def embed(
        self,
        texts: list[str],
    ) -> list[list[float]]:
        """
        Generate embeddings for a batch of input texts.

        Contract:
        - Return one embedding for each input text.
        - Preserve the original input order.
        - Return vectors with consistent dimensions.
        - Return an empty list for empty input.
        - Raise an exception if embedding generation fails.
        - Never return partial batch results.

        Args:
            texts: Input texts to convert into embeddings.

        Returns:
            List of embedding vectors.
        """
        ...
