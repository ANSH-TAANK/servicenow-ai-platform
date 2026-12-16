from app.core.config import settings
from app.core.logging import get_logger
from app.infrastructure.ai.providers.gemini_rca import GeminiRCAProvider
from app.infrastructure.ai.providers.ollama_rca import OllamaRCAProvider
from app.infrastructure.ai.providers.rule_engine_rca import RuleEngineRCAProvider

logger = get_logger(__name__)


def get_rca_providers() -> list:
    """Initialize available RCA providers in fallback order."""

    providers = []

    # Gemini RCA — explicitly enabled cloud provider.
    if settings.ai.gemini_rca_enabled:
        try:
            providers.append(GeminiRCAProvider())
            logger.info("Gemini RCA provider registered.")
        except Exception as exc:
            logger.warning(
                "Gemini RCA provider unavailable: %s",
                type(exc).__name__,
            )
    else:
        logger.info("Gemini RCA provider is disabled.")

    # Ollama RCA — local provider.
    try:
        providers.append(OllamaRCAProvider())
        logger.info("Ollama RCA provider registered.")
    except Exception as exc:
        logger.warning(
            "Ollama RCA provider unavailable: %s",
            type(exc).__name__,
        )

    # Always register deterministic fallback.
    providers.append(RuleEngineRCAProvider())
    logger.info("Rule Engine RCA provider registered.")

    return providers
