"""
Embedding Provider Factory

Purpose:
- Initialize available semantic embedding providers.
- Respect application embedding configuration.
- Register providers in fallback priority order.
- Create the embedding orchestrator.
- Support graceful degradation when embeddings are unavailable.
"""

from app.application.problem.embedding_orchestrator import EmbeddingOrchestrator
from app.application.problem.embedding_provider import EmbeddingProvider
from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.ai.providers.gemini_embedding import GeminiEmbeddingProvider
from app.infrastructure.ai.providers.ollama_embedding import OllamaEmbeddingProvider

logger = get_logger(__name__)


# ============================================================
# Embedding Provider Factory
# ============================================================


def get_embedding_providers() -> list[EmbeddingProvider]:
    """Initialize embedding providers in fallback priority order."""

    providers: list[EmbeddingProvider] = []

    # --------------------------------------------------------
    # Global embedding configuration
    # --------------------------------------------------------

    if not settings.ai.embedding_enabled:

        logger.info("Semantic embeddings are disabled.")

        return providers

    # --------------------------------------------------------
    # Primary Provider: Gemini
    # --------------------------------------------------------

    if settings.ai.gemini_embedding_enabled:

        try:

            providers.append(GeminiEmbeddingProvider())

            logger.info("Gemini embedding provider registered.")

        except Exception as exc:

            logger.warning(
                "Gemini embedding provider initialization failed: %s",
                type(exc).__name__,
            )

    else:

        logger.info("Gemini embedding provider is disabled.")

    # --------------------------------------------------------
    # Local Fallback Provider: Ollama
    # --------------------------------------------------------

    try:

        providers.append(OllamaEmbeddingProvider())

        logger.info("Ollama embedding provider registered.")

    except Exception as exc:

        logger.warning(
            "Ollama embedding provider initialization failed: %s",
            type(exc).__name__,
        )

    # --------------------------------------------------------
    # Provider Registration Summary
    # --------------------------------------------------------

    if not providers:

        logger.warning(
            "No embedding providers could be registered. "
            "Semantic embeddings will be unavailable."
        )

    else:

        logger.info(
            "Registered %s embedding providers in priority order: %s",
            len(providers),
            " -> ".join(provider.provider_name for provider in providers),
        )

    return providers


# ============================================================
# Embedding Orchestrator Factory
# ============================================================


def get_embedding_orchestrator(
    batch_size: int = 32,
) -> EmbeddingOrchestrator:
    """Create an embedding orchestrator using configured providers."""

    providers = get_embedding_providers()

    return EmbeddingOrchestrator(
        providers=providers,
        batch_size=batch_size,
    )
