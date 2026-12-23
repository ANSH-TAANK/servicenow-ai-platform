"""
Unit tests for the Embedding Provider Factory.

Purpose:
- Validate global embedding configuration.
- Verify provider registration and priority.
- Enforce explicit Gemini opt-in.
- Handle provider initialization failures.
- Validate orchestrator construction.

No external API requests are made.
"""

from unittest.mock import Mock

import pytest

from app.application.problem.embedding_orchestrator import EmbeddingOrchestrator
from app.core.config import settings
from app.exceptions.ai import AIProviderUnavailableError
from app.infrastructure.ai import embedding_factory

# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def configure_settings(monkeypatch):
    """Configure embedding settings for individual tests."""

    def configure(
        embedding_enabled: bool = True,
        gemini_embedding_enabled: bool = False,
    ):

        ai_settings = settings.ai.model_copy(
            update={
                "embedding_enabled": embedding_enabled,
                "gemini_embedding_enabled": (gemini_embedding_enabled),
                "ollama_embedding_model": "nomic-embed-text",
                "gemini_embedding_model": ("gemini-embedding-001"),
            }
        )

        test_settings = settings.model_copy(update={"ai": ai_settings})

        monkeypatch.setattr(
            embedding_factory,
            "settings",
            test_settings,
        )

    return configure


@pytest.fixture
def mock_ollama(monkeypatch):
    """Mock Ollama provider initialization."""

    provider = Mock(spec=["provider_name", "model_name", "embed"])

    provider.provider_name = "ollama"
    provider.model_name = "nomic-embed-text"

    provider.embed.side_effect = lambda texts: [[0.1, 0.2, 0.3] for _ in texts]

    constructor = Mock(return_value=provider)

    monkeypatch.setattr(
        embedding_factory,
        "OllamaEmbeddingProvider",
        constructor,
    )

    return constructor


@pytest.fixture
def mock_gemini(monkeypatch):
    """Mock Gemini provider initialization."""

    provider = Mock(spec=["provider_name", "model_name", "embed"])

    provider.provider_name = "gemini"
    provider.model_name = "gemini-embedding-001"

    provider.embed.side_effect = lambda texts: [[0.4, 0.5, 0.6] for _ in texts]

    constructor = Mock(return_value=provider)

    monkeypatch.setattr(
        embedding_factory,
        "GeminiEmbeddingProvider",
        constructor,
    )

    return constructor


# ============================================================
# Global Configuration Tests
# ============================================================


@pytest.mark.parametrize(
    "gemini_enabled",
    [True, False],
)
def test_embeddings_globally_disabled(
    configure_settings,
    mock_ollama,
    mock_gemini,
    gemini_enabled,
):

    configure_settings(
        embedding_enabled=False,
        gemini_embedding_enabled=gemini_enabled,
    )

    providers = embedding_factory.get_embedding_providers()

    assert providers == []

    mock_ollama.assert_not_called()
    mock_gemini.assert_not_called()


# ============================================================
# Provider Registration Tests
# ============================================================


def test_ollama_only_registration(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(
        embedding_enabled=True,
        gemini_embedding_enabled=False,
    )

    providers = embedding_factory.get_embedding_providers()

    assert len(providers) == 1
    assert providers[0].provider_name == "ollama"

    mock_ollama.assert_called_once_with()
    mock_gemini.assert_not_called()


def test_both_providers_registered(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(
        embedding_enabled=True,
        gemini_embedding_enabled=True,
    )

    providers = embedding_factory.get_embedding_providers()

    assert len(providers) == 2

    mock_ollama.assert_called_once_with()
    mock_gemini.assert_called_once_with()


def test_provider_priority_order(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(gemini_embedding_enabled=True)

    providers = embedding_factory.get_embedding_providers()

    assert [provider.provider_name for provider in providers] == [
        "gemini",
        "ollama",
    ]


def test_registration_does_not_generate_embeddings(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(gemini_embedding_enabled=True)

    embedding_factory.get_embedding_providers()

    mock_ollama.return_value.embed.assert_not_called()
    mock_gemini.return_value.embed.assert_not_called()


# ============================================================
# Provider Initialization Failure Tests
# ============================================================


def test_ollama_initialization_failure(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(gemini_embedding_enabled=True)

    mock_ollama.side_effect = RuntimeError("Ollama initialization failed")

    providers = embedding_factory.get_embedding_providers()

    assert len(providers) == 1
    assert providers[0].provider_name == "gemini"

    mock_gemini.assert_called_once_with()


def test_gemini_initialization_failure(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(gemini_embedding_enabled=True)

    mock_gemini.side_effect = RuntimeError("Gemini initialization failed")

    providers = embedding_factory.get_embedding_providers()

    assert len(providers) == 1
    assert providers[0].provider_name == "ollama"


def test_all_provider_initializations_fail(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(gemini_embedding_enabled=True)

    mock_ollama.side_effect = RuntimeError("Ollama initialization failed")

    mock_gemini.side_effect = RuntimeError("Gemini initialization failed")

    providers = embedding_factory.get_embedding_providers()

    assert providers == []

    mock_ollama.assert_called_once_with()
    mock_gemini.assert_called_once_with()


def test_ollama_failure_does_not_enable_gemini(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(gemini_embedding_enabled=False)

    mock_ollama.side_effect = RuntimeError("Ollama initialization failed")

    providers = embedding_factory.get_embedding_providers()

    assert providers == []

    mock_gemini.assert_not_called()


# ============================================================
# Orchestrator Factory Tests
# ============================================================


def test_orchestrator_creation(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings()

    orchestrator = embedding_factory.get_embedding_orchestrator()

    assert isinstance(
        orchestrator,
        EmbeddingOrchestrator,
    )

    result = orchestrator.embed(["Incident description"])

    assert result.provider_name == "ollama"
    assert result.count == 1
    assert result.dimensions == 3


def test_orchestrator_default_batch_size(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings()

    orchestrator = embedding_factory.get_embedding_orchestrator()

    texts = [f"Incident {index}" for index in range(33)]

    result = orchestrator.embed(texts)

    assert result.count == 33

    embed_mock = mock_ollama.return_value.embed

    assert embed_mock.call_count == 2

    assert len(embed_mock.call_args_list[0].args[0]) == 32

    assert len(embed_mock.call_args_list[1].args[0]) == 1


def test_orchestrator_custom_batch_size(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings()

    orchestrator = embedding_factory.get_embedding_orchestrator(batch_size=2)

    result = orchestrator.embed(
        [
            "Incident 1",
            "Incident 2",
            "Incident 3",
        ]
    )

    assert result.count == 3

    embed_mock = mock_ollama.return_value.embed

    assert embed_mock.call_count == 2

    assert embed_mock.call_args_list[0].args[0] == [
        "Incident 1",
        "Incident 2",
    ]

    assert embed_mock.call_args_list[1].args[0] == ["Incident 3"]


@pytest.mark.parametrize("batch_size", [0, -1])
def test_orchestrator_invalid_batch_size(
    configure_settings,
    mock_ollama,
    mock_gemini,
    batch_size,
):

    configure_settings()

    with pytest.raises(ValueError):

        embedding_factory.get_embedding_orchestrator(batch_size=batch_size)


def test_orchestrator_with_embeddings_disabled(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(embedding_enabled=False)

    orchestrator = embedding_factory.get_embedding_orchestrator()

    with pytest.raises(AIProviderUnavailableError):

        orchestrator.embed(["Incident description"])

    mock_ollama.assert_not_called()
    mock_gemini.assert_not_called()


def test_orchestrator_with_no_available_providers(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(gemini_embedding_enabled=True)

    mock_ollama.side_effect = RuntimeError("Ollama unavailable")

    mock_gemini.side_effect = RuntimeError("Gemini unavailable")

    orchestrator = embedding_factory.get_embedding_orchestrator()

    with pytest.raises(AIProviderUnavailableError):

        orchestrator.embed(["Incident description"])


# ============================================================
# Factory and Orchestrator Integration Tests
# ============================================================


def test_factory_orchestrator_primary_provider(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(gemini_embedding_enabled=True)

    orchestrator = embedding_factory.get_embedding_orchestrator()

    result = orchestrator.embed(["Incident description"])

    assert result.provider_name == "gemini"
    assert result.model_name == "gemini-embedding-001"
    assert result.embeddings == [[0.4, 0.5, 0.6]]

    mock_gemini.return_value.embed.assert_called_once()

    mock_ollama.return_value.embed.assert_not_called()


def test_factory_orchestrator_runtime_failover(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(gemini_embedding_enabled=True)

    mock_gemini.return_value.embed.side_effect = RuntimeError("Gemini request failed")

    mock_ollama.return_value.embed.return_value = [[0.1, 0.2, 0.3]]

    orchestrator = embedding_factory.get_embedding_orchestrator()

    result = orchestrator.embed(["Incident description"])

    assert result.provider_name == "ollama"
    assert result.model_name == "nomic-embed-text"
    assert result.embeddings == [[0.1, 0.2, 0.3]]

    mock_gemini.return_value.embed.assert_called_once()

    mock_ollama.return_value.embed.assert_called_once()


def test_runtime_failure_respects_gemini_opt_in(
    configure_settings,
    mock_ollama,
    mock_gemini,
):

    configure_settings(gemini_embedding_enabled=False)

    mock_ollama.return_value.embed.side_effect = RuntimeError("Ollama request failed")

    orchestrator = embedding_factory.get_embedding_orchestrator()

    with pytest.raises(AIProviderUnavailableError):

        orchestrator.embed(["Incident description"])

    mock_gemini.assert_not_called()
