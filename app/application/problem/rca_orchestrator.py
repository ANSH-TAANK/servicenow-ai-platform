from app.core.logging import get_logger
from app.domain.problem.entities import Problem, RCAAnalysis

logger = get_logger(__name__)


class RCAOrchestrator:
    """Orchestrates RCA providers with automatic fallback."""

    def __init__(self, providers: list):
        if not providers:
            raise ValueError("At least one RCA provider is required")

        self.providers = providers

    def analyze(
        self,
        problem: Problem,
        incidents: list[dict],
    ) -> RCAAnalysis:
        """Run RCA using providers in priority order."""

        last_exception = None

        for provider in self.providers:
            provider_name = provider.__class__.__name__

            try:
                logger.info(
                    "Running RCA using provider: %s",
                    provider_name,
                )

                result = provider.analyze(
                    problem=problem,
                    incidents=incidents,
                )

                logger.info(
                    "RCA completed using provider: %s",
                    provider_name,
                )

                return result

            except Exception as exc:
                last_exception = exc

                logger.warning(
                    "RCA provider %s failed: %s",
                    provider_name,
                    exc,
                )

        logger.error("All RCA providers failed.")

        raise RuntimeError("All RCA providers failed") from last_exception
