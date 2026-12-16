"""
Unit tests for semantic similarity utilities.

Purpose:
- Validate cosine similarity calculations.
- Verify numerical stability.
- Reject invalid embedding vectors.
- Ensure dimension consistency.
- Validate similarity score boundaries.

No external API requests are required.
"""

import math

import pytest

from app.application.problem.semantic_similarity import cosine_similarity

# ============================================================
# Basic Mathematical Tests
# ============================================================


def test_identical_vectors():

    result = cosine_similarity(
        [1.0, 2.0, 3.0],
        [1.0, 2.0, 3.0],
    )

    assert result == pytest.approx(1.0)


def test_orthogonal_vectors():

    result = cosine_similarity(
        [1.0, 0.0],
        [0.0, 1.0],
    )

    assert result == pytest.approx(0.0)


def test_opposite_vectors():

    result = cosine_similarity(
        [1.0, 2.0, 3.0],
        [-1.0, -2.0, -3.0],
    )

    assert result == pytest.approx(-1.0)


def test_partial_similarity():

    result = cosine_similarity(
        [1.0, 0.0],
        [1.0, 1.0],
    )

    assert result == pytest.approx(1 / math.sqrt(2))


def test_negative_similarity():

    result = cosine_similarity(
        [1.0, 0.0],
        [-1.0, 1.0],
    )

    assert result == pytest.approx(-1 / math.sqrt(2))


def test_same_direction_different_magnitude():

    result = cosine_similarity(
        [1.0, 2.0, 3.0],
        [10.0, 20.0, 30.0],
    )

    assert result == pytest.approx(1.0)


def test_similarity_is_symmetric():

    vector_a = [1.0, 2.0, 3.0]
    vector_b = [3.0, 2.0, 1.0]

    assert cosine_similarity(
        vector_a,
        vector_b,
    ) == pytest.approx(
        cosine_similarity(
            vector_b,
            vector_a,
        )
    )


def test_integer_vectors():

    result = cosine_similarity(
        [1, 2, 3],
        [1, 2, 3],
    )

    assert result == pytest.approx(1.0)


def test_single_dimension_vectors():

    result = cosine_similarity(
        [2.0],
        [5.0],
    )

    assert result == pytest.approx(1.0)


# ============================================================
# High-Dimensional Embedding Tests
# ============================================================


def test_768_dimension_identical_vectors():

    vector = [float(index + 1) for index in range(768)]

    result = cosine_similarity(
        vector,
        vector.copy(),
    )

    assert result == pytest.approx(1.0)


def test_768_dimension_orthogonal_vectors():

    vector_a = [0.0] * 768
    vector_b = [0.0] * 768

    vector_a[0] = 1.0
    vector_b[767] = 1.0

    result = cosine_similarity(
        vector_a,
        vector_b,
    )

    assert result == pytest.approx(0.0)


def test_768_dimension_opposite_vectors():

    vector_a = [float(index + 1) for index in range(768)]

    vector_b = [-value for value in vector_a]

    result = cosine_similarity(
        vector_a,
        vector_b,
    )

    assert result == pytest.approx(-1.0)


# ============================================================
# Numerical Stability Tests
# ============================================================


def test_very_large_vector_values():

    result = cosine_similarity(
        [1e308, 1e308],
        [1e308, 1e308],
    )

    assert math.isfinite(result)
    assert result == pytest.approx(1.0)


def test_very_small_vector_values():

    result = cosine_similarity(
        [1e-308, 1e-308],
        [1e-308, 1e-308],
    )

    assert math.isfinite(result)
    assert result == pytest.approx(1.0)


def test_different_vector_scales():

    result = cosine_similarity(
        [1e308, 1e308],
        [1e-308, 1e-308],
    )

    assert math.isfinite(result)
    assert result == pytest.approx(1.0)


@pytest.mark.parametrize(
    "vector_a, vector_b",
    [
        ([1.0, 2.0], [1.0, 2.0]),
        ([1.0, 2.0], [-1.0, -2.0]),
        ([1.0, 0.0], [0.0, 1.0]),
        ([0.1, 0.2], [0.3, 0.4]),
    ],
)
def test_similarity_score_boundaries(
    vector_a,
    vector_b,
):

    result = cosine_similarity(
        vector_a,
        vector_b,
    )

    assert -1.0 <= result <= 1.0


# ============================================================
# Invalid Vector Tests
# ============================================================


@pytest.mark.parametrize(
    "invalid_vector",
    [
        [],
        None,
        "invalid",
        {},
        (1.0, 2.0),
    ],
)
def test_invalid_vector_format(
    invalid_vector,
):

    with pytest.raises(ValueError):

        cosine_similarity(
            invalid_vector,
            [1.0, 2.0],
        )


@pytest.mark.parametrize(
    "invalid_value",
    [
        None,
        "invalid",
        True,
        False,
        [],
        {},
    ],
)
def test_non_numeric_vector_values(
    invalid_value,
):

    with pytest.raises(ValueError):

        cosine_similarity(
            [1.0, invalid_value],
            [1.0, 2.0],
        )


@pytest.mark.parametrize(
    "invalid_value",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_non_finite_vector_values(
    invalid_value,
):

    with pytest.raises(ValueError):

        cosine_similarity(
            [1.0, invalid_value],
            [1.0, 2.0],
        )


def test_zero_vector_a():

    with pytest.raises(ValueError):

        cosine_similarity(
            [0.0, 0.0],
            [1.0, 2.0],
        )


def test_zero_vector_b():

    with pytest.raises(ValueError):

        cosine_similarity(
            [1.0, 2.0],
            [0.0, 0.0],
        )


def test_both_zero_vectors():

    with pytest.raises(ValueError):

        cosine_similarity(
            [0.0, 0.0],
            [0.0, 0.0],
        )


def test_dimension_mismatch():

    with pytest.raises(ValueError):

        cosine_similarity(
            [1.0, 2.0],
            [1.0, 2.0, 3.0],
        )


def test_invalid_second_vector():

    with pytest.raises(ValueError):

        cosine_similarity(
            [1.0, 2.0],
            [1.0, float("nan")],
        )


# ============================================================
# Input Integrity Test
# ============================================================


def test_input_vectors_are_not_modified():

    vector_a = [1.0, 2.0, 3.0]
    vector_b = [3.0, 2.0, 1.0]

    original_a = vector_a.copy()
    original_b = vector_b.copy()

    cosine_similarity(
        vector_a,
        vector_b,
    )

    assert vector_a == original_a
    assert vector_b == original_b
