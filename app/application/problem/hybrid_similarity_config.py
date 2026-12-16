"""
Hybrid Similarity Configuration

Purpose:
- Define model-specific semantic similarity thresholds.
- Configure hybrid incident similarity weights.
- Validate similarity configuration.
- Prevent uncalibrated embedding models from silently
  using incorrect similarity thresholds.
- Provide dedicated unsupported model error handling.

All thresholds and weights are provisional until
hybrid calibration and cluster validation are completed.
"""

import math
from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping

# ============================================================
# Semantic Configuration Exceptions
# ============================================================


class UnsupportedSemanticModelError(ValueError):
    """Raised when an embedding model has no similarity configuration."""


# ============================================================
# Semantic Similarity Configuration
# ============================================================


@dataclass(frozen=True)
class SemanticSimilarityConfig:
    """Similarity thresholds for a specific embedding model."""

    provider_name: str
    model_name: str

    candidate_threshold: float
    strong_similarity_threshold: float

    def __post_init__(self) -> None:

        if not self.provider_name.strip():
            raise ValueError("Provider name cannot be empty.")

        if not self.model_name.strip():
            raise ValueError("Model name cannot be empty.")

        if not 0 < self.candidate_threshold <= 1:
            raise ValueError("Candidate threshold must be between 0 and 1.")

        if not 0 < self.strong_similarity_threshold <= 1:
            raise ValueError("Strong similarity threshold must be between 0 and 1.")

        if self.strong_similarity_threshold < self.candidate_threshold:
            raise ValueError(
                "Strong similarity threshold cannot be lower "
                "than candidate threshold."
            )


# ============================================================
# Hybrid Similarity Configuration
# ============================================================


@dataclass(frozen=True)
class HybridSimilarityConfig:
    """Configuration for combined incident similarity."""

    semantic_weight: float = 0.40
    lexical_weight: float = 0.25
    resolution_weight: float = 0.20
    metadata_weight: float = 0.15

    similarity_threshold: float = 0.65

    def __post_init__(self) -> None:

        weights = (
            self.semantic_weight,
            self.lexical_weight,
            self.resolution_weight,
            self.metadata_weight,
        )

        for weight in weights:

            if not 0 <= weight <= 1:
                raise ValueError("Similarity weights must be between 0 and 1.")

        if not math.isclose(
            sum(weights),
            1.0,
            rel_tol=0.0,
            abs_tol=1e-9,
        ):
            raise ValueError("Hybrid similarity weights must sum to 1.0.")

        if self.semantic_weight <= 0:
            raise ValueError("Semantic similarity weight must be positive.")

        if self.metadata_weight > 0.25:
            raise ValueError("Metadata weight cannot exceed 0.25.")

        if not 0 < self.similarity_threshold <= 1:
            raise ValueError("Hybrid similarity threshold must be between 0 and 1.")


# ============================================================
# Model-Specific Semantic Configuration Registry
# ============================================================


SEMANTIC_CONFIGURATIONS: Mapping[
    tuple[str, str],
    SemanticSimilarityConfig,
] = MappingProxyType(
    {
        (
            "ollama",
            "nomic-embed-text",
        ): SemanticSimilarityConfig(
            provider_name="ollama",
            model_name="nomic-embed-text",
            candidate_threshold=0.60,
            strong_similarity_threshold=0.75,
        ),
        (
            "gemini",
            "gemini-embedding-001",
        ): SemanticSimilarityConfig(
            provider_name="gemini",
            model_name="gemini-embedding-001",
            candidate_threshold=0.85,
            strong_similarity_threshold=0.90,
        ),
    }
)


# ============================================================
# Configuration Resolution
# ============================================================


def get_semantic_similarity_config(
    provider_name: str,
    model_name: str,
) -> SemanticSimilarityConfig:
    """Resolve calibrated configuration for an embedding model."""

    normalized_provider = provider_name.strip().lower()
    normalized_model = model_name.strip().lower()

    # Ollama may expose the default model with a :latest tag.
    if (
        normalized_provider == "ollama"
        and normalized_model == "nomic-embed-text:latest"
    ):
        normalized_model = "nomic-embed-text"

    key = (
        normalized_provider,
        normalized_model,
    )

    configuration = SEMANTIC_CONFIGURATIONS.get(key)

    if configuration is None:
        raise UnsupportedSemanticModelError(
            "No semantic similarity configuration exists for "
            f"provider '{normalized_provider}' "
            f"and model '{normalized_model}'."
        )

    return configuration
