"""
Unit tests for the Embedding Orchestrator.

Purpose:
- Validate provider priority.
- Verify automatic provider failover.
- Test chunk-based batch processing.
- Prevent partial batch results.
- Ensure embedding dimension consistency.
- Validate graceful failure handling.

All embedding providers are mocked.
"""

from unittest.mock import Mock, call

import pytest

from app.application.problem.embedding_orchestrator import (
    EmbeddingOrchestrator,
    EmbeddingResult,
)
from app.exceptions.ai import AIProviderUnavailableError, GeminiAPIError, OllamaAPIError

# ============================================================
# Fixtures
# ============================================================


def make_provider(
    name: str,
    model: str,
    vector: list[float],
):
    """Create a mock embedding provider."""

    provider = Mock(spec=["provider_name", "model_name", "embed"])

    provider.provider_name = name
    provider.model_name = model

    provider.embed.side_effect = lambda texts: [vector.copy() for _ in texts]

    return provider


@pytest.fixture
def ollama_provider():
    return make_provider(
        name="ollama",
        model="nomic-embed-text",
        vector=[0.1, 0.2, 0.3],
    )


@pytest.fixture
def gemini_provider():
    return make_provider(
        name="gemini",
        model="gemini-embedding-001",
        vector=[0.4, 0.5, 0.6],
    )


@pytest.fixture
def orchestrator(
    ollama_provider,
    gemini_provider,
):
    return EmbeddingOrchestrator(
        providers=[
            ollama_provider,
            gemini_provider,
        ],
        batch_size=2,
    )


# ============================================================
# Embedding Result Tests
# ============================================================


def test_embedding_result_properties():

    result = EmbeddingResult(
        provider_name="ollama",
        model_name="nomic-embed-text",
        embeddings=[
            [0.1, 0.2, 0.3],
            [0.4, 0.5, 0.6],
        ],
    )

    assert result.count == 2
    assert result.dimensions == 3


def test_empty_embedding_result():

    result = EmbeddingResult(
        provider_name="none",
        model_name="none",
        embeddings=[],
    )

    assert result.count == 0
    assert result.dimensions == 0


# ============================================================
# Configuration Tests
# ============================================================


@pytest.mark.parametrize("batch_size", [0, -1, -10])
def test_invalid_batch_size(batch_size):

    with pytest.raises(ValueError):
        EmbeddingOrchestrator(
            providers=[],
            batch_size=batch_size,
        )


def test_no_configured_providers():

    orchestrator = EmbeddingOrchestrator(providers=[])

    with pytest.raises(AIProviderUnavailableError):
        orchestrator.embed(["Incident text"])


# ============================================================
# Provider Priority Tests
# ============================================================


def test_primary_provider_success(
    orchestrator,
    ollama_provider,
    gemini_provider,
):

    result = orchestrator.embed(["First incident", "Second incident"])

    assert result.provider_name == "ollama"
    assert result.model_name == "nomic-embed-text"
    assert result.count == 2
    assert result.dimensions == 3

    ollama_provider.embed.assert_called_once()
    gemini_provider.embed.assert_not_called()


def test_configured_provider_order(
    ollama_provider,
    gemini_provider,
):

    orchestrator = EmbeddingOrchestrator(
        providers=[
            gemini_provider,
            ollama_provider,
        ]
    )

    result = orchestrator.embed(["Incident text"])

    assert result.provider_name == "gemini"

    gemini_provider.embed.assert_called_once()
    ollama_provider.embed.assert_not_called()


def test_single_provider_success(ollama_provider):

    orchestrator = EmbeddingOrchestrator(providers=[ollama_provider])

    result = orchestrator.embed(["Incident text"])

    assert result.provider_name == "ollama"
    assert result.count == 1


# ============================================================
# Batch Processing Tests
# ============================================================


def test_batch_processing(
    orchestrator,
    ollama_provider,
):

    texts = [
        "Incident 1",
        "Incident 2",
        "Incident 3",
        "Incident 4",
        "Incident 5",
    ]

    result = orchestrator.embed(texts)

    assert result.count == 5

    assert ollama_provider.embed.call_args_list == [
        call(["Incident 1", "Incident 2"]),
        call(["Incident 3", "Incident 4"]),
        call(["Incident 5"]),
    ]


def test_embedding_order_is_preserved(
    orchestrator,
    ollama_provider,
):

    ollama_provider.embed.side_effect = [
        [
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
        ],
        [
            [0.0, 0.0, 1.0],
        ],
    ]

    result = orchestrator.embed(
        [
            "First incident",
            "Second incident",
            "Third incident",
        ]
    )

    assert result.embeddings == [
        [1.0, 0.0, 0.0],
        [0.0, 1.0, 0.0],
        [0.0, 0.0, 1.0],
    ]


def test_exact_batch_size(
    orchestrator,
    ollama_provider,
):

    result = orchestrator.embed(["First incident", "Second incident"])

    assert result.count == 2

    ollama_provider.embed.assert_called_once()


# ============================================================
# Input Validation Tests
# ============================================================


def test_empty_input(
    orchestrator,
    ollama_provider,
    gemini_provider,
):

    result = orchestrator.embed([])

    assert result.count == 0
    assert result.dimensions == 0
    assert result.provider_name == "none"
    assert result.model_name == "none"

    ollama_provider.embed.assert_not_called()
    gemini_provider.embed.assert_not_called()


@pytest.mark.parametrize(
    "invalid_text",
    ["", "   ", "\n\t"],
)
def test_invalid_input(
    orchestrator,
    ollama_provider,
    gemini_provider,
    invalid_text,
):

    with pytest.raises(ValueError):
        orchestrator.embed([invalid_text])

    ollama_provider.embed.assert_not_called()
    gemini_provider.embed.assert_not_called()


# ============================================================
# Automatic Failover Tests
# ============================================================


def test_primary_provider_failure(
    orchestrator,
    ollama_provider,
    gemini_provider,
):

    ollama_provider.embed.side_effect = OllamaAPIError()

    result = orchestrator.embed(["First incident", "Second incident"])

    assert result.provider_name == "gemini"
    assert result.model_name == "gemini-embedding-001"

    assert result.embeddings == [
        [0.4, 0.5, 0.6],
        [0.4, 0.5, 0.6],
    ]

    ollama_provider.embed.assert_called_once()
    gemini_provider.embed.assert_called_once()


def test_partial_batch_failure_restarts_entire_batch(
    orchestrator,
    ollama_provider,
    gemini_provider,
):

    texts = [
        "Incident 1",
        "Incident 2",
        "Incident 3",
        "Incident 4",
        "Incident 5",
    ]

    ollama_provider.embed.side_effect = [
        [
            [0.1, 0.2, 0.3],
            [0.1, 0.2, 0.3],
        ],
        OllamaAPIError(),
    ]

    result = orchestrator.embed(texts)

    assert result.provider_name == "gemini"
    assert result.count == 5

    assert result.embeddings == [[0.4, 0.5, 0.6]] * 5

    assert ollama_provider.embed.call_count == 2

    assert gemini_provider.embed.call_args_list == [
        call(["Incident 1", "Incident 2"]),
        call(["Incident 3", "Incident 4"]),
        call(["Incident 5"]),
    ]


def test_all_providers_fail(
    orchestrator,
    ollama_provider,
    gemini_provider,
):

    ollama_provider.embed.side_effect = OllamaAPIError()

    gemini_provider.embed.side_effect = GeminiAPIError()

    with pytest.raises(AIProviderUnavailableError) as exc_info:

        orchestrator.embed(["Incident text"])

    assert isinstance(
        exc_info.value.__cause__,
        GeminiAPIError,
    )


def test_single_provider_failure(ollama_provider):

    ollama_provider.embed.side_effect = OllamaAPIError()

    orchestrator = EmbeddingOrchestrator(providers=[ollama_provider])

    with pytest.raises(AIProviderUnavailableError):
        orchestrator.embed(["Incident text"])


# ============================================================
# Embedding Validation Tests
# ============================================================


@pytest.mark.parametrize(
    "invalid_embeddings",
    [
        None,
        "invalid",
        {},
        [],
        [[]],
        [[0.0, 0.0, 0.0]],
        [[0.1, "invalid", 0.3]],
        [[0.1, None, 0.3]],
        [[0.1, True, 0.3]],
        [[0.1, float("nan"), 0.3]],
        [[0.1, float("inf"), 0.3]],
        [[0.1, float("-inf"), 0.3]],
    ],
)
def test_invalid_provider_response_triggers_failover(
    orchestrator,
    ollama_provider,
    gemini_provider,
    invalid_embeddings,
):

    ollama_provider.embed.side_effect = None
    ollama_provider.embed.return_value = invalid_embeddings

    result = orchestrator.embed(["Incident text"])

    assert result.provider_name == "gemini"
    assert result.count == 1

    gemini_provider.embed.assert_called_once()


def test_embedding_count_mismatch(
    orchestrator,
    ollama_provider,
):

    ollama_provider.embed.side_effect = None

    ollama_provider.embed.return_value = [[0.1, 0.2, 0.3]]

    result = orchestrator.embed(["First incident", "Second incident"])

    assert result.provider_name == "gemini"
    assert result.count == 2


def test_inconsistent_dimensions_within_batch(
    orchestrator,
    ollama_provider,
):

    ollama_provider.embed.side_effect = None

    ollama_provider.embed.return_value = [
        [0.1, 0.2, 0.3],
        [0.4, 0.5],
    ]

    result = orchestrator.embed(["First incident", "Second incident"])

    assert result.provider_name == "gemini"


def test_inconsistent_dimensions_across_batches(
    orchestrator,
    ollama_provider,
    gemini_provider,
):

    ollama_provider.embed.side_effect = [
        [
            [0.1, 0.2, 0.3],
            [0.1, 0.2, 0.3],
        ],
        [
            [0.4, 0.5],
        ],
    ]

    result = orchestrator.embed(
        [
            "First incident",
            "Second incident",
            "Third incident",
        ]
    )

    assert result.provider_name == "gemini"
    assert result.count == 3
    assert result.dimensions == 3

    assert gemini_provider.embed.call_args_list == [
        call(["First incident", "Second incident"]),
        call(["Third incident"]),
    ]


def test_fallback_provider_can_use_different_dimensions(
    orchestrator,
    ollama_provider,
    gemini_provider,
):

    ollama_provider.embed.side_effect = [
        [
            [0.1, 0.2, 0.3],
            [0.1, 0.2, 0.3],
        ],
        OllamaAPIError(),
    ]

    gemini_provider.embed.side_effect = lambda texts: [
        [0.4, 0.5, 0.6, 0.7] for _ in texts
    ]

    result = orchestrator.embed(
        [
            "First incident",
            "Second incident",
            "Third incident",
        ]
    )

    assert result.provider_name == "gemini"
    assert result.count == 3
    assert result.dimensions == 4

    assert result.embeddings == [[0.4, 0.5, 0.6, 0.7]] * 3
