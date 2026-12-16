"""
Hybrid Incident Similarity Engine

Purpose:
- Combine semantic and deterministic incident evidence.
- Calculate lexical description similarity.
- Evaluate historical resolution notes.
- Compare ServiceNow metadata.
- Apply model-specific semantic thresholds.
- Return explainable preliminary similarity results.

This component does not call embedding providers,
perform clustering or modify ServiceNow records.
"""

import math
from dataclasses import dataclass

from app.application.problem.hybrid_similarity_config import (
    HybridSimilarityConfig,
    SemanticSimilarityConfig,
)
from app.application.problem.pattern_detector import IncidentPatternDetector

# ============================================================
# Hybrid Similarity Result
# ============================================================


@dataclass(frozen=True)
class HybridSimilarityResult:
    """Explainable similarity result for an incident pair."""

    semantic_score: float
    lexical_score: float
    resolution_score: float
    metadata_score: float

    hybrid_score: float

    semantic_candidate: bool
    strong_semantic_similarity: bool

    lexical_available: bool
    resolution_available: bool

    metadata_fields_compared: int
    metadata_fields_matched: int

    qualifies: bool


# ============================================================
# Hybrid Similarity Engine
# ============================================================


class HybridSimilarityEngine:
    """Calculate combined historical incident similarity."""

    LEXICAL_WEIGHTS = {
        "short_description": 0.45,
        "description": 0.55,
    }

    METADATA_FIELDS = (
        "category",
        "subcategory",
        "cmdb_ci",
        "business_service",
        "assignment_group",
    )

    def __init__(
        self,
        semantic_config: SemanticSimilarityConfig,
        hybrid_config: HybridSimilarityConfig | None = None,
    ) -> None:

        self._semantic_config = semantic_config

        self._hybrid_config = (
            hybrid_config if hybrid_config is not None else HybridSimilarityConfig()
        )

    # --------------------------------------------------------
    # Text Handling
    # --------------------------------------------------------

    @staticmethod
    def _get_text(value: object) -> str:
        """Return usable incident text."""

        if not isinstance(value, str):
            return ""

        return value.strip()

    # --------------------------------------------------------
    # Lexical Similarity
    # --------------------------------------------------------

    def _calculate_lexical_similarity(
        self,
        first: dict,
        second: dict,
    ) -> tuple[float, bool]:

        score = 0.0
        available_weight = 0.0

        for field, weight in self.LEXICAL_WEIGHTS.items():

            first_text = self._get_text(first.get(field))

            second_text = self._get_text(second.get(field))

            if not IncidentPatternDetector._tokenize(first_text):
                continue

            if not IncidentPatternDetector._tokenize(second_text):
                continue

            similarity = IncidentPatternDetector._text_similarity(
                first_text,
                second_text,
            )

            score += similarity * weight
            available_weight += weight

        if available_weight == 0:
            return 0.0, False

        return score, True

    # --------------------------------------------------------
    # Resolution Similarity
    # --------------------------------------------------------

    def _calculate_resolution_similarity(
        self,
        first: dict,
        second: dict,
    ) -> tuple[float, bool]:

        first_notes = self._get_text(first.get("close_notes"))

        second_notes = self._get_text(second.get("close_notes"))

        if not IncidentPatternDetector._tokenize(first_notes):
            return 0.0, False

        if not IncidentPatternDetector._tokenize(second_notes):
            return 0.0, False

        similarity = IncidentPatternDetector._text_similarity(
            first_notes,
            second_notes,
        )

        return similarity, True

    # --------------------------------------------------------
    # Metadata Similarity
    # --------------------------------------------------------

    def _calculate_metadata_similarity(
        self,
        first: dict,
        second: dict,
    ) -> tuple[float, int, int]:

        compared = 0
        matched = 0

        for field in self.METADATA_FIELDS:

            first_value = IncidentPatternDetector._get_reference_value(first.get(field))

            second_value = IncidentPatternDetector._get_reference_value(
                second.get(field)
            )

            if first_value is None or second_value is None:
                continue

            compared += 1

            if first_value == second_value:
                matched += 1

        # Use the total configured metadata fields rather
        # than only the available fields.
        #
        # One matching field must not receive the entire
        # metadata contribution.

        score = matched / len(self.METADATA_FIELDS)

        return score, compared, matched

    # --------------------------------------------------------
    # Semantic Score Validation
    # --------------------------------------------------------

    @staticmethod
    def _validate_semantic_score(
        semantic_score: float,
    ) -> float:

        if isinstance(semantic_score, bool) or not isinstance(
            semantic_score,
            (int, float),
        ):
            raise ValueError("Semantic similarity must be numeric.")

        if not math.isfinite(semantic_score):
            raise ValueError("Semantic similarity must be finite.")

        if not -1.0 <= semantic_score <= 1.0:
            raise ValueError("Semantic similarity must be between -1 and 1.")

        return float(semantic_score)

    # --------------------------------------------------------
    # Combined Similarity Calculation
    # --------------------------------------------------------

    def calculate(
        self,
        first: dict,
        second: dict,
        semantic_score: float,
    ) -> HybridSimilarityResult:

        semantic_score = self._validate_semantic_score(semantic_score)

        lexical_score, lexical_available = self._calculate_lexical_similarity(
            first,
            second,
        )

        resolution_score, resolution_available = self._calculate_resolution_similarity(
            first,
            second,
        )

        (
            metadata_score,
            metadata_fields_compared,
            metadata_fields_matched,
        ) = self._calculate_metadata_similarity(
            first,
            second,
        )

        semantic_candidate = semantic_score >= self._semantic_config.candidate_threshold

        strong_semantic_similarity = (
            semantic_score >= self._semantic_config.strong_similarity_threshold
        )

        # Negative cosine similarity must not contribute
        # positive evidence.

        normalized_semantic_score = max(
            0.0,
            semantic_score,
        )

        config = self._hybrid_config

        hybrid_score = (
            normalized_semantic_score * config.semantic_weight
            + lexical_score * config.lexical_weight
            + resolution_score * config.resolution_weight
            + metadata_score * config.metadata_weight
        )

        hybrid_score = max(
            0.0,
            min(1.0, hybrid_score),
        )

        supporting_text_evidence = (
            lexical_available and lexical_score > 0 and config.lexical_weight > 0
        ) or (
            resolution_available
            and resolution_score > 0
            and config.resolution_weight > 0
        )

        # This is a preliminary decision.
        # Conflicting evidence validation will be
        # implemented separately.

        qualifies = (
            semantic_candidate
            and supporting_text_evidence
            and hybrid_score >= config.similarity_threshold
        )

        return HybridSimilarityResult(
            semantic_score=semantic_score,
            lexical_score=lexical_score,
            resolution_score=resolution_score,
            metadata_score=metadata_score,
            hybrid_score=hybrid_score,
            semantic_candidate=semantic_candidate,
            strong_semantic_similarity=strong_semantic_similarity,
            lexical_available=lexical_available,
            resolution_available=resolution_available,
            metadata_fields_compared=metadata_fields_compared,
            metadata_fields_matched=metadata_fields_matched,
            qualifies=qualifies,
        )
