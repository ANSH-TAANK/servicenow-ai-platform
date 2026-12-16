"""
Unit tests for ResilientIncidentPatternDetector.

Coverage:
- Constructor and dependency injection.
- Minimum incident threshold validation.
- Successful hybrid detection.
- Empty hybrid results.
- Deterministic fallback.
- Unsupported semantic model handling.
- Unexpected exception propagation.
- Fallback exception propagation.
- Actual deterministic detector integration.
- Actual hybrid detector integration.
- Incident preservation and repeatability.

No external AI or ServiceNow API calls are required.
"""

from copy import deepcopy
from unittest.mock import Mock

import pytest

from app.application.problem.embedding_orchestrator import (
    EmbeddingOrchestrator,
    EmbeddingResult,
)
from app.application.problem.hybrid_pattern_detector import (
    HybridIncidentPatternDetector,
)
from app.application.problem.hybrid_similarity_config import (
    UnsupportedSemanticModelError,
)
from app.application.problem.pattern_detector import IncidentPatternDetector
from app.application.problem.resilient_pattern_detector import (
    ResilientIncidentPatternDetector,
)
from app.exceptions.ai import AIProviderUnavailableError

# ============================================================
# Test Helpers
# ============================================================


def make_incident(index: int, **overrides) -> dict:

    incident = {
        "sys_id": f"{index:032x}",
        "number": f"INC{index:07d}",
        "short_description": ("Database connection pool exhausted"),
        "description": ("Reporting queries exhausted database connections"),
        "close_notes": ("Optimized reporting queries restored database connections"),
        "category": "database",
        "subcategory": "sql server",
        "cmdb_ci": "production_database",
        "business_service": "payment_service",
        "assignment_group": "database_support",
        "state": "6",
        "u_created_from": "fastapi_ai_platform",
    }

    incident.update(overrides)

    return incident


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def hybrid_detector() -> Mock:

    return Mock(spec=HybridIncidentPatternDetector)


@pytest.fixture
def deterministic_detector() -> Mock:

    return Mock(spec=IncidentPatternDetector)


@pytest.fixture
def detector(
    hybrid_detector,
    deterministic_detector,
) -> ResilientIncidentPatternDetector:

    return ResilientIncidentPatternDetector(
        hybrid_detector=hybrid_detector,
        deterministic_detector=deterministic_detector,
    )


@pytest.fixture
def five_related_incidents() -> list[dict]:

    return [make_incident(index) for index in range(1, 6)]


@pytest.fixture
def recurring_patterns(
    five_related_incidents,
) -> list[list[dict]]:

    return [five_related_incidents]


# ============================================================
# Constructor and Dependency Injection
# ============================================================


def test_default_constructor():

    detector = ResilientIncidentPatternDetector()

    assert detector._hybrid_detector is None

    assert isinstance(
        detector._deterministic_detector,
        IncidentPatternDetector,
    )


def test_custom_hybrid_detector_is_preserved(
    hybrid_detector,
):

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid_detector,
    )

    assert detector._hybrid_detector is hybrid_detector


def test_custom_deterministic_detector_is_preserved(
    deterministic_detector,
):

    detector = ResilientIncidentPatternDetector(
        deterministic_detector=deterministic_detector,
    )

    assert detector._deterministic_detector is deterministic_detector


def test_both_custom_detectors_are_preserved(
    detector,
    hybrid_detector,
    deterministic_detector,
):

    assert detector._hybrid_detector is hybrid_detector

    assert detector._deterministic_detector is deterministic_detector


def test_default_deterministic_detector_is_created(
    hybrid_detector,
):

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid_detector,
        deterministic_detector=None,
    )

    assert isinstance(
        detector._deterministic_detector,
        IncidentPatternDetector,
    )


def test_default_detectors_are_independent():

    first = ResilientIncidentPatternDetector()
    second = ResilientIncidentPatternDetector()

    assert first._deterministic_detector is not second._deterministic_detector


# ============================================================
# Minimum Incident Threshold Validation
# ============================================================


@pytest.mark.parametrize(
    "minimum_incidents",
    [
        -1,
        0,
        1,
        2,
        3,
        4,
        5.0,
        True,
        False,
        None,
        "5",
    ],
)
def test_invalid_minimum_threshold_is_rejected(
    detector,
    hybrid_detector,
    deterministic_detector,
    minimum_incidents,
):

    with pytest.raises(
        ValueError,
        match="Minimum incident threshold must be an integer",
    ):
        detector.detect_patterns(
            [],
            minimum_incidents=minimum_incidents,
        )

    hybrid_detector.detect_patterns.assert_not_called()

    deterministic_detector.detect_patterns.assert_not_called()


@pytest.mark.parametrize(
    "minimum_incidents",
    [0, 4, True, 5.0, None],
)
def test_invalid_threshold_rejected_without_hybrid(
    deterministic_detector,
    minimum_incidents,
):

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=None,
        deterministic_detector=deterministic_detector,
    )

    with pytest.raises(ValueError):

        detector.detect_patterns(
            [],
            minimum_incidents=minimum_incidents,
        )

    deterministic_detector.detect_patterns.assert_not_called()


def test_default_minimum_threshold_is_forwarded(
    detector,
    hybrid_detector,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.return_value = []

    detector.detect_patterns(five_related_incidents)

    hybrid_detector.detect_patterns.assert_called_once_with(
        incidents=five_related_incidents,
        minimum_incidents=5,
    )


@pytest.mark.parametrize(
    "minimum_incidents",
    [5, 6, 10, 100],
)
def test_valid_custom_threshold_is_forwarded(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
    minimum_incidents,
):

    hybrid_detector.detect_patterns.return_value = []

    detector.detect_patterns(
        five_related_incidents,
        minimum_incidents=minimum_incidents,
    )

    hybrid_detector.detect_patterns.assert_called_once_with(
        incidents=five_related_incidents,
        minimum_incidents=minimum_incidents,
    )

    deterministic_detector.detect_patterns.assert_not_called()


# ============================================================
# Successful Hybrid Detection
# ============================================================


def test_successful_hybrid_detection_returns_patterns(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
    recurring_patterns,
):

    hybrid_detector.detect_patterns.return_value = recurring_patterns

    result = detector.detect_patterns(five_related_incidents)

    assert result == recurring_patterns

    hybrid_detector.detect_patterns.assert_called_once_with(
        incidents=five_related_incidents,
        minimum_incidents=5,
    )

    deterministic_detector.detect_patterns.assert_not_called()


def test_hybrid_result_is_returned_without_transformation(
    detector,
    hybrid_detector,
    recurring_patterns,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.return_value = recurring_patterns

    result = detector.detect_patterns(five_related_incidents)

    assert result is recurring_patterns


def test_hybrid_empty_result_does_not_trigger_fallback(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.return_value = []

    result = detector.detect_patterns(five_related_incidents)

    assert result == []

    hybrid_detector.detect_patterns.assert_called_once()

    deterministic_detector.detect_patterns.assert_not_called()


def test_empty_input_is_forwarded_to_hybrid(
    detector,
    hybrid_detector,
    deterministic_detector,
):

    hybrid_detector.detect_patterns.return_value = []

    result = detector.detect_patterns([])

    assert result == []

    hybrid_detector.detect_patterns.assert_called_once_with(
        incidents=[],
        minimum_incidents=5,
    )

    deterministic_detector.detect_patterns.assert_not_called()


def test_multiple_hybrid_patterns_are_preserved(
    detector,
    hybrid_detector,
    deterministic_detector,
):

    first_group = [make_incident(index) for index in range(1, 6)]

    second_group = [make_incident(index) for index in range(6, 11)]

    expected = [
        first_group,
        second_group,
    ]

    hybrid_detector.detect_patterns.return_value = expected

    result = detector.detect_patterns(first_group + second_group)

    assert result == expected
    assert len(result) == 2

    deterministic_detector.detect_patterns.assert_not_called()


# ============================================================
# Hybrid Detector Not Configured
# ============================================================


def test_missing_hybrid_detector_uses_deterministic(
    deterministic_detector,
    five_related_incidents,
    recurring_patterns,
):

    deterministic_detector.detect_patterns.return_value = recurring_patterns

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=None,
        deterministic_detector=deterministic_detector,
    )

    result = detector.detect_patterns(five_related_incidents)

    assert result == recurring_patterns

    deterministic_detector.detect_patterns.assert_called_once_with(
        incidents=five_related_incidents,
        minimum_incidents=5,
    )


def test_missing_hybrid_returns_empty_deterministic_result(
    deterministic_detector,
):

    deterministic_detector.detect_patterns.return_value = []

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=None,
        deterministic_detector=deterministic_detector,
    )

    assert detector.detect_patterns([]) == []

    deterministic_detector.detect_patterns.assert_called_once_with(
        incidents=[],
        minimum_incidents=5,
    )


def test_custom_threshold_forwarded_without_hybrid(
    deterministic_detector,
    five_related_incidents,
):

    deterministic_detector.detect_patterns.return_value = []

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=None,
        deterministic_detector=deterministic_detector,
    )

    detector.detect_patterns(
        five_related_incidents,
        minimum_incidents=10,
    )

    deterministic_detector.detect_patterns.assert_called_once_with(
        incidents=five_related_incidents,
        minimum_incidents=10,
    )


# ============================================================
# Embedding Provider Failure
# ============================================================


def test_provider_unavailable_triggers_fallback(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
    recurring_patterns,
):

    hybrid_detector.detect_patterns.side_effect = AIProviderUnavailableError()

    deterministic_detector.detect_patterns.return_value = recurring_patterns

    result = detector.detect_patterns(five_related_incidents)

    assert result == recurring_patterns

    hybrid_detector.detect_patterns.assert_called_once_with(
        incidents=five_related_incidents,
        minimum_incidents=5,
    )

    deterministic_detector.detect_patterns.assert_called_once_with(
        incidents=five_related_incidents,
        minimum_incidents=5,
    )


def test_provider_failure_with_empty_fallback_result(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.side_effect = AIProviderUnavailableError()

    deterministic_detector.detect_patterns.return_value = []

    result = detector.detect_patterns(five_related_incidents)

    assert result == []

    hybrid_detector.detect_patterns.assert_called_once()

    deterministic_detector.detect_patterns.assert_called_once()


def test_provider_failure_preserves_custom_threshold(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.side_effect = AIProviderUnavailableError()

    deterministic_detector.detect_patterns.return_value = []

    detector.detect_patterns(
        five_related_incidents,
        minimum_incidents=8,
    )

    hybrid_detector.detect_patterns.assert_called_once_with(
        incidents=five_related_incidents,
        minimum_incidents=8,
    )

    deterministic_detector.detect_patterns.assert_called_once_with(
        incidents=five_related_incidents,
        minimum_incidents=8,
    )


def test_provider_failure_returns_original_fallback_result(
    detector,
    hybrid_detector,
    deterministic_detector,
    recurring_patterns,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.side_effect = AIProviderUnavailableError()

    deterministic_detector.detect_patterns.return_value = recurring_patterns

    result = detector.detect_patterns(five_related_incidents)

    assert result is recurring_patterns


# ============================================================
# Unsupported Semantic Model
# ============================================================


def test_unsupported_semantic_model_triggers_fallback(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
    recurring_patterns,
):

    hybrid_detector.detect_patterns.side_effect = UnsupportedSemanticModelError(
        "Unsupported embedding model"
    )

    deterministic_detector.detect_patterns.return_value = recurring_patterns

    result = detector.detect_patterns(five_related_incidents)

    assert result == recurring_patterns

    hybrid_detector.detect_patterns.assert_called_once()

    deterministic_detector.detect_patterns.assert_called_once_with(
        incidents=five_related_incidents,
        minimum_incidents=5,
    )


def test_unsupported_model_with_empty_fallback_result(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.side_effect = UnsupportedSemanticModelError(
        "Unknown model"
    )

    deterministic_detector.detect_patterns.return_value = []

    assert detector.detect_patterns(five_related_incidents) == []

    deterministic_detector.detect_patterns.assert_called_once()


def test_unsupported_model_preserves_custom_threshold(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.side_effect = UnsupportedSemanticModelError(
        "Unknown model"
    )

    deterministic_detector.detect_patterns.return_value = []

    detector.detect_patterns(
        five_related_incidents,
        minimum_incidents=7,
    )

    deterministic_detector.detect_patterns.assert_called_once_with(
        incidents=five_related_incidents,
        minimum_incidents=7,
    )


def test_unsupported_model_error_is_value_error_subclass():

    assert issubclass(
        UnsupportedSemanticModelError,
        ValueError,
    )


# ============================================================
# Unexpected Exception Propagation
# ============================================================


@pytest.mark.parametrize(
    "error",
    [
        ValueError("Invalid embedding alignment"),
        RuntimeError("Unexpected runtime failure"),
        TypeError("Unexpected input type"),
        KeyError("missing_field"),
        AttributeError("Unexpected attribute"),
        AssertionError("Internal assertion failed"),
        TimeoutError("Unexpected timeout"),
        ConnectionError("Unexpected connection failure"),
    ],
)
def test_unexpected_errors_do_not_trigger_fallback(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
    error,
):

    hybrid_detector.detect_patterns.side_effect = error

    with pytest.raises(type(error)) as exc_info:

        detector.detect_patterns(five_related_incidents)

    assert exc_info.value is error

    hybrid_detector.detect_patterns.assert_called_once()

    deterministic_detector.detect_patterns.assert_not_called()


def test_generic_value_error_is_not_unsupported_model(
    detector,
    hybrid_detector,
    deterministic_detector,
):

    hybrid_detector.detect_patterns.side_effect = ValueError(
        "Invalid embedding alignment"
    )

    with pytest.raises(
        ValueError,
        match="Invalid embedding alignment",
    ):
        detector.detect_patterns([])

    deterministic_detector.detect_patterns.assert_not_called()


# ============================================================
# Deterministic Fallback Failure
# ============================================================


@pytest.mark.parametrize(
    "hybrid_error",
    [
        AIProviderUnavailableError(),
        UnsupportedSemanticModelError("Unknown model"),
    ],
)
@pytest.mark.parametrize(
    "fallback_error",
    [
        RuntimeError("Deterministic failure"),
        ValueError("Invalid deterministic input"),
        AIProviderUnavailableError(),
    ],
)
def test_fallback_errors_propagate(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
    hybrid_error,
    fallback_error,
):

    hybrid_detector.detect_patterns.side_effect = hybrid_error

    deterministic_detector.detect_patterns.side_effect = fallback_error

    with pytest.raises(type(fallback_error)) as exc_info:

        detector.detect_patterns(five_related_incidents)

    assert exc_info.value is fallback_error

    hybrid_detector.detect_patterns.assert_called_once()

    deterministic_detector.detect_patterns.assert_called_once()


def test_direct_deterministic_failure_propagates(
    deterministic_detector,
    five_related_incidents,
):

    deterministic_detector.detect_patterns.side_effect = RuntimeError(
        "Deterministic detection failed"
    )

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=None,
        deterministic_detector=deterministic_detector,
    )

    with pytest.raises(
        RuntimeError,
        match="Deterministic detection failed",
    ):
        detector.detect_patterns(five_related_incidents)

    deterministic_detector.detect_patterns.assert_called_once()


# ============================================================
# Actual Deterministic Detector Integration
# ============================================================


def test_default_detector_identifies_real_deterministic_pattern(
    five_related_incidents,
):

    detector = ResilientIncidentPatternDetector()

    result = detector.detect_patterns(five_related_incidents)

    assert len(result) == 1
    assert len(result[0]) == 5

    assert {incident["sys_id"] for incident in result[0]} == {
        incident["sys_id"] for incident in five_related_incidents
    }


def test_default_detector_rejects_four_incidents(
    five_related_incidents,
):

    detector = ResilientIncidentPatternDetector()

    assert detector.detect_patterns(five_related_incidents[:4]) == []


def test_default_detector_rejects_duplicate_ids():

    detector = ResilientIncidentPatternDetector()

    incidents = [make_incident(1) for _ in range(5)]

    assert detector.detect_patterns(incidents) == []


def test_default_detector_handles_empty_input():

    detector = ResilientIncidentPatternDetector()

    assert detector.detect_patterns([]) == []


def test_default_detector_respects_higher_threshold(
    five_related_incidents,
):

    detector = ResilientIncidentPatternDetector()

    assert (
        detector.detect_patterns(
            five_related_incidents,
            minimum_incidents=6,
        )
        == []
    )


def test_actual_deterministic_fallback_after_provider_failure(
    hybrid_detector,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.side_effect = AIProviderUnavailableError()

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid_detector,
    )

    result = detector.detect_patterns(five_related_incidents)

    assert len(result) == 1
    assert len(result[0]) == 5


def test_actual_deterministic_fallback_after_unsupported_model(
    hybrid_detector,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.side_effect = UnsupportedSemanticModelError(
        "Unknown model"
    )

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid_detector,
    )

    result = detector.detect_patterns(five_related_incidents)

    assert len(result) == 1
    assert len(result[0]) == 5


# ============================================================
# Actual Hybrid Detector Integration
# ============================================================


def test_actual_hybrid_detection_succeeds(
    deterministic_detector,
    five_related_incidents,
):

    orchestrator = Mock(spec=EmbeddingOrchestrator)

    orchestrator.embed.return_value = EmbeddingResult(
        provider_name="ollama",
        model_name="nomic-embed-text",
        embeddings=[[1.0, 0.0] for _ in range(5)],
    )

    hybrid = HybridIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
    )

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid,
        deterministic_detector=deterministic_detector,
    )

    result = detector.detect_patterns(five_related_incidents)

    assert len(result) == 1
    assert len(result[0]) == 5

    orchestrator.embed.assert_called_once()

    deterministic_detector.detect_patterns.assert_not_called()


def test_actual_hybrid_empty_result_does_not_trigger_fallback(
    deterministic_detector,
    five_related_incidents,
):

    orchestrator = Mock(spec=EmbeddingOrchestrator)

    orchestrator.embed.return_value = EmbeddingResult(
        provider_name="ollama",
        model_name="nomic-embed-text",
        embeddings=[
            [1.0 if row == column else 0.0 for column in range(5)] for row in range(5)
        ],
    )

    hybrid = HybridIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
    )

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid,
        deterministic_detector=deterministic_detector,
    )

    assert detector.detect_patterns(five_related_incidents) == []

    orchestrator.embed.assert_called_once()

    deterministic_detector.detect_patterns.assert_not_called()


def test_actual_hybrid_provider_failure_uses_real_fallback(
    five_related_incidents,
):

    orchestrator = Mock(spec=EmbeddingOrchestrator)

    orchestrator.embed.side_effect = AIProviderUnavailableError()

    hybrid = HybridIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
    )

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid,
    )

    result = detector.detect_patterns(five_related_incidents)

    assert len(result) == 1
    assert len(result[0]) == 5

    orchestrator.embed.assert_called_once()


def test_actual_unsupported_model_uses_real_fallback(
    five_related_incidents,
):

    orchestrator = Mock(spec=EmbeddingOrchestrator)

    orchestrator.embed.return_value = EmbeddingResult(
        provider_name="ollama",
        model_name="unknown-model",
        embeddings=[[1.0, 0.0] for _ in range(5)],
    )

    hybrid = HybridIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
    )

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid,
    )

    result = detector.detect_patterns(five_related_incidents)

    assert len(result) == 1
    assert len(result[0]) == 5

    orchestrator.embed.assert_called_once()


def test_actual_embedding_count_mismatch_propagates(
    deterministic_detector,
    five_related_incidents,
):

    orchestrator = Mock(spec=EmbeddingOrchestrator)

    orchestrator.embed.return_value = EmbeddingResult(
        provider_name="ollama",
        model_name="nomic-embed-text",
        embeddings=[[1.0, 0.0] for _ in range(4)],
    )

    hybrid = HybridIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
    )

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid,
        deterministic_detector=deterministic_detector,
    )

    with pytest.raises(
        ValueError,
        match="Embedding count does not match",
    ):
        detector.detect_patterns(five_related_incidents)

    deterministic_detector.detect_patterns.assert_not_called()


def test_actual_hybrid_skips_embeddings_for_insufficient_incidents(
    deterministic_detector,
    five_related_incidents,
):

    orchestrator = Mock(spec=EmbeddingOrchestrator)

    hybrid = HybridIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
    )

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid,
        deterministic_detector=deterministic_detector,
    )

    result = detector.detect_patterns(five_related_incidents[:4])

    assert result == []

    orchestrator.embed.assert_not_called()

    deterministic_detector.detect_patterns.assert_not_called()


# ============================================================
# Recovery and Repeatability
# ============================================================


def test_hybrid_is_retried_on_next_detection(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
    recurring_patterns,
):

    hybrid_detector.detect_patterns.side_effect = [
        AIProviderUnavailableError(),
        recurring_patterns,
    ]

    deterministic_detector.detect_patterns.return_value = []

    first = detector.detect_patterns(five_related_incidents)

    second = detector.detect_patterns(five_related_incidents)

    assert first == []
    assert second == recurring_patterns

    assert hybrid_detector.detect_patterns.call_count == 2

    deterministic_detector.detect_patterns.assert_called_once()


def test_repeated_provider_failures_use_fallback_each_time(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
    recurring_patterns,
):

    hybrid_detector.detect_patterns.side_effect = AIProviderUnavailableError()

    deterministic_detector.detect_patterns.return_value = recurring_patterns

    first = detector.detect_patterns(five_related_incidents)

    second = detector.detect_patterns(five_related_incidents)

    assert first == second

    assert hybrid_detector.detect_patterns.call_count == 2

    assert deterministic_detector.detect_patterns.call_count == 2


def test_successful_hybrid_then_provider_failure(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
    recurring_patterns,
):

    hybrid_detector.detect_patterns.side_effect = [
        recurring_patterns,
        AIProviderUnavailableError(),
    ]

    deterministic_detector.detect_patterns.return_value = []

    first = detector.detect_patterns(five_related_incidents)

    deterministic_detector.detect_patterns.assert_not_called()

    second = detector.detect_patterns(five_related_incidents)

    assert first == recurring_patterns
    assert second == []

    deterministic_detector.detect_patterns.assert_called_once()


# ============================================================
# Incident Preservation and Immutability
# ============================================================


def test_hybrid_receives_original_incident_list(
    detector,
    hybrid_detector,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.return_value = []

    detector.detect_patterns(five_related_incidents)

    forwarded = hybrid_detector.detect_patterns.call_args.kwargs["incidents"]

    assert forwarded is five_related_incidents


def test_fallback_receives_original_incident_list(
    detector,
    hybrid_detector,
    deterministic_detector,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.side_effect = AIProviderUnavailableError()

    deterministic_detector.detect_patterns.return_value = []

    detector.detect_patterns(five_related_incidents)

    forwarded = deterministic_detector.detect_patterns.call_args.kwargs["incidents"]

    assert forwarded is five_related_incidents


def test_actual_deterministic_detection_preserves_input(
    five_related_incidents,
):

    original = deepcopy(five_related_incidents)

    detector = ResilientIncidentPatternDetector()

    detector.detect_patterns(five_related_incidents)

    assert five_related_incidents == original


def test_actual_fallback_preserves_input(
    hybrid_detector,
    five_related_incidents,
):

    original = deepcopy(five_related_incidents)

    hybrid_detector.detect_patterns.side_effect = AIProviderUnavailableError()

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid_detector,
    )

    detector.detect_patterns(five_related_incidents)

    assert five_related_incidents == original


def test_actual_fallback_preserves_supporting_incident_ids(
    hybrid_detector,
    five_related_incidents,
):

    hybrid_detector.detect_patterns.side_effect = AIProviderUnavailableError()

    detector = ResilientIncidentPatternDetector(
        hybrid_detector=hybrid_detector,
    )

    result = detector.detect_patterns(five_related_incidents)

    expected_ids = {incident["sys_id"] for incident in five_related_incidents}

    actual_ids = {incident["sys_id"] for pattern in result for incident in pattern}

    assert actual_ids == expected_ids


# ============================================================
# Logging
# ============================================================


def test_provider_failure_logs_fallback_warning(
    detector,
    hybrid_detector,
    deterministic_detector,
    caplog,
):

    hybrid_detector.detect_patterns.side_effect = AIProviderUnavailableError()

    deterministic_detector.detect_patterns.return_value = []

    with caplog.at_level("WARNING"):

        detector.detect_patterns([])

    assert "Semantic embedding providers are unavailable" in caplog.text

    assert "Falling back to deterministic detection" in caplog.text


def test_unsupported_model_logs_fallback_warning(
    detector,
    hybrid_detector,
    deterministic_detector,
    caplog,
):

    hybrid_detector.detect_patterns.side_effect = UnsupportedSemanticModelError(
        "Unknown model"
    )

    deterministic_detector.detect_patterns.return_value = []

    with caplog.at_level("WARNING"):

        detector.detect_patterns([])

    assert "Unsupported semantic model configuration" in caplog.text

    assert "Falling back to deterministic detection" in caplog.text


def test_successful_empty_result_does_not_log_fallback(
    detector,
    hybrid_detector,
    deterministic_detector,
    caplog,
):

    hybrid_detector.detect_patterns.return_value = []

    with caplog.at_level("WARNING"):

        detector.detect_patterns([])

    assert "Falling back to deterministic detection" not in caplog.text

    deterministic_detector.detect_patterns.assert_not_called()
