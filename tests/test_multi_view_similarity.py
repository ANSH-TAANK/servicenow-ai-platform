"""
Unit tests for multi-view incident similarity.

No external AI providers or ServiceNow APIs are required.
"""

from dataclasses import FrozenInstanceError

import pytest

from app.application.problem.multi_view_similarity import (
    MultiViewSimilarityConfig,
    MultiViewSimilarityEngine,
)

# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def config() -> MultiViewSimilarityConfig:

    return MultiViewSimilarityConfig(
        context_threshold=0.75,
        resolution_threshold=0.75,
        missing_resolution_context_threshold=0.90,
    )


@pytest.fixture
def engine(
    config: MultiViewSimilarityConfig,
) -> MultiViewSimilarityEngine:

    return MultiViewSimilarityEngine(
        config=config,
    )


# ============================================================
# Configuration Validation
# ============================================================


def test_valid_configuration(config):

    assert config.context_threshold == 0.75
    assert config.resolution_threshold == 0.75
    assert config.missing_resolution_context_threshold == 0.90


@pytest.mark.parametrize(
    "field",
    [
        "context_threshold",
        "resolution_threshold",
        "missing_resolution_context_threshold",
    ],
)
@pytest.mark.parametrize(
    "value",
    [
        -0.1,
        0,
        1.1,
        True,
        None,
        "0.75",
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_invalid_threshold(field, value):

    values = {
        "context_threshold": 0.75,
        "resolution_threshold": 0.75,
        "missing_resolution_context_threshold": 0.90,
    }

    values[field] = value

    with pytest.raises(ValueError):
        MultiViewSimilarityConfig(**values)


def test_missing_resolution_threshold_cannot_be_lower():

    with pytest.raises(ValueError):

        MultiViewSimilarityConfig(
            context_threshold=0.80,
            resolution_threshold=0.75,
            missing_resolution_context_threshold=0.70,
        )


def test_equal_context_thresholds_are_allowed():

    config = MultiViewSimilarityConfig(
        context_threshold=0.85,
        resolution_threshold=0.75,
        missing_resolution_context_threshold=0.85,
    )

    assert config.context_threshold == (config.missing_resolution_context_threshold)


def test_configuration_is_immutable(config):

    with pytest.raises(FrozenInstanceError):

        setattr(config, "context_threshold", 0.50)


# ============================================================
# Complete Evidence
# ============================================================


def test_both_views_qualify(engine):

    result = engine.calculate(
        context_score=0.92,
        resolution_score=0.88,
    )

    assert result.context_passed is True
    assert result.resolution_passed is True
    assert result.resolution_available is True
    assert result.qualifies is True
    assert result.provisional_without_resolution is False


def test_high_context_cannot_override_low_resolution(engine):

    result = engine.calculate(
        context_score=0.99,
        resolution_score=0.25,
    )

    assert result.context_passed is True
    assert result.resolution_passed is False
    assert result.qualifies is False


def test_high_resolution_cannot_override_low_context(engine):

    result = engine.calculate(
        context_score=0.30,
        resolution_score=0.99,
    )

    assert result.context_passed is False
    assert result.resolution_passed is True
    assert result.qualifies is False


def test_both_views_fail(engine):

    result = engine.calculate(
        context_score=0.30,
        resolution_score=0.25,
    )

    assert result.qualifies is False


def test_scores_equal_to_threshold_qualify(engine):

    result = engine.calculate(
        context_score=0.75,
        resolution_score=0.75,
    )

    assert result.qualifies is True


def test_effective_regular_context_threshold(engine):

    result = engine.calculate(
        context_score=0.85,
        resolution_score=0.85,
    )

    assert result.effective_context_threshold == 0.75


# ============================================================
# Missing Resolution Evidence
# ============================================================


def test_missing_resolution_with_strong_context(engine):

    result = engine.calculate(
        context_score=0.95,
        resolution_score=None,
    )

    assert result.resolution_available is False
    assert result.resolution_passed is None
    assert result.qualifies is True
    assert result.provisional_without_resolution is True


def test_missing_resolution_requires_stronger_context(engine):

    result = engine.calculate(
        context_score=0.85,
        resolution_score=None,
    )

    assert result.context_passed is False
    assert result.qualifies is False


def test_missing_resolution_at_exact_threshold(engine):

    result = engine.calculate(
        context_score=0.90,
        resolution_score=None,
    )

    assert result.qualifies is True


def test_missing_resolution_effective_threshold(engine):

    result = engine.calculate(
        context_score=0.95,
        resolution_score=None,
    )

    assert result.effective_context_threshold == 0.90


def test_missing_resolution_is_not_zero_similarity(engine):

    missing = engine.calculate(
        context_score=0.95,
        resolution_score=None,
    )

    zero = engine.calculate(
        context_score=0.95,
        resolution_score=0.0,
    )

    assert missing.qualifies is True
    assert zero.qualifies is False

    assert missing.resolution_available is False
    assert zero.resolution_available is True


# ============================================================
# Ranking Score
# ============================================================


def test_ranking_uses_weaker_similarity_signal(engine):

    result = engine.calculate(
        context_score=0.95,
        resolution_score=0.80,
    )

    assert result.ranking_score == 0.80


def test_context_can_be_weaker_signal(engine):

    result = engine.calculate(
        context_score=0.80,
        resolution_score=0.95,
    )

    assert result.ranking_score == 0.80


def test_ranking_with_missing_resolution(engine):

    result = engine.calculate(
        context_score=0.95,
        resolution_score=None,
    )

    assert result.ranking_score == 0.95


# ============================================================
# Score Validation
# ============================================================


@pytest.mark.parametrize(
    "value",
    [
        -1.1,
        1.1,
        True,
        None,
        "0.90",
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_invalid_context_score(engine, value):

    with pytest.raises(ValueError):

        engine.calculate(
            context_score=value,
            resolution_score=0.85,
        )


@pytest.mark.parametrize(
    "value",
    [
        -1.1,
        1.1,
        False,
        "0.90",
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_invalid_resolution_score(engine, value):

    with pytest.raises(ValueError):

        engine.calculate(
            context_score=0.90,
            resolution_score=value,
        )


def test_negative_valid_similarity_is_rejected(engine):

    result = engine.calculate(
        context_score=-0.5,
        resolution_score=-0.2,
    )

    assert result.qualifies is False


def test_perfect_similarity_qualifies(engine):

    result = engine.calculate(
        context_score=1.0,
        resolution_score=1.0,
    )

    assert result.qualifies is True
    assert result.ranking_score == 1.0


def test_result_is_immutable(engine):

    result = engine.calculate(
        context_score=0.90,
        resolution_score=0.85,
    )

    with pytest.raises(FrozenInstanceError):

        setattr(result, "context_score", 0.10)
