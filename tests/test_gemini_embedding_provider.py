
"""
Unit tests for the Gemini embedding provider.

Purpose:
- Validate provider configuration.
- Verify cloud-processing configuration guards.
- Test batch embedding generation.
- Validate embedding responses.
- Test API failure handling.

All Gemini API requests are mocked.
"""

from unittest.mock import MagicMock, patch

import pytest

from app.core.config import settings
from app.exceptions.ai import (
    AIProviderConfigurationError,
    GeminiAPIError,
)
from app.infrastructure.ai.providers.gemini_embedding import (
    GeminiEmbeddingProvider,
)


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def mock_settings():
    """Create isolated Gemini embedding configuration."""

    ai_settings = settings.ai.model_copy(
        update={
            "embedding_enabled": True,
            "gemini_embedding_enabled": True,
            "gemini_api_key": "test-api-key",
            "gemini_embedding_model": "gemini-embedding-001",
            "embedding_timeout": 60,
        }
    )

    test_settings = settings.model_copy(
        update={"ai": ai_settings}
    )

    with patch(
        "app.infrastructure.ai.providers.gemini_embedding.settings",
        test_settings,
    ):
        yield test_settings


@pytest.fixture
def provider(mock_settings):
    """Create a configured Gemini embedding provider."""

    return GeminiEmbeddingProvider()


@pytest.fixture
def mock_genai_client():
    """Mock Gemini SDK client and embedding responses."""

    with patch(
        "app.infrastructure.ai.providers.gemini_embedding.genai.Client"
    ) as mock_client_class:

        client = MagicMock()

        mock_client_class.return_value.__enter__.return_value = client

        first_embedding = MagicMock()
        first_embedding.values = [0.1] * 768

        second_embedding = MagicMock()
        second_embedding.values = [0.2] * 768

        response = MagicMock()
        response.embeddings = [
            first_embedding,
            second_embedding,
        ]

        client.models.embed_content.return_value = response

        yield mock_client_class, client, response


# ============================================================
# Configuration Tests
# ============================================================


def test_provider_name(provider):
    assert provider.provider_name == "gemini"


def test_model_name(provider):
    assert provider.model_name == "gemini-embedding-001"


@pytest.mark.parametrize(
    "overrides",
    [
        {"embedding_enabled": False},
        {"gemini_embedding_enabled": False},
        {"gemini_api_key": ""},
        {"gemini_api_key": "   "},
        {"gemini_embedding_model": None},
        {"gemini_embedding_model": ""},
        {"gemini_embedding_model": "   "},
        {"gemini_embedding_model": "unsupported-model"},
    ],
)
def test_invalid_provider_configuration(
    mock_settings,
    mock_genai_client,
    overrides,
):
    mock_client_class, _, _ = mock_genai_client

    invalid_ai_settings = mock_settings.ai.model_copy(
        update=overrides
    )

    invalid_settings = mock_settings.model_copy(
        update={"ai": invalid_ai_settings}
    )

    with patch(
        "app.infrastructure.ai.providers.gemini_embedding.settings",
        invalid_settings,
    ):
        with pytest.raises(AIProviderConfigurationError):
            GeminiEmbeddingProvider()

    mock_client_class.assert_not_called()


# ============================================================
# Embedding Generation Tests
# ============================================================


def test_successful_batch_embedding(
    provider,
    mock_genai_client,
):
    _, client, _ = mock_genai_client

    texts = [
        "Database connection pool exhausted",
        "Maximum database connections reached",
    ]

    embeddings = provider.embed(texts)

    assert len(embeddings) == 2

    assert embeddings[0] == [0.1] * 768
    assert embeddings[1] == [0.2] * 768

    client.models.embed_content.assert_called_once()


def test_embedding_request_payload(
    provider,
    mock_genai_client,
):
    _, client, _ = mock_genai_client

    texts = [
        "Database connection exhausted",
        "Database connection timeout",
    ]

    provider.embed(texts)

    call_arguments = (
        client.models.embed_content.call_args.kwargs
    )

    assert call_arguments["model"] == "gemini-embedding-001"
    assert call_arguments["contents"] == texts

    config = call_arguments["config"]

    assert config.task_type == "CLUSTERING"
    assert config.output_dimensionality == 768


def test_client_configuration(
    provider,
    mock_genai_client,
):
    mock_client_class, _, _ = mock_genai_client

    provider.embed(["First incident", "Second incident"])

    mock_client_class.assert_called_once()

    call_arguments = mock_client_class.call_args.kwargs

    assert call_arguments["api_key"] == "test-api-key"
    assert call_arguments["vertexai"] is False
    assert call_arguments["http_options"].timeout == 60000


def test_empty_input_returns_empty_list(
    provider,
    mock_genai_client,
):
    mock_client_class, _, _ = mock_genai_client

    assert provider.embed([]) == []

    mock_client_class.assert_not_called()


# ============================================================
# Input Validation Tests
# ============================================================


@pytest.mark.parametrize(
    "invalid_text",
    [
        "",
        "   ",
        "\n\t",
    ],
)
def test_empty_text_is_rejected(
    provider,
    mock_genai_client,
    invalid_text,
):
    mock_client_class, _, _ = mock_genai_client

    with pytest.raises(ValueError):
        provider.embed([invalid_text])

    mock_client_class.assert_not_called()


# ============================================================
# Response Validation Tests
# ============================================================


def test_missing_embeddings(
    provider,
    mock_genai_client,
):
    _, _, response = mock_genai_client

    response.embeddings = None

    with pytest.raises(GeminiAPIError):
        provider.embed(["Incident text"])


def test_empty_embeddings(
    provider,
    mock_genai_client,
):
    _, _, response = mock_genai_client

    response.embeddings = []

    with pytest.raises(GeminiAPIError):
        provider.embed(["Incident text"])


def test_embedding_count_mismatch(
    provider,
    mock_genai_client,
):
    _, _, response = mock_genai_client

    response.embeddings = response.embeddings[:1]

    with pytest.raises(GeminiAPIError):
        provider.embed(
            ["First incident", "Second incident"]
        )


@pytest.mark.parametrize(
    "invalid_vector",
    [
        None,
        [],
        "invalid-vector",
        [0.1] * 767,
        [0.1] * 769,
    ],
)
def test_invalid_embedding_vector(
    provider,
    mock_genai_client,
    invalid_vector,
):
    _, _, response = mock_genai_client

    embedding = MagicMock()
    embedding.values = invalid_vector

    response.embeddings = [embedding]

    with pytest.raises(GeminiAPIError):
        provider.embed(["Incident text"])


@pytest.mark.parametrize(
    "invalid_value",
    [
        "invalid",
        None,
        True,
        False,
    ],
)
def test_non_numeric_embedding_values(
    provider,
    mock_genai_client,
    invalid_value,
):
    _, _, response = mock_genai_client

    embedding = MagicMock()

    embedding.values = [invalid_value] + [0.1] * 767

    response.embeddings = [embedding]

    with pytest.raises(GeminiAPIError):
        provider.embed(["Incident text"])


@pytest.mark.parametrize(
    "invalid_value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_non_finite_embedding_values(
    provider,
    mock_genai_client,
    invalid_value,
):
    _, _, response = mock_genai_client

    embedding = MagicMock()

    embedding.values = [invalid_value] + [0.1] * 767

    response.embeddings = [embedding]

    with pytest.raises(GeminiAPIError):
        provider.embed(["Incident text"])


def test_zero_embedding_vector(
    provider,
    mock_genai_client,
):
    _, _, response = mock_genai_client

    embedding = MagicMock()
    embedding.values = [0.0] * 768

    response.embeddings = [embedding]

    with pytest.raises(GeminiAPIError):
        provider.embed(["Incident text"])


def test_integer_values_are_converted_to_float(
    provider,
    mock_genai_client,
):
    _, _, response = mock_genai_client

    embedding = MagicMock()
    embedding.values = [1] * 768

    response.embeddings = [embedding]

    embeddings = provider.embed(["Incident text"])

    assert embeddings == [[1.0] * 768]

    assert all(
        isinstance(value, float)
        for value in embeddings[0]
    )


# ============================================================
# API Failure Handling Tests
# ============================================================


def test_gemini_api_failure(
    provider,
    mock_genai_client,
):
    _, client, _ = mock_genai_client

    client.models.embed_content.side_effect = RuntimeError(
        "Gemini API unavailable."
    )

    with pytest.raises(GeminiAPIError):
        provider.embed(["Incident text"])


def test_gemini_timeout(
    provider,
    mock_genai_client,
):
    _, client, _ = mock_genai_client

    client.models.embed_content.side_effect = TimeoutError(
        "Gemini embedding request timed out."
    )

    with pytest.raises(GeminiAPIError):
        provider.embed(["Incident text"])


def test_client_initialization_failure(
    provider,
    mock_genai_client,
):
    mock_client_class, _, _ = mock_genai_client

    mock_client_class.side_effect = RuntimeError(
        "Gemini client initialization failed."
    )

    with pytest.raises(GeminiAPIError):
        provider.embed(["Incident text"])


def test_no_partial_batch_results(
    provider,
    mock_genai_client,
):
    _, _, response = mock_genai_client

    valid_embedding = MagicMock()
    valid_embedding.values = [0.1] * 768

    invalid_embedding = MagicMock()
    invalid_embedding.values = [0.0] * 768

    response.embeddings = [
        valid_embedding,
        invalid_embedding,
    ]

    with pytest.raises(GeminiAPIError):
        provider.embed(
            ["First incident", "Second incident"]
        )
