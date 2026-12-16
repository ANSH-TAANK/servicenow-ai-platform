"""
Semantic Similarity Utilities

Purpose:
- Calculate cosine similarity between embedding vectors.
- Validate embedding dimensions and numerical values.
- Support semantic incident pattern detection.
- Prevent invalid similarity calculations.

No external dependencies are required.
"""

import math

# ============================================================
# Vector Validation
# ============================================================


def _validate_vector(
    vector: list[float],
) -> None:
    """Validate an embedding vector."""

    if not isinstance(vector, list) or not vector:
        raise ValueError("Embedding vector must be a non-empty list.")

    for value in vector:

        if isinstance(value, bool) or not isinstance(value, (int, float)):
            raise ValueError("Embedding vector contains a non-numeric value.")

        if not math.isfinite(value):
            raise ValueError("Embedding vector contains a non-finite value.")

    if not any(vector):
        raise ValueError("Embedding vector cannot be a zero vector.")


# ============================================================
# Cosine Similarity
# ============================================================


def cosine_similarity(
    vector_a: list[float],
    vector_b: list[float],
) -> float:
    """Calculate cosine similarity between two embedding vectors.

    Returns:
        A similarity score between -1.0 and 1.0.

    Raises:
        ValueError: If either vector is invalid or their
        dimensions do not match.
    """

    _validate_vector(vector_a)
    _validate_vector(vector_b)

    if len(vector_a) != len(vector_b):
        raise ValueError("Embedding vectors must have matching dimensions.")

    # Scale vectors to avoid numerical overflow or underflow.
    scale_a = max(abs(value) for value in vector_a)
    scale_b = max(abs(value) for value in vector_b)

    scaled_a = [value / scale_a for value in vector_a]

    scaled_b = [value / scale_b for value in vector_b]

    # Calculate the dot product.
    dot_product = math.fsum(a * b for a, b in zip(scaled_a, scaled_b))

    # Calculate vector magnitudes.
    magnitude_a = math.sqrt(math.fsum(value * value for value in scaled_a))

    magnitude_b = math.sqrt(math.fsum(value * value for value in scaled_b))

    similarity = dot_product / (magnitude_a * magnitude_b)

    # Protect against floating-point rounding errors.
    return max(-1.0, min(1.0, similarity))
