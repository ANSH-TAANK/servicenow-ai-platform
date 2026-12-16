"""
Unit tests for hybrid similarity configuration.

Coverage:
- Semantic threshold validation.
- Hybrid similarity weight validation.
- Model-specific configuration resolution.
- Provider and model normalization.
- Unsupported model exception handling.
- Configuration immutability.

No external API calls are required.
"""

from dataclasses import FrozenInstanceError

import pytest

from app.application.problem.hybrid_similarity_config import (
    SEMANTIC_CONFIGURATIONS,
    HybridSimilarityConfig,
    SemanticSimilarityConfig,
    UnsupportedSemanticModelError,
    get_semantic_similarity_config,
)

# ============================================================
# Semantic Similarity Configuration
# ============================================================


def test_valid_semantic_configuration():
    config = SemanticSimilarityConfig(
        provider_name="ollama",
        model_name="nomic-embed-text",
        candidate_threshold=0.60,
        strong_similarity_threshold=0.75,
    )

    assert config.provider_name == "ollama"
    assert config.model_name == "nomic-embed-text"
    assert config.candidate_threshold == 0.60
    assert config.strong_similarity_threshold == 0.75


@pytest.mark.parametrize("provider_name", ["", " ", "\t"])
def test_empty_provider_name(provider_name):
    with pytest.raises(
        ValueError,
        match="Provider name cannot be empty",
    ):
        SemanticSimilarityConfig(
            provider_name=provider_name,
            model_name="nomic-embed-text",
            candidate_threshold=0.60,
            strong_similarity_threshold=0.75,
        )


@pytest.mark.parametrize("model_name", ["", " ", "\t"])
def test_empty_model_name(model_name):
    with pytest.raises(
        ValueError,
        match="Model name cannot be empty",
    ):
        SemanticSimilarityConfig(
            provider_name="ollama",
            model_name=model_name,
            candidate_threshold=0.60,
            strong_similarity_threshold=0.75,
        )


@pytest.mark.parametrize(
    "threshold",
    [-0.1, 0.0, 1.1, float("nan"), float("inf")],
)
def test_invalid_candidate_threshold(threshold):
    with pytest.raises(
        ValueError,
        match="Candidate threshold must be between 0 and 1",
    ):
        SemanticSimilarityConfig(
            provider_name="ollama",
            model_name="nomic-embed-text",
            candidate_threshold=threshold,
            strong_similarity_threshold=0.75,
        )


@pytest.mark.parametrize(
    "threshold",
    [-0.1, 0.0, 1.1, float("nan"), float("inf")],
)
def test_invalid_strong_similarity_threshold(threshold):
    with pytest.raises(
        ValueError,
        match="Strong similarity threshold must be between 0 and 1",
    ):
        SemanticSimilarityConfig(
            provider_name="ollama",
            model_name="nomic-embed-text",
            candidate_threshold=0.60,
            strong_similarity_threshold=threshold,
        )


def test_strong_threshold_cannot_be_lower_than_candidate():
    with pytest.raises(
        ValueError,
        match="Strong similarity threshold cannot be lower",
    ):
        SemanticSimilarityConfig(
            provider_name="ollama",
            model_name="nomic-embed-text",
            candidate_threshold=0.80,
            strong_similarity_threshold=0.70,
        )


def test_equal_semantic_thresholds_are_allowed():
    config = SemanticSimilarityConfig(
        provider_name="ollama",
        model_name="nomic-embed-text",
        candidate_threshold=0.75,
        strong_similarity_threshold=0.75,
    )

    assert config.candidate_threshold == config.strong_similarity_threshold


def test_maximum_semantic_threshold_is_allowed():
    config = SemanticSimilarityConfig(
        provider_name="ollama",
        model_name="nomic-embed-text",
        candidate_threshold=1.0,
        strong_similarity_threshold=1.0,
    )

    assert config.candidate_threshold == 1.0
    assert config.strong_similarity_threshold == 1.0


def test_semantic_configuration_is_immutable():
    config = get_semantic_similarity_config(
        "ollama",
        "nomic-embed-text",
    )

    with pytest.raises(FrozenInstanceError):
        setattr(config, "candidate_threshold", 0.90)


# ============================================================
# Hybrid Similarity Configuration
# ============================================================


def test_default_hybrid_configuration():
    config = HybridSimilarityConfig()

    assert config.semantic_weight == 0.40
    assert config.lexical_weight == 0.25
    assert config.resolution_weight == 0.20
    assert config.metadata_weight == 0.15
    assert config.similarity_threshold == 0.65


def test_default_weights_sum_to_one():
    config = HybridSimilarityConfig()

    total = (
        config.semantic_weight
        + config.lexical_weight
        + config.resolution_weight
        + config.metadata_weight
    )

    assert total == pytest.approx(1.0)


def test_valid_custom_hybrid_weights():
    config = HybridSimilarityConfig(
        semantic_weight=0.50,
        lexical_weight=0.20,
        resolution_weight=0.20,
        metadata_weight=0.10,
        similarity_threshold=0.70,
    )

    assert config.semantic_weight == 0.50
    assert config.lexical_weight == 0.20
    assert config.resolution_weight == 0.20
    assert config.metadata_weight == 0.10
    assert config.similarity_threshold == 0.70


@pytest.mark.parametrize(
    "field",
    [
        "semantic_weight",
        "lexical_weight",
        "resolution_weight",
        "metadata_weight",
    ],
)
@pytest.mark.parametrize(
    "invalid_weight",
    [-0.1, 1.1, float("nan"), float("inf")],
)
def test_invalid_individual_weights(
    field,
    invalid_weight,
):
    with pytest.raises(
        ValueError,
        match="Similarity weights must be between 0 and 1",
    ):
        HybridSimilarityConfig(**{field: invalid_weight})


def test_weights_cannot_sum_above_one():
    with pytest.raises(
        ValueError,
        match="Hybrid similarity weights must sum to 1.0",
    ):
        HybridSimilarityConfig(
            semantic_weight=0.90,
        )


def test_weights_cannot_sum_below_one():
    with pytest.raises(
        ValueError,
        match="Hybrid similarity weights must sum to 1.0",
    ):
        HybridSimilarityConfig(
            semantic_weight=0.20,
        )


def test_zero_semantic_weight_is_rejected():
    with pytest.raises(
        ValueError,
        match="Semantic similarity weight must be positive",
    ):
        HybridSimilarityConfig(
            semantic_weight=0.0,
            lexical_weight=0.50,
            resolution_weight=0.30,
            metadata_weight=0.20,
        )


def test_excessive_metadata_weight_is_rejected():
    with pytest.raises(
        ValueError,
        match="Metadata weight cannot exceed 0.25",
    ):
        HybridSimilarityConfig(
            semantic_weight=0.30,
            lexical_weight=0.20,
            resolution_weight=0.20,
            metadata_weight=0.30,
        )


def test_maximum_metadata_weight_is_allowed():
    config = HybridSimilarityConfig(
        semantic_weight=0.35,
        lexical_weight=0.20,
        resolution_weight=0.20,
        metadata_weight=0.25,
    )

    assert config.metadata_weight == 0.25


def test_zero_metadata_weight_is_allowed():
    config = HybridSimilarityConfig(
        semantic_weight=0.50,
        lexical_weight=0.25,
        resolution_weight=0.25,
        metadata_weight=0.0,
    )

    assert config.metadata_weight == 0.0


@pytest.mark.parametrize(
    "threshold",
    [-0.1, 0.0, 1.1, float("nan"), float("inf")],
)
def test_invalid_hybrid_similarity_threshold(threshold):
    with pytest.raises(
        ValueError,
        match="Hybrid similarity threshold must be between 0 and 1",
    ):
        HybridSimilarityConfig(
            similarity_threshold=threshold,
        )


def test_maximum_hybrid_threshold_is_allowed():
    config = HybridSimilarityConfig(
        similarity_threshold=1.0,
    )

    assert config.similarity_threshold == 1.0


def test_hybrid_configuration_is_immutable():
    config = HybridSimilarityConfig()

    with pytest.raises(FrozenInstanceError):
        setattr(config, "semantic_weight", 0.90)


# ============================================================
# Model-Specific Configuration Resolution
# ============================================================


def test_ollama_configuration_resolution():
    config = get_semantic_similarity_config(
        "ollama",
        "nomic-embed-text",
    )

    assert config.provider_name == "ollama"
    assert config.model_name == "nomic-embed-text"
    assert config.candidate_threshold == 0.60
    assert config.strong_similarity_threshold == 0.75


def test_gemini_configuration_resolution():
    config = get_semantic_similarity_config(
        "gemini",
        "gemini-embedding-001",
    )

    assert config.provider_name == "gemini"
    assert config.model_name == "gemini-embedding-001"
    assert config.candidate_threshold == 0.85
    assert config.strong_similarity_threshold == 0.90


def test_ollama_latest_tag_alias():
    default_config = get_semantic_similarity_config(
        "ollama",
        "nomic-embed-text",
    )

    latest_config = get_semantic_similarity_config(
        "ollama",
        "nomic-embed-text:latest",
    )

    assert default_config == latest_config


def test_provider_name_is_case_insensitive():
    config = get_semantic_similarity_config(
        "OLLAMA",
        "nomic-embed-text",
    )

    assert config.provider_name == "ollama"


def test_model_name_is_case_insensitive():
    config = get_semantic_similarity_config(
        "ollama",
        "NOMIC-EMBED-TEXT",
    )

    assert config.model_name == "nomic-embed-text"


def test_configuration_resolution_strips_whitespace():
    config = get_semantic_similarity_config(
        "  gemini  ",
        "  gemini-embedding-001  ",
    )

    assert config.provider_name == "gemini"
    assert config.model_name == "gemini-embedding-001"


def test_normalized_latest_alias():
    config = get_semantic_similarity_config(
        " OLLAMA ",
        " NOMIC-EMBED-TEXT:LATEST ",
    )

    assert config.model_name == "nomic-embed-text"


def test_provider_specific_thresholds_are_different():
    ollama = get_semantic_similarity_config(
        "ollama",
        "nomic-embed-text",
    )

    gemini = get_semantic_similarity_config(
        "gemini",
        "gemini-embedding-001",
    )

    assert ollama.candidate_threshold != gemini.candidate_threshold

    assert ollama.strong_similarity_threshold != gemini.strong_similarity_threshold


# ============================================================
# Unsupported Semantic Model Handling
# ============================================================


@pytest.mark.parametrize(
    "provider_name, model_name",
    [
        ("ollama", "unknown-model"),
        ("gemini", "unknown-model"),
        ("unknown-provider", "nomic-embed-text"),
        ("ollama", "gemini-embedding-001"),
        ("gemini", "nomic-embed-text"),
        ("", ""),
    ],
)
def test_unsupported_model_configuration(
    provider_name,
    model_name,
):
    with pytest.raises(UnsupportedSemanticModelError):
        get_semantic_similarity_config(
            provider_name,
            model_name,
        )


def test_unsupported_model_error_contains_model_details():
    with pytest.raises(
        UnsupportedSemanticModelError,
    ) as exc_info:
        get_semantic_similarity_config(
            "ollama",
            "unknown-model",
        )

    message = str(exc_info.value)

    assert "ollama" in message
    assert "unknown-model" in message


def test_unsupported_model_error_inherits_value_error():
    assert issubclass(
        UnsupportedSemanticModelError,
        ValueError,
    )


def test_invalid_weights_raise_generic_value_error():
    with pytest.raises(ValueError) as exc_info:
        HybridSimilarityConfig(
            semantic_weight=0.90,
        )

    assert not isinstance(
        exc_info.value,
        UnsupportedSemanticModelError,
    )


# ============================================================
# Configuration Registry
# ============================================================


def test_registry_contains_supported_models():
    assert (
        "ollama",
        "nomic-embed-text",
    ) in SEMANTIC_CONFIGURATIONS

    assert (
        "gemini",
        "gemini-embedding-001",
    ) in SEMANTIC_CONFIGURATIONS


def test_registry_is_immutable():
    config = get_semantic_similarity_config(
        "ollama",
        "nomic-embed-text",
    )

    with pytest.raises(TypeError):
        SEMANTIC_CONFIGURATIONS[  # type: ignore[index]
            ("ollama", "unknown-model")
        ] = config


def test_registry_keys_match_configuration_values():
    for key, config in SEMANTIC_CONFIGURATIONS.items():
        provider_name, model_name = key

        assert provider_name == config.provider_name
        assert model_name == config.model_name
