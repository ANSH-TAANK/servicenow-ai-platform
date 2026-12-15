"""
Incident Pattern Detector

Purpose:
- Identify related historical incidents.
- Compare textual and ServiceNow metadata evidence.
- Calculate weighted incident similarity.
- Build recurring incident clusters.
- Enforce minimum supporting incident thresholds.

This component is deterministic and does not call
external AI providers or modify ServiceNow records.
"""

import re

from app.core.logging import get_logger

logger = get_logger(__name__)


class IncidentPatternDetector:
    """Detect recurring patterns in historical incidents."""

    # --------------------------------------------------------
    # Detection Configuration
    # --------------------------------------------------------

    TEXT_WEIGHTS = {
        "short_description": 0.25,
        "description": 0.30,
        "close_notes": 0.20,
    }

    METADATA_WEIGHTS = {
        "category": 0.05,
        "subcategory": 0.05,
        "cmdb_ci": 0.05,
        "business_service": 0.05,
        "assignment_group": 0.05,
    }

    STOP_WORDS = frozenset(
        {
            "a",
            "an",
            "the",
            "is",
            "are",
            "was",
            "were",
            "be",
            "been",
            "being",
            "to",
            "of",
            "in",
            "on",
            "at",
            "for",
            "and",
            "or",
            "with",
            "from",
            "by",
            "this",
            "that",
            "it",
            "has",
            "have",
            "had",
            "i",
            "we",
            "our",
            "my",
            "please",
        }
    )

    def __init__(
        self,
        similarity_threshold: float = 0.65,
        minimum_text_similarity: float = 0.40,
    ) -> None:

        if not 0 < similarity_threshold <= 1:
            raise ValueError("Similarity threshold must be between 0 and 1.")

        if not 0 < minimum_text_similarity <= 1:
            raise ValueError("Minimum text similarity must be between 0 and 1.")

        self._similarity_threshold = similarity_threshold
        self._minimum_text_similarity = minimum_text_similarity

    # --------------------------------------------------------
    # Text Normalization
    # --------------------------------------------------------

    @staticmethod
    def _normalize_text(value: str | None) -> str:
        """Normalize incident text."""

        if not value:
            return ""

        value = value.lower().strip()
        value = re.sub(r"[^a-z0-9\s]", " ", value)
        value = re.sub(r"\s+", " ", value)

        return value.strip()

    @classmethod
    def _tokenize(cls, value: str | None) -> set[str]:
        """Extract meaningful unique words."""

        normalized = cls._normalize_text(value)

        return {token for token in normalized.split() if token not in cls.STOP_WORDS}

    # --------------------------------------------------------
    # Text Similarity
    # --------------------------------------------------------

    @classmethod
    def _text_similarity(
        cls,
        first: str | None,
        second: str | None,
    ) -> float:
        """Calculate Jaccard similarity between two texts."""

        first_tokens = cls._tokenize(first)
        second_tokens = cls._tokenize(second)

        if not first_tokens or not second_tokens:
            return 0.0

        intersection = first_tokens & second_tokens
        union = first_tokens | second_tokens

        return len(intersection) / len(union)

    # --------------------------------------------------------
    # ServiceNow Reference Handling
    # --------------------------------------------------------

    @staticmethod
    def _get_reference_value(value: object) -> str | None:
        """Extract a normalized ServiceNow reference value."""

        if isinstance(value, dict):
            value = value.get("value")

        if value is None:
            return None

        return str(value).strip().lower() or None

    # --------------------------------------------------------
    # Metadata Similarity
    # --------------------------------------------------------

    @classmethod
    def _metadata_similarity(
        cls,
        first: object,
        second: object,
    ) -> float:
        """Compare two ServiceNow metadata values."""

        first_value = cls._get_reference_value(first)
        second_value = cls._get_reference_value(second)

        if first_value is None or second_value is None:
            return 0.0

        return 1.0 if first_value == second_value else 0.0

    # --------------------------------------------------------
    # Weighted Incident Similarity
    # --------------------------------------------------------

    def _calculate_similarity(
        self,
        first: dict,
        second: dict,
    ) -> float:
        """Calculate combined text and metadata similarity."""

        text_score = 0.0
        text_weight = 0.0

        metadata_score = 0.0
        metadata_weight = 0.0

        # Compare textual evidence.
        for field, weight in self.TEXT_WEIGHTS.items():

            first_value = first.get(field)
            second_value = second.get(field)

            if not self._tokenize(first_value):
                continue

            if not self._tokenize(second_value):
                continue

            similarity = self._text_similarity(
                first_value,
                second_value,
            )

            text_score += similarity * weight
            text_weight += weight

        # Metadata alone must never create a match.
        if text_weight == 0:
            return 0.0

        normalized_text_score = text_score / text_weight

        if normalized_text_score < self._minimum_text_similarity:
            return 0.0

        # Compare ServiceNow metadata evidence.
        for field, weight in self.METADATA_WEIGHTS.items():

            first_value = first.get(field)
            second_value = second.get(field)

            if self._get_reference_value(first_value) is None:
                continue

            if self._get_reference_value(second_value) is None:
                continue

            similarity = self._metadata_similarity(
                first_value,
                second_value,
            )

            metadata_score += similarity * weight
            metadata_weight += weight

        # Normalize using available evidence while keeping
        # metadata contribution capped at 25%.
        if metadata_weight == 0:
            return normalized_text_score

        normalized_metadata_score = metadata_score / metadata_weight

        return normalized_text_score * 0.75 + normalized_metadata_score * 0.25

    # --------------------------------------------------------
    # Incident Pattern Detection
    # --------------------------------------------------------

    def detect_patterns(
        self,
        incidents: list[dict],
        minimum_incidents: int = 5,
    ) -> list[list[dict]]:
        """Identify clusters of sufficiently related incidents."""

        if minimum_incidents < 5:
            raise ValueError("Minimum incident threshold cannot be below 5.")

        # Deduplicate supporting incidents by sys_id.
        unique_incidents: dict[str, dict] = {}

        for incident in incidents:

            sys_id = self._get_reference_value(incident.get("sys_id"))

            if not sys_id:
                continue

            if not self._normalize_text(incident.get("short_description")):
                continue

            unique_incidents[sys_id] = incident

        # Stable processing order for repeatable results.
        ordered_incidents = [
            unique_incidents[sys_id] for sys_id in sorted(unique_incidents)
        ]

        clusters: list[list[dict]] = []

        for incident in ordered_incidents:

            best_cluster: list[dict] | None = None
            best_score = -1.0

            for cluster in clusters:

                similarities = [
                    self._calculate_similarity(
                        incident,
                        member,
                    )
                    for member in cluster
                ]

                # Every member must satisfy the threshold.
                # This prevents weak similarity chaining.
                if min(similarities) < self._similarity_threshold:
                    continue

                average_score = sum(similarities) / len(similarities)

                if average_score > best_score:
                    best_score = average_score
                    best_cluster = cluster

            if best_cluster is None:
                clusters.append([incident])

            else:
                best_cluster.append(incident)

        # Retain only qualifying recurring incident clusters.
        recurring_patterns = [
            cluster for cluster in clusters if len(cluster) >= minimum_incidents
        ]

        logger.info(
            "Pattern detection completed. "
            "Incidents: %s, Clusters: %s, Recurring patterns: %s",
            len(ordered_incidents),
            len(clusters),
            len(recurring_patterns),
        )

        return recurring_patterns
