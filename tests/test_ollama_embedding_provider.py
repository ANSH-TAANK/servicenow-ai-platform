"""
Unit tests for the Ollama embedding provider.

These tests mock HTTP requests and validate:
- Provider configuration.
- Batch embedding generation.
- Input validation.
- Embedding response validation.
- HTTP failure handling.
"""

from unittest.mock import MagicMock, patch

import httpx
import pytest

from app.core.config import settings
from app.exceptions.ai import OllamaAPIError
from app.infrastructure.ai.providers.ollama_embedding import OllamaEmbeddingProvider

# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def provider():
    """Create an Ollama embedding provider."""

    return OllamaEmbeddingProvider()


@pytest.fixture
def mock_http_client():
    """Mock the HTTP client and its context manager."""

    with patch(
        "app.infrastructure.ai.providers.ollama_embedding.httpx.Client"
    ) as mock_client_class:

        client = MagicMock()

        mock_client_class.return_value.__enter__.return_value = client

        response = MagicMock()

        response.json.return_value = {
            "model": settings.ai.ollama_embedding_model,
            "embeddings": [
                [0.1, 0.2, 0.3],
                [0.4, 0.5, 0.6],
            ],
        }

        client.post.return_value = response

        yield mock_client_class, client, response


# ============================================================
# Provider Configuration Tests
# ============================================================


def test_provider_name(provider):
    assert provider.provider_name == "ollama"


def test_model_name(provider):
    assert provider.model_name == settings.ai.ollama_embedding_model


# ============================================================
# Embedding Generation Tests
# ============================================================


def test_successful_batch_embedding(
    provider,
    mock_http_client,
):
    _, client, response = mock_http_client

    texts = [
        "Database connection exhausted",
        "Database connection timeout",
    ]

    embeddings = provider.embed(texts)

    assert embeddings == [
        [0.1, 0.2, 0.3],
        [0.4, 0.5, 0.6],
    ]

    client.post.assert_called_once()
    response.raise_for_status.assert_called_once()


def test_embedding_request_payload(
    provider,
    mock_http_client,
):
    mock_client_class, client, _ = mock_http_client

    texts = [
        "Database connection exhausted",
        "Database connection timeout",
    ]

    provider.embed(texts)

    expected_url = f"{settings.ai.ollama_base_url.rstrip('/')}/api/embed"

    client.post.assert_called_once_with(
        expected_url,
        json={
            "model": settings.ai.ollama_embedding_model,
            "input": texts,
            "truncate": False,
        },
    )

    mock_client_class.assert_called_once_with(
        timeout=settings.ai.embedding_timeout,
    )


def test_empty_input_returns_empty_list(
    provider,
    mock_http_client,
):
    mock_client_class, _, _ = mock_http_client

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
    mock_http_client,
    invalid_text,
):
    mock_client_class, _, _ = mock_http_client

    with pytest.raises(ValueError):
        provider.embed([invalid_text])

    mock_client_class.assert_not_called()


# ============================================================
# Response Validation Tests
# ============================================================


@pytest.mark.parametrize(
    "invalid_embeddings",
    [
        None,
        "invalid",
        {},
    ],
)
def test_invalid_embedding_response_format(
    provider,
    mock_http_client,
    invalid_embeddings,
):
    _, _, response = mock_http_client

    response.json.return_value = {
        "embeddings": invalid_embeddings,
    }

    with pytest.raises(OllamaAPIError):
        provider.embed(["Incident text"])


def test_missing_embeddings_field(
    provider,
    mock_http_client,
):
    _, _, response = mock_http_client

    response.json.return_value = {
        "model": settings.ai.ollama_embedding_model,
    }

    with pytest.raises(OllamaAPIError):
        provider.embed(["Incident text"])


def test_embedding_count_mismatch(
    provider,
    mock_http_client,
):
    _, _, response = mock_http_client

    response.json.return_value = {
        "embeddings": [
            [0.1, 0.2, 0.3],
        ],
    }

    with pytest.raises(OllamaAPIError):
        provider.embed(
            [
                "First incident",
                "Second incident",
            ]
        )


def test_inconsistent_embedding_dimensions(
    provider,
    mock_http_client,
):
    _, _, response = mock_http_client

    response.json.return_value = {
        "embeddings": [
            [0.1, 0.2, 0.3],
            [0.4, 0.5],
        ],
    }

    with pytest.raises(OllamaAPIError):
        provider.embed(
            [
                "First incident",
                "Second incident",
            ]
        )


def test_empty_embedding_vector(
    provider,
    mock_http_client,
):
    _, _, response = mock_http_client

    response.json.return_value = {
        "embeddings": [[]],
    }

    with pytest.raises(OllamaAPIError):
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
    mock_http_client,
    invalid_value,
):
    _, _, response = mock_http_client

    response.json.return_value = {
        "embeddings": [
            [0.1, invalid_value, 0.3],
        ],
    }

    with pytest.raises(OllamaAPIError):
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
    mock_http_client,
    invalid_value,
):
    _, _, response = mock_http_client

    response.json.return_value = {
        "embeddings": [
            [0.1, invalid_value, 0.3],
        ],
    }

    with pytest.raises(OllamaAPIError):
        provider.embed(["Incident text"])


def test_zero_embedding_vector(
    provider,
    mock_http_client,
):
    _, _, response = mock_http_client

    response.json.return_value = {
        "embeddings": [
            [0.0, 0.0, 0.0],
        ],
    }

    with pytest.raises(OllamaAPIError):
        provider.embed(["Incident text"])


def test_integer_values_are_converted_to_float(
    provider,
    mock_http_client,
):
    _, _, response = mock_http_client

    response.json.return_value = {
        "embeddings": [
            [1, 2, 3],
        ],
    }

    embeddings = provider.embed(["Incident text"])

    assert embeddings == [[1.0, 2.0, 3.0]]

    assert all(isinstance(value, float) for value in embeddings[0])


# ============================================================
# HTTP Failure Handling Tests
# ============================================================


def test_ollama_connection_failure(
    provider,
    mock_http_client,
):
    _, client, _ = mock_http_client

    client.post.side_effect = httpx.ConnectError("Ollama is unavailable.")

    with pytest.raises(OllamaAPIError):
        provider.embed(["Incident text"])


def test_ollama_timeout(
    provider,
    mock_http_client,
):
    _, client, _ = mock_http_client

    client.post.side_effect = httpx.ReadTimeout("Embedding request timed out.")

    with pytest.raises(OllamaAPIError):
        provider.embed(["Incident text"])


def test_ollama_http_error(
    provider,
    mock_http_client,
):
    _, _, response = mock_http_client

    request = httpx.Request(
        "POST",
        "http://localhost:11434/api/embed",
    )

    error_response = httpx.Response(
        status_code=500,
        request=request,
    )

    response.raise_for_status.side_effect = httpx.HTTPStatusError(
        "Internal server error",
        request=request,
        response=error_response,
    )

    with pytest.raises(OllamaAPIError):
        provider.embed(["Incident text"])


def test_invalid_json_response(
    provider,
    mock_http_client,
):
    _, _, response = mock_http_client

    response.json.side_effect = ValueError("Invalid JSON response.")

    with pytest.raises(OllamaAPIError):
        provider.embed(["Incident text"])
