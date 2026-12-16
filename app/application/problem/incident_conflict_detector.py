"""
Incident Conflict Detector

Purpose:
- Identify conflicting historical incident evidence.
- Compare ServiceNow metadata differences.
- Evaluate divergent resolution notes.
- Calculate an explainable conflict score.
- Prevent potentially unrelated incidents from
  entering the same recurring incident cluster.

Conflict scores represent heuristic warning signals,
not confirmed differences in root cause.

This component does not call external AI providers
or modify ServiceNow records.
"""

from dataclasses import dataclass

from app.application.problem.pattern_detector import IncidentPatternDetector

# ============================================================
# Conflict Evidence
# ============================================================


@dataclass(frozen=True)
class ConflictEvidence:
    """Individual conflicting evidence signal."""

    field: str
    reason: str
    weight: float


# ============================================================
# Conflict Detection Result
# ============================================================


@dataclass(frozen=True)
class IncidentConflictResult:
    """Explainable incident conflict detection result."""

    conflict_score: float

    conflicts: tuple[ConflictEvidence, ...]

    metadata_fields_compared: int

    resolution_compared: bool
    resolution_similarity: float | None

    has_blocking_conflict: bool


# ============================================================
# Incident Conflict Detector
# ============================================================


class IncidentConflictDetector:
    """Evaluate potentially conflicting incident evidence."""

    METADATA_CONFLICT_WEIGHTS = {
        "category": 0.25,
        "subcategory": 0.15,
        "cmdb_ci": 0.15,
        "business_service": 0.15,
        "assignment_group": 0.05,
    }

    RESOLUTION_CONFLICT_WEIGHT = 0.25

    def __init__(
        self,
        conflict_threshold: float = 0.50,
        minimum_resolution_similarity: float = 0.15,
        minimum_resolution_tokens: int = 4,
    ) -> None:

        if not 0 < conflict_threshold <= 1:
            raise ValueError("Conflict threshold must be between 0 and 1.")

        if not 0 < minimum_resolution_similarity <= 1:
            raise ValueError(
                "Minimum resolution similarity must be " "between 0 and 1."
            )

        if (
            isinstance(minimum_resolution_tokens, bool)
            or not isinstance(minimum_resolution_tokens, int)
            or minimum_resolution_tokens < 1
        ):
            raise ValueError("Minimum resolution tokens must be " "a positive integer.")

        self._conflict_threshold = conflict_threshold

        self._minimum_resolution_similarity = minimum_resolution_similarity

        self._minimum_resolution_tokens = minimum_resolution_tokens

    # --------------------------------------------------------
    # Text Handling
    # --------------------------------------------------------

    @staticmethod
    def _get_text(value: object) -> str:

        if not isinstance(value, str):
            return ""

        return value.strip()

    # --------------------------------------------------------
    # Metadata Conflict Detection
    # --------------------------------------------------------

    def _detect_metadata_conflicts(
        self,
        first: dict,
        second: dict,
    ) -> tuple[list[ConflictEvidence], int]:

        conflicts: list[ConflictEvidence] = []

        compared = 0

        for field, weight in self.METADATA_CONFLICT_WEIGHTS.items():

            first_value = IncidentPatternDetector._get_reference_value(first.get(field))

            second_value = IncidentPatternDetector._get_reference_value(
                second.get(field)
            )

            # Missing metadata is not conflicting evidence.

            if first_value is None or second_value is None:
                continue

            compared += 1

            if first_value != second_value:

                conflicts.append(
                    ConflictEvidence(
                        field=field,
                        reason=(f"Incidents have different " f"{field} values."),
                        weight=weight,
                    )
                )

        return conflicts, compared

    # --------------------------------------------------------
    # Resolution Conflict Detection
    # --------------------------------------------------------

    def _detect_resolution_conflict(
        self,
        first: dict,
        second: dict,
    ) -> tuple[ConflictEvidence | None, float | None]:

        first_notes = self._get_text(first.get("close_notes"))

        second_notes = self._get_text(second.get("close_notes"))

        first_tokens = IncidentPatternDetector._tokenize(first_notes)

        second_tokens = IncidentPatternDetector._tokenize(second_notes)

        # Missing or extremely short resolution notes
        # do not provide sufficient conflict evidence.

        if len(first_tokens) < self._minimum_resolution_tokens:
            return None, None

        if len(second_tokens) < self._minimum_resolution_tokens:
            return None, None

        similarity = IncidentPatternDetector._text_similarity(
            first_notes,
            second_notes,
        )

        if similarity < self._minimum_resolution_similarity:

            return (
                ConflictEvidence(
                    field="close_notes",
                    reason=(
                        "Resolution notes have low lexical "
                        "similarity and may describe "
                        "different fixes."
                    ),
                    weight=self.RESOLUTION_CONFLICT_WEIGHT,
                ),
                similarity,
            )

        return None, similarity

    # --------------------------------------------------------
    # Combined Conflict Detection
    # --------------------------------------------------------

    def detect(
        self,
        first: dict,
        second: dict,
    ) -> IncidentConflictResult:

        conflicts, metadata_fields_compared = self._detect_metadata_conflicts(
            first,
            second,
        )

        resolution_conflict, resolution_similarity = self._detect_resolution_conflict(
            first,
            second,
        )

        if resolution_conflict is not None:

            conflicts.append(resolution_conflict)

        conflict_score = round(
            sum(conflict.weight for conflict in conflicts),
            10,
        )

        conflict_score = max(
            0.0,
            min(1.0, conflict_score),
        )

        has_blocking_conflict = conflict_score >= self._conflict_threshold

        return IncidentConflictResult(
            conflict_score=conflict_score,
            conflicts=tuple(conflicts),
            metadata_fields_compared=(metadata_fields_compared),
            resolution_compared=(resolution_similarity is not None),
            resolution_similarity=(resolution_similarity),
            has_blocking_conflict=(has_blocking_conflict),
        )
