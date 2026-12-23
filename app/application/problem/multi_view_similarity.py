"""
Multi-view Incident Similarity

Purpose:
- Evaluate incident context and resolution similarity independently.
- Support explicitly configured semantic thresholds.
- Handle missing resolution evidence conservatively.
- Provide explainable preliminary similarity decisions.

This module DOES NOT:
- Generate embeddings.
- Call external AI providers.
- Detect incident conflicts.
- Perform incident clustering.
- Confirm root causes.
- Create ServiceNow records.
"""

from dataclasses import dataclass


# ============================================================
# Multi-view Similarity Configuration
# ============================================================


@dataclass(frozen=True, slots=True)
class MultiViewSimilarityConfig:
    """
    Semantic thresholds for multi-view incident comparison.

    Thresholds must be explicitly supplied and calibrated
    for the embedding provider and model being used.
    """

    context_threshold: float

    resolution_threshold: float

    missing_resolution_context_threshold: float

    def __post_init__(self) -> None:

        thresholds = (
            ("context_threshold", self.context_threshold),
            ("resolution_threshold", self.resolution_threshold),
            (
                "missing_resolution_context_threshold",
                self.missing_resolution_context_threshold,
            ),
        )

        for name, value in thresholds:

            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 0 < value <= 1
            ):
                raise ValueError(
                    f"{name} must be a number between 0 and 1, "
                    "excluding zero."
                )

        if (
            self.missing_resolution_context_threshold
            < self.context_threshold
        ):
            raise ValueError(
                "Missing-resolution context threshold cannot "
                "be lower than the regular context threshold."
            )


# ============================================================
# Multi-view Similarity Result
# ============================================================


@dataclass(frozen=True, slots=True)
class MultiViewSimilarityResult:
    """
    Explainable preliminary incident similarity result.

    A qualifying pair is only eligible for further
    conflict validation and clustering.
    """

    context_score: float

    resolution_score: float | None

    effective_context_threshold: float

    resolution_threshold: float

    context_passed: bool

    resolution_passed: bool | None

    @property
    def resolution_available(self) -> bool:
        """
        Whether comparable resolution evidence was available
        for both incidents.
        """

        return self.resolution_score is not None

    @property
    def qualifies(self) -> bool:
        """
        Determine whether the preliminary similarity gates pass.

        Missing resolution evidence is allowed only when the
        configured stronger context threshold is satisfied.
        """

        return (
            self.context_passed
            and self.resolution_passed is not False
        )

    @property
    def provisional_without_resolution(self) -> bool:
        """
        Identify qualifying pairs without comparable
        resolution evidence.
        """

        return self.qualifies and not self.resolution_available

    @property
    def ranking_score(self) -> float:
        """
        Return a conservative similarity ranking score.

        When both views are available, use the weaker
        similarity signal.

        When resolution evidence is unavailable, use the
        context score without inventing a resolution score.

        This score does not represent RCA confidence.
        """

        if self.resolution_score is None:
            return self.context_score

        return min(
            self.context_score,
            self.resolution_score,
        )


# ============================================================
# Multi-view Similarity Engine
# ============================================================


class MultiViewSimilarityEngine:
    """
    Evaluates independent semantic similarity scores
    for historical incident pairs.
    """

    def __init__(
        self,
        config: MultiViewSimilarityConfig,
    ) -> None:

        self._config = config

    # ========================================================
    # Similarity Score Validation
    # ========================================================

    @staticmethod
    def _validate_score(
        name: str,
        value: float,
    ) -> float:
        """
        Validate a cosine similarity score.

        Valid similarity scores range from -1.0 to 1.0.
        """

        if (
            isinstance(value, bool)
            or not isinstance(value, (int, float))
            or not -1.0 <= value <= 1.0
        ):
            raise ValueError(
                f"{name} must be a finite numeric score "
                "between -1.0 and 1.0."
            )

        return float(value)

    # ========================================================
    # Similarity Evaluation
    # ========================================================

    def calculate(
        self,
        *,
        context_score: float,
        resolution_score: float | None = None,
    ) -> MultiViewSimilarityResult:
        """
        Evaluate an incident pair using independent
        context and resolution similarity.

        None represents unavailable comparable resolution
        evidence, not zero similarity.
        """

        context_score = self._validate_score(
            "Context similarity",
            context_score,
        )

        if resolution_score is not None:

            resolution_score = self._validate_score(
                "Resolution similarity",
                resolution_score,
            )

            effective_context_threshold = (
                self._config.context_threshold
            )

            resolution_passed = (
                resolution_score
                >= self._config.resolution_threshold
            )

        else:

            effective_context_threshold = (
                self._config.missing_resolution_context_threshold
            )

            resolution_passed = None

        context_passed = (
            context_score >= effective_context_threshold
        )

        return MultiViewSimilarityResult(
            context_score=context_score,
            resolution_score=resolution_score,
            effective_context_threshold=(
                effective_context_threshold
            ),
            resolution_threshold=(
                self._config.resolution_threshold
            ),
            context_passed=context_passed,
            resolution_passed=resolution_passed,
        )