"""
Advanced Problem Duplicate Detector

Purpose:
- Detect potential duplicate ServiceNow Problems.
- Compare symptoms, root causes and infrastructure.
- Optionally compare symptoms and causes using semantic embeddings.
- Preserve deterministic safeguards when semantic evidence is unavailable.
- Evaluate existing incident-to-Problem associations.
- Consider native Problem lifecycle states.
- Provide explainable duplicate detection decisions.

This module DOES NOT:
- Create or update ServiceNow records.
- Perform Root Cause Analysis.
- Authorize automatic Problem creation.
"""

from __future__ import annotations

import logging
import re
from math import isfinite
from dataclasses import dataclass, field, replace
from enum import Enum
from html.parser import HTMLParser
from typing import TYPE_CHECKING

from app.application.problem.duplicate_review import (
    DuplicateReviewEvidence,
    DuplicateReviewMatch,
    build_existing_problems_fingerprint,
)
from app.application.problem.duplicate_relevance import (
    DuplicateRelevanceProvider,
    parse_relevance_response,
    validate_relevance_inputs,
)
from app.application.problem.semantic_similarity import cosine_similarity
from app.domain.problem.entities import Problem, RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, ProblemState, RCAStatus
from app.exceptions.ai import AIProviderUnavailableError

if TYPE_CHECKING:
    from app.application.problem.embedding_orchestrator import EmbeddingOrchestrator

logger = logging.getLogger(__name__)

# ============================================================
# Duplicate Detection Decision
# ============================================================


class DuplicateDecision(str, Enum):
    """Possible outcomes of duplicate Problem detection."""

    DUPLICATE = "duplicate"
    DISTINCT = "distinct"
    REQUIRES_REVIEW = "requires_review"


# ============================================================
# Duplicate Detection Result
# ============================================================


@dataclass
class DuplicateDetectionResult:
    """Structured result of Problem duplicate detection."""

    decision: DuplicateDecision

    matched_problem_sys_id: str | None = None
    matched_problem_number: str | None = None
    matched_problem_state: str | None = None

    symptom_similarity: float | None = None
    causal_similarity: float | None = None

    reasons: list[str] = field(default_factory=list)

    # Existing similarity fields remain lexical (Jaccard) scores.
    # Semantic scores are separate cosine similarities, in [-1, 1].
    symptom_semantic_similarity: float | None = None
    causal_semantic_similarity: float | None = None
    embedding_provider: str | None = None
    embedding_model: str | None = None
    semantic_status: str = "not_attempted"
    semantic_review_count: int = 0
    relevance_cleared_count: int = 0
    relevance_assessed: bool = False
    duplicate_review: DuplicateReviewEvidence | None = None


# ============================================================
# Infrastructure Comparison Result
# ============================================================


@dataclass
class _InfrastructureComparison:
    """Structured infrastructure and classification evidence."""

    configuration_item_match: bool = False
    configuration_item_conflict: bool = False
    business_service_match: bool = False
    business_service_conflict: bool = False
    category_match: bool = False
    category_conflict: bool = False

    @property
    def has_infrastructure_match(self) -> bool:
        """Check whether at least one infrastructure field matches."""
        return self.configuration_item_match or self.business_service_match

    @property
    def has_infrastructure_conflict(self) -> bool:
        """Check whether any infrastructure field conflicts."""
        return self.configuration_item_conflict or self.business_service_conflict

    @property
    def has_classification_match(self) -> bool:
        """Check whether the Problem classification matches."""
        return self.category_match

    @property
    def has_classification_conflict(self) -> bool:
        """Check whether the Problem classification conflicts."""
        return self.category_conflict

    @property
    def has_infrastructure_evidence(self) -> bool:
        """Check whether comparable infrastructure evidence exists."""
        return self.has_infrastructure_match or self.has_infrastructure_conflict


# ============================================================
# Deterministic Comparison Evidence
# ============================================================


@dataclass
class _DeterministicComparison:
    """Structured evidence for comparing two Problems."""

    infrastructure: _InfrastructureComparison

    symptom_exact_match: bool = False
    causal_exact_match: bool = False

    symptom_lexical_similarity: float | None = None
    causal_lexical_similarity: float | None = None

    candidate_has_causal_evidence: bool = False
    existing_has_causal_evidence: bool = False

    linked_incident_count: int = 0

    problem_state: ProblemState | None = None

    @property
    def has_comparable_causal_evidence(self) -> bool:
        """Check whether both Problems contain causal text."""

        return self.candidate_has_causal_evidence and self.existing_has_causal_evidence

    @property
    def has_existing_association(self) -> bool:
        """Check whether supporting incidents reference this Problem."""

        return self.linked_incident_count > 0


# ============================================================
# HTML Text Extraction
# ============================================================


class _HTMLTextExtractor(HTMLParser):
    """Extract visible text from ServiceNow rich-text fields."""

    _BLOCK_TAGS = {
        "p",
        "div",
        "br",
        "li",
        "ul",
        "ol",
        "tr",
        "td",
        "th",
        "section",
        "h1",
        "h2",
        "h3",
        "h4",
        "h5",
        "h6",
    }

    _IGNORED_TAGS = {"script", "style"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)

        self._parts: list[str] = []
        self._ignored_depth = 0

    def handle_starttag(
        self,
        tag: str,
        attrs: list,
    ) -> None:

        if tag in self._IGNORED_TAGS:
            self._ignored_depth += 1
            return

        if not self._ignored_depth and tag in self._BLOCK_TAGS:
            self._parts.append(" ")

    def handle_endtag(self, tag: str) -> None:

        if tag in self._IGNORED_TAGS:
            self._ignored_depth = max(
                0,
                self._ignored_depth - 1,
            )
            return

        if not self._ignored_depth and tag in self._BLOCK_TAGS:
            self._parts.append(" ")

    def handle_data(self, data: str) -> None:

        if not self._ignored_depth:
            self._parts.append(data)

    def get_text(self) -> str:
        """Return extracted text."""

        return "".join(self._parts)


# ============================================================
# Problem Duplicate Detector
# ============================================================


class ProblemDuplicateDetector:
    """Evaluate potential duplicate ServiceNow Problems."""

    # ========================================================
    # Optional Semantic Comparison Configuration
    # ========================================================

    # Provisional review thresholds, NOT duplicate acceptance thresholds.
    # Keep these independent of incident-clustering configuration.
    # Each tuple contains (symptom threshold, causal threshold).
    _SEMANTIC_REVIEW_THRESHOLDS = {
        ("ollama", "nomic-embed-text"): (0.55, 0.60),
        ("ollama", "nomic-embed-text:latest"): (0.55, 0.60),
        ("gemini", "gemini-embedding-001"): (0.85, 0.90),
        ("gemini", "models/gemini-embedding-001"): (0.85, 0.90),
    }

    def __init__(
        self,
        embedding_orchestrator: EmbeddingOrchestrator | None = None,
        *,
        relevance_provider: DuplicateRelevanceProvider | None = None,
    ) -> None:
        """Enable optional semantic evidence and bounded relevance review."""

        self._embedding_orchestrator = embedding_orchestrator
        self._relevance_provider = relevance_provider

    # ========================================================
    # Problem Lifecycle Configuration
    # ========================================================

    _ACTIVE_STATES = frozenset(
        {
            ProblemState.NEW,
            ProblemState.ASSESS,
            ProblemState.ROOT_CAUSE_ANALYSIS,
            ProblemState.FIX_IN_PROGRESS,
        }
    )

    _TERMINAL_STATES = frozenset(
        {
            ProblemState.RESOLVED,
            ProblemState.CLOSED,
        }
    )

    # ========================================================
    # Deterministic Comparison Configuration
    # ========================================================

    _GENERIC_CAUSAL_TEXTS = frozenset(
        {
            "unknown",
            "unknown root cause",
            "root cause unknown",
            "root cause",
            "identified root cause",
            "not identified",
            "not available",
            "not applicable",
            "none",
            "null",
            "n a",
            "tbd",
            "pending",
            "under investigation",
            "investigation ongoing",
            "intermittent issue",
            "intermittent problem",
            "insufficient evidence",
            "unable to determine",
            "no root cause identified",
            "root cause not identified",
        }
    )

    # ========================================================
    # Text Normalization
    # ========================================================

    @staticmethod
    def _clean_text(value: object) -> str:
        """
        Convert ServiceNow rich-text content into plain text.

        Preserve capitalization and punctuation for semantic
        similarity comparisons.
        """

        if not isinstance(value, str) or not value.strip():
            return ""

        parser = _HTMLTextExtractor()

        parser.feed(value)
        parser.close()

        text = parser.get_text()

        return " ".join(text.split())

    @classmethod
    def _normalize_text(cls, value: object) -> str:
        """
        Normalize text for deterministic equality comparisons.

        Remove punctuation, normalize case and collapse
        unnecessary whitespace.
        """

        text = cls._clean_text(value).casefold()

        text = re.sub(r"[^\w\s]", " ", text)
        text = re.sub(r"_+", " ", text)

        return " ".join(text.split())

    # ========================================================
    # ServiceNow Reference Normalization
    # ========================================================

    @staticmethod
    def _get_reference_value(value: object) -> str | None:
        """
        Extract and normalize a ServiceNow reference value.

        Supported formats:
        - Direct string value.
        - Dictionary containing a value field.

        Missing or invalid references return None.
        """

        if isinstance(value, dict):
            value = value.get("value")

        if not isinstance(value, str):
            return None

        normalized = value.strip().lower()

        return normalized or None

    @classmethod
    def _references_match(
        cls,
        first: object,
        second: object,
    ) -> bool:
        """
        Determine whether two available references match.

        Missing references are not considered matching evidence.
        """

        first_value = cls._get_reference_value(first)
        second_value = cls._get_reference_value(second)

        return (
            first_value is not None
            and second_value is not None
            and first_value == second_value
        )

    @classmethod
    def _references_conflict(
        cls,
        first: object,
        second: object,
    ) -> bool:
        """
        Determine whether two available references differ.

        Missing references are not considered conflicting evidence.
        """

        first_value = cls._get_reference_value(first)
        second_value = cls._get_reference_value(second)

        return (
            first_value is not None
            and second_value is not None
            and first_value != second_value
        )

    # ========================================================
    # Problem Lifecycle Evaluation
    # ========================================================

    @classmethod
    def _get_problem_state(
        cls,
        value: object,
    ) -> ProblemState | None:
        """
        Normalize a native ServiceNow Problem state.

        Supported formats:
        - Direct string state value.
        - Dictionary containing a value field.
        - Existing ProblemState enum member.

        Missing or unknown states return None.
        """

        normalized = cls._get_reference_value(value)

        if normalized is None:
            return None

        try:
            return ProblemState(normalized)

        except ValueError:
            return None

    @classmethod
    def _is_active_problem(
        cls,
        value: object,
    ) -> bool:
        """Determine whether a Problem is in an active state."""

        state = cls._get_problem_state(value)

        return state in cls._ACTIVE_STATES

    @classmethod
    def _is_terminal_problem(
        cls,
        value: object,
    ) -> bool:
        """Determine whether a Problem is resolved or closed."""

        state = cls._get_problem_state(value)

        return state in cls._TERMINAL_STATES

    @classmethod
    def _is_unknown_problem_state(
        cls,
        value: object,
    ) -> bool:
        """Determine whether a Problem state is unrecognized."""

        return cls._get_problem_state(value) is None

    # ========================================================
    # Existing Incident-to-Problem Associations
    # ========================================================

    @classmethod
    def _get_linked_problem_ids(
        cls,
        supporting_incidents: list[dict],
    ) -> set[str]:
        """
        Retrieve unique native Problem references from
        supporting incidents.
        """

        linked_problem_ids: set[str] = set()

        for incident in supporting_incidents:

            problem_id = cls._get_reference_value(incident.get("problem_id"))

            if problem_id is not None:
                linked_problem_ids.add(problem_id)

        return linked_problem_ids

    @classmethod
    def _get_problem_association_counts(
        cls,
        supporting_incidents: list[dict],
    ) -> dict[str, int]:
        """
        Count unique supporting incidents associated with
        each native ServiceNow Problem.

        Duplicate incident records must not inflate counts.
        """

        associations: dict[str, set[str]] = {}

        for incident in supporting_incidents:

            incident_id = cls._get_reference_value(incident.get("sys_id"))

            problem_id = cls._get_reference_value(incident.get("problem_id"))

            if incident_id is None or problem_id is None:
                continue

            associations.setdefault(
                problem_id,
                set(),
            ).add(incident_id)

        return {
            problem_id: len(incident_ids)
            for problem_id, incident_ids in associations.items()
        }

    @classmethod
    def _has_multiple_problem_associations(
        cls,
        supporting_incidents: list[dict],
    ) -> bool:
        """
        Determine whether supporting incidents reference
        multiple native ServiceNow Problems.
        """

        linked_problem_ids = cls._get_linked_problem_ids(supporting_incidents)

        return len(linked_problem_ids) > 1

    @classmethod
    def _find_linked_problems(
        cls,
        supporting_incidents: list[dict],
        existing_problems: list[dict],
    ) -> list[dict]:
        """
        Find existing Problem records referenced by
        supporting incidents.
        """

        linked_problem_ids = cls._get_linked_problem_ids(supporting_incidents)

        matched_problems: list[dict] = []

        for problem in existing_problems:

            problem_id = cls._get_reference_value(problem.get("sys_id"))

            if problem_id in linked_problem_ids:
                matched_problems.append(problem)

        return matched_problems

    @classmethod
    def _get_missing_linked_problem_ids(
        cls,
        supporting_incidents: list[dict],
        existing_problems: list[dict],
    ) -> set[str]:
        """
        Identify referenced Problems that are missing from
        the retrieved existing Problem records.

        Missing records must not be interpreted as proof
        that no existing Problem is present.
        """

        linked_problem_ids = cls._get_linked_problem_ids(supporting_incidents)

        available_problem_ids = {
            cls._get_reference_value(problem.get("sys_id"))
            for problem in existing_problems
        }

        return linked_problem_ids - available_problem_ids

    # ========================================================
    # Deterministic Text Comparison
    # ========================================================

    @classmethod
    def _has_meaningful_causal_text(
        cls,
        value: object,
    ) -> bool:
        """
        Check whether causal text contains usable information.

        Reject empty values and known generic placeholders.

        This check does not independently verify that the
        provided explanation is a correct root cause.
        """

        normalized = cls._normalize_text(value)

        if not normalized:
            return False

        if normalized in cls._GENERIC_CAUSAL_TEXTS:
            return False

        return True

    @classmethod
    def _texts_match(
        cls,
        first: object,
        second: object,
    ) -> bool:
        """
        Compare two non-empty normalized text values.

        Missing text is not considered matching evidence.
        """

        first_text = cls._normalize_text(first)
        second_text = cls._normalize_text(second)

        return bool(first_text) and bool(second_text) and first_text == second_text

    @classmethod
    def _tokenize(
        cls,
        value: object,
    ) -> set[str]:
        """Convert normalized text into unique word tokens."""

        return set(cls._normalize_text(value).split())

    @classmethod
    def _lexical_similarity(
        cls,
        first: object,
        second: object,
    ) -> float | None:
        """
        Calculate Jaccard similarity between two texts.

        Returns:
            A score between 0.0 and 1.0 when both texts
            contain usable tokens.

            None when either text is missing.
        """

        first_tokens = cls._tokenize(first)
        second_tokens = cls._tokenize(second)

        if not first_tokens or not second_tokens:
            return None

        intersection = first_tokens & second_tokens
        union = first_tokens | second_tokens

        return len(intersection) / len(union)

    # ========================================================
    # Infrastructure and Classification Comparison
    # ========================================================

    @classmethod
    def _compare_infrastructure(
        cls,
        candidate: Problem,
        existing_problem: dict,
    ) -> _InfrastructureComparison:
        """
        Compare candidate and existing Problem infrastructure.

        Missing values are neither matches nor conflicts.
        Category is classification evidence, not direct infrastructure evidence.
        """

        existing_ci = existing_problem.get("cmdb_ci")
        existing_business_service = existing_problem.get("business_service")
        existing_category = existing_problem.get("category")

        return _InfrastructureComparison(
            configuration_item_match=cls._references_match(
                candidate.configuration_item,
                existing_ci,
            ),
            configuration_item_conflict=cls._references_conflict(
                candidate.configuration_item,
                existing_ci,
            ),
            business_service_match=cls._references_match(
                candidate.business_service,
                existing_business_service,
            ),
            business_service_conflict=cls._references_conflict(
                candidate.business_service,
                existing_business_service,
            ),
            category_match=cls._references_match(
                candidate.category,
                existing_category,
            ),
            category_conflict=cls._references_conflict(
                candidate.category,
                existing_category,
            ),
        )

    # ========================================================
    # Deterministic Evidence Collection
    # ========================================================

    @classmethod
    def _build_deterministic_comparison(
        cls,
        *,
        candidate: Problem,
        analysis: RCAAnalysis,
        existing_problem: dict,
        supporting_incidents: list[dict],
    ) -> _DeterministicComparison:
        """
        Collect deterministic comparison evidence.

        This method collects evidence only. It does not
        independently make a duplicate detection decision.
        """

        candidate_symptom = candidate.short_description

        existing_symptom = existing_problem.get("short_description")

        candidate_cause = analysis.root_cause

        existing_cause = existing_problem.get("cause_notes")

        candidate_has_cause = cls._has_meaningful_causal_text(candidate_cause)

        existing_has_cause = cls._has_meaningful_causal_text(existing_cause)

        comparable_causes = candidate_has_cause and existing_has_cause

        infrastructure = cls._compare_infrastructure(
            candidate,
            existing_problem,
        )

        association_counts = cls._get_problem_association_counts(supporting_incidents)

        existing_problem_id = cls._get_reference_value(existing_problem.get("sys_id"))

        linked_incident_count = (
            association_counts.get(existing_problem_id, 0)
            if existing_problem_id is not None
            else 0
        )

        return _DeterministicComparison(
            infrastructure=infrastructure,
            symptom_exact_match=cls._texts_match(
                candidate_symptom,
                existing_symptom,
            ),
            causal_exact_match=(
                comparable_causes
                and cls._texts_match(
                    candidate_cause,
                    existing_cause,
                )
            ),
            symptom_lexical_similarity=cls._lexical_similarity(
                candidate_symptom,
                existing_symptom,
            ),
            causal_lexical_similarity=(
                cls._lexical_similarity(
                    candidate_cause,
                    existing_cause,
                )
                if comparable_causes
                else None
            ),
            candidate_has_causal_evidence=candidate_has_cause,
            existing_has_causal_evidence=existing_has_cause,
            linked_incident_count=linked_incident_count,
            problem_state=cls._get_problem_state(existing_problem.get("state")),
        )

    # ========================================================
    # Individual Problem Decision Evaluation
    # ========================================================

    @classmethod
    def _build_detection_result(
        cls,
        *,
        decision: DuplicateDecision,
        existing_problem: dict,
        comparison: _DeterministicComparison,
        reasons: list[str],
    ) -> DuplicateDetectionResult:
        """
        Construct an explainable duplicate detection result
        from the collected deterministic evidence.
        """

        return DuplicateDetectionResult(
            decision=decision,
            matched_problem_sys_id=cls._get_reference_value(
                existing_problem.get("sys_id")
            ),
            matched_problem_number=(
                cls._clean_text(existing_problem.get("number")) or None
            ),
            matched_problem_state=(
                comparison.problem_state.value
                if comparison.problem_state is not None
                else None
            ),
            symptom_similarity=(comparison.symptom_lexical_similarity),
            causal_similarity=(comparison.causal_lexical_similarity),
            reasons=list(reasons),
        )

    @classmethod
    def _evaluate_existing_problem(
        cls,
        *,
        candidate: Problem,
        analysis: RCAAnalysis,
        existing_problem: dict,
        supporting_incidents: list[dict],
    ) -> DuplicateDetectionResult:
        """
        Evaluate a candidate against one existing Problem.

        Deterministic evidence is evaluated conservatively.

        This method does not authorize Problem creation,
        update existing Problems or modify incident links.
        """

        comparison = cls._build_deterministic_comparison(
            candidate=candidate,
            analysis=analysis,
            existing_problem=existing_problem,
            supporting_incidents=supporting_incidents,
        )

        infrastructure = comparison.infrastructure

        reasons: list[str] = []

        # ----------------------------------------------------
        # 1. Collect positive evidence
        # ----------------------------------------------------

        if comparison.symptom_exact_match:
            reasons.append("Exact normalized symptom match.")

        if comparison.causal_exact_match:
            reasons.append("Exact normalized causal text match.")

        if infrastructure.configuration_item_match:
            reasons.append("Matching configuration item.")

        if infrastructure.business_service_match:
            reasons.append("Matching business service.")

        if infrastructure.category_match:
            reasons.append("Matching Problem category.")

        if comparison.has_existing_association:
            reasons.append(
                f"{comparison.linked_incident_count} supporting "
                "incidents already reference this Problem."
            )

        # ----------------------------------------------------
        # 2. Determine whether the Problem is relevant
        # ----------------------------------------------------

        relevant = (
            comparison.symptom_exact_match
            or comparison.causal_exact_match
            or comparison.has_existing_association
            or infrastructure.has_infrastructure_match
            or (
                comparison.symptom_lexical_similarity is not None
                and comparison.symptom_lexical_similarity > 0.0
            )
            or (
                comparison.causal_lexical_similarity is not None
                and comparison.causal_lexical_similarity > 0.0
            )
        )

        if not relevant:

            sufficient_comparison = (
                comparison.has_comparable_causal_evidence
                and comparison.symptom_lexical_similarity is not None
                and comparison.causal_lexical_similarity is not None
            )

            if sufficient_comparison:

                reasons.append(
                    "No deterministic symptom, causal, "
                    "infrastructure or association match found."
                )

                return cls._build_detection_result(
                    decision=DuplicateDecision.DISTINCT,
                    existing_problem=existing_problem,
                    comparison=comparison,
                    reasons=reasons,
                )

            reasons.append(
                "Insufficient evidence to establish whether "
                "the Problems are related."
            )

            return cls._build_detection_result(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                existing_problem=existing_problem,
                comparison=comparison,
                reasons=reasons,
            )

        # ----------------------------------------------------
        # 3. Evaluate conflicting evidence
        # ----------------------------------------------------

        if infrastructure.configuration_item_conflict:
            reasons.append("Conflicting configuration items.")

        if infrastructure.business_service_conflict:
            reasons.append("Conflicting business services.")

        if infrastructure.category_conflict:
            reasons.append("Conflicting Problem categories.")

        if (
            infrastructure.has_infrastructure_conflict
            or infrastructure.has_classification_conflict
        ):

            reasons.append(
                "Conflicting evidence prevents automatic " "duplicate classification."
            )

            return cls._build_detection_result(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                existing_problem=existing_problem,
                comparison=comparison,
                reasons=reasons,
            )

        # ----------------------------------------------------
        # 4. Evaluate Problem lifecycle
        # ----------------------------------------------------

        if comparison.problem_state is None:

            reasons.append("Existing Problem has an unknown lifecycle state.")

            return cls._build_detection_result(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                existing_problem=existing_problem,
                comparison=comparison,
                reasons=reasons,
            )

        if comparison.problem_state in cls._TERMINAL_STATES:

            reasons.append(
                "Existing Problem is resolved or closed. "
                "Potential recurrence requires review."
            )

            return cls._build_detection_result(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                existing_problem=existing_problem,
                comparison=comparison,
                reasons=reasons,
            )

        # ----------------------------------------------------
        # 5. Evaluate causal evidence
        # ----------------------------------------------------

        if not comparison.has_comparable_causal_evidence:

            reasons.append(
                "Meaningful causal evidence is missing " "from one or both Problems."
            )

            return cls._build_detection_result(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                existing_problem=existing_problem,
                comparison=comparison,
                reasons=reasons,
            )

        # ----------------------------------------------------
        # 6. Evaluate strong duplicate evidence
        # ----------------------------------------------------

        strong_duplicate = (
            comparison.symptom_exact_match
            and comparison.causal_exact_match
            and infrastructure.configuration_item_match
            and comparison.problem_state in cls._ACTIVE_STATES
            and cls._get_reference_value(existing_problem.get("sys_id")) is not None
            and cls._clean_text(analysis.root_cause).casefold()
            == cls._clean_text(existing_problem.get("cause_notes")).casefold()
        )

        if strong_duplicate:

            reasons.append(
                "Matching symptoms, causal text and "
                "configuration item on an active Problem."
            )

            return cls._build_detection_result(
                decision=DuplicateDecision.DUPLICATE,
                existing_problem=existing_problem,
                comparison=comparison,
                reasons=reasons,
            )

        # ----------------------------------------------------
        # 7. Conservative fallback
        # ----------------------------------------------------

        reasons.append(
            "Related Problem detected, but available evidence "
            "is insufficient to confirm a duplicate."
        )

        return cls._build_detection_result(
            decision=DuplicateDecision.REQUIRES_REVIEW,
            existing_problem=existing_problem,
            comparison=comparison,
            reasons=reasons,
        )

    # ========================================================
    # Existing Association Safeguards
    # ========================================================

    @classmethod
    def _has_invalid_problem_reference(
        cls,
        supporting_incidents: list[dict],
    ) -> bool:
        """
        Detect malformed non-empty Problem references.

        Missing and explicitly empty references are allowed.

        Malformed references must not be silently interpreted
        as evidence that an incident has no Problem association.
        """

        for incident in supporting_incidents:

            reference = incident.get("problem_id")

            if reference is None:
                continue

            if isinstance(reference, dict):

                if "value" not in reference:
                    return True

                reference = reference["value"]

                if reference is None:
                    continue

            if not isinstance(reference, str):
                return True

            if not reference.strip():
                continue

            normalized = cls._get_reference_value(reference)

            if normalized is None:
                return True

            # Native ServiceNow sys_ids contain 32
            # hexadecimal characters.

            if (
                re.fullmatch(
                    r"[0-9a-f]{32}",
                    normalized,
                )
                is None
            ):
                return True

        return False

    @classmethod
    def _evaluate_association_safeguards(
        cls,
        *,
        supporting_incidents: list[dict],
        existing_problems: list[dict],
    ) -> DuplicateDetectionResult | None:
        """
        Evaluate existing incident-to-Problem associations
        before individual duplicate comparisons.

        Returns:
            DuplicateDetectionResult when an association
            requires manual review.

            None when normal duplicate evaluation may continue.

        This method never modifies existing associations.
        """

        # ----------------------------------------------------
        # 1. Reject malformed Problem references
        # ----------------------------------------------------

        if cls._has_invalid_problem_reference(supporting_incidents):

            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                reasons=[
                    "Supporting incidents contain malformed " "Problem references."
                ],
            )

        # ----------------------------------------------------
        # 2. Retrieve existing Problem associations
        # ----------------------------------------------------

        linked_problem_ids = cls._get_linked_problem_ids(supporting_incidents)

        if not linked_problem_ids:
            return None

        # ----------------------------------------------------
        # 3. Detect multiple Problem associations
        # ----------------------------------------------------

        if cls._has_multiple_problem_associations(supporting_incidents):

            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                reasons=[
                    "Supporting incidents reference multiple "
                    "existing ServiceNow Problems.",
                    (
                        f"{len(linked_problem_ids)} unique "
                        "Problem associations detected."
                    ),
                ],
            )

        # ----------------------------------------------------
        # 4. Detect unavailable linked Problems
        # ----------------------------------------------------

        missing_problem_ids = cls._get_missing_linked_problem_ids(
            supporting_incidents,
            existing_problems,
        )

        if missing_problem_ids:

            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                matched_problem_sys_id=next(iter(linked_problem_ids)),
                reasons=[
                    "A referenced Problem is missing from "
                    "the retrieved existing Problem records.",
                    "The existing association cannot be " "safely evaluated.",
                ],
            )

        # ----------------------------------------------------
        # 5. Retrieve the linked Problem
        # ----------------------------------------------------

        linked_problems = cls._find_linked_problems(
            supporting_incidents,
            existing_problems,
        )

        if len(linked_problems) != 1:

            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                matched_problem_sys_id=next(iter(linked_problem_ids)),
                reasons=[
                    "The existing Problem association could "
                    "not be uniquely resolved."
                ],
            )

        linked_problem = linked_problems[0]

        problem_id = cls._get_reference_value(linked_problem.get("sys_id"))

        problem_number = cls._clean_text(linked_problem.get("number")) or None

        problem_state = cls._get_problem_state(linked_problem.get("state"))

        # ----------------------------------------------------
        # 6. Evaluate linked Problem lifecycle
        # ----------------------------------------------------

        if problem_state is None:

            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                matched_problem_sys_id=problem_id,
                matched_problem_number=problem_number,
                reasons=[
                    "Supporting incidents reference a Problem "
                    "with an unknown lifecycle state."
                ],
            )

        if problem_state in cls._TERMINAL_STATES:

            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                matched_problem_sys_id=problem_id,
                matched_problem_number=problem_number,
                matched_problem_state=problem_state.value,
                reasons=[
                    "Supporting incidents reference a " "resolved or closed Problem.",
                    "Potential recurrence requires review.",
                ],
            )

        # ----------------------------------------------------
        # 7. Allow normal evaluation
        # ----------------------------------------------------

        return None

    # ========================================================
    # Final Duplicate Decision Aggregation
    # ========================================================

    @classmethod
    def _validate_candidate_analysis(
        cls,
        candidate: Problem,
        analysis: RCAAnalysis,
    ) -> DuplicateDetectionResult | None:
        """
        Validate minimum candidate and RCA requirements.

        Full RCA evidence validation remains the
        responsibility of the application service.
        """

        if not cls._normalize_text(candidate.short_description):
            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                reasons=["Candidate Problem has no usable " "short description."],
            )

        if analysis.status != RCAStatus.COMPLETED:
            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                reasons=["Root Cause Analysis has not completed."],
            )

        if analysis.outcome != AnalysisOutcome.ROOT_CAUSE_IDENTIFIED:
            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                reasons=["Root Cause Analysis did not identify " "a root cause."],
            )

        if not cls._has_meaningful_causal_text(analysis.root_cause):
            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                reasons=["Candidate Problem has insufficient " "causal information."],
            )

        return None

    @classmethod
    def _aggregate_decisions(
        cls,
        *,
        results: list[DuplicateDetectionResult],
        linked_problem_ids: set[str],
    ) -> DuplicateDetectionResult:
        """
        Aggregate individual Problem comparison decisions.

        Conflicting or ambiguous evidence must not be
        silently ignored.
        """

        duplicates = [
            result
            for result in results
            if result.decision == DuplicateDecision.DUPLICATE
        ]

        review_results = [
            result
            for result in results
            if result.decision == DuplicateDecision.REQUIRES_REVIEW
        ]

        # ----------------------------------------------------
        # 1. Multiple strong duplicate matches
        # ----------------------------------------------------

        if len(duplicates) > 1:

            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                reasons=[
                    "Multiple strong duplicate matches " "were detected.",
                    f"{len(duplicates)} existing Problem "
                    "records require disambiguation.",
                ],
            )

        # ----------------------------------------------------
        # 2. Evaluate a single strong duplicate
        # ----------------------------------------------------

        if len(duplicates) == 1:

            duplicate = duplicates[0]

            if (
                linked_problem_ids
                and duplicate.matched_problem_sys_id not in linked_problem_ids
            ):
                return replace(
                    duplicate,
                    decision=DuplicateDecision.REQUIRES_REVIEW,
                    reasons=[
                        *duplicate.reasons,
                        "The duplicate match conflicts with "
                        "an existing incident-to-Problem "
                        "association.",
                    ],
                )

            if review_results:

                return replace(
                    duplicate,
                    decision=DuplicateDecision.REQUIRES_REVIEW,
                    reasons=[
                        *duplicate.reasons,
                        f"{len(review_results)} additional "
                        "Problem comparisons require review.",
                        "Automatic duplicate classification " "is deferred.",
                    ],
                )

            return duplicate

        # ----------------------------------------------------
        # 3. Evaluate uncertain matches
        # ----------------------------------------------------

        if review_results:

            if len(review_results) == 1:
                return review_results[0]

            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                reasons=[
                    f"{len(review_results)} existing Problem "
                    "comparisons require review.",
                    "No unique duplicate match could " "be established.",
                ],
            )

        # ----------------------------------------------------
        # 4. Protect existing incident associations
        # ----------------------------------------------------

        if linked_problem_ids:

            return DuplicateDetectionResult(
                decision=DuplicateDecision.REQUIRES_REVIEW,
                matched_problem_sys_id=(
                    next(iter(linked_problem_ids))
                    if len(linked_problem_ids) == 1
                    else None
                ),
                reasons=[
                    "Supporting incidents already reference " "an existing Problem.",
                    "No sufficiently supported duplicate "
                    "match could be established.",
                ],
            )

        # ----------------------------------------------------
        # 5. No duplicate detected
        # ----------------------------------------------------

        return DuplicateDetectionResult(
            decision=DuplicateDecision.DISTINCT,
            reasons=[
                "No duplicate detected among the "
                "available existing Problem records.",
                f"{len(results)} existing Problem " "records evaluated.",
            ],
        )

    # ========================================================
    # Semantic Duplicate Evidence
    # ========================================================

    @classmethod
    def _semantic_symptom_text(cls, value: object) -> str:
        """Return visible symptom text, excluding unusable values."""

        return cls._clean_text(value) if cls._normalize_text(value) else ""

    @classmethod
    def _semantic_causal_text(cls, value: object) -> str:
        """Exclude missing and generic causal placeholders from embeddings."""

        return cls._clean_text(value) if cls._has_meaningful_causal_text(value) else ""

    @staticmethod
    def _semantic_unavailable(
        results: list[DuplicateDetectionResult],
        *,
        status: str,
        reason: str,
        provider: str | None = None,
        model: str | None = None,
    ) -> list[DuplicateDetectionResult]:
        """
        Preserve strong deterministic matches and existing review decisions.

        When semantic comparison was requested but could not finish,
        deterministic DISTINCT results require review. An embedding
        outage must not silently increase permission to create Problems.
        """

        return [
            replace(
                result,
                decision=(
                    DuplicateDecision.REQUIRES_REVIEW
                    if result.decision == DuplicateDecision.DISTINCT
                    else result.decision
                ),
                reasons=[*result.reasons, reason],
                embedding_provider=provider,
                embedding_model=model,
                semantic_status=status,
            )
            for result in results
        ]

    def _enrich_with_semantic_evidence(
        self,
        *,
        candidate: Problem,
        analysis: RCAAnalysis,
        existing_problems: list[dict],
        results: list[DuplicateDetectionResult],
    ) -> list[DuplicateDetectionResult]:
        """
        Compute independent symptom and causal cosine scores in one batch.

        A single orchestrator request ensures all vectors come from the
        same provider and model, including after provider fallback.
        Semantic signals may escalate DISTINCT to REQUIRES_REVIEW.
        They never override safeguards or establish a duplicate alone.
        """

        orchestrator = self._embedding_orchestrator

        if orchestrator is None or not existing_problems:
            return results

        if len(results) != len(existing_problems):
            raise ValueError("Problem comparison results are misaligned.")

        candidate_symptom = self._semantic_symptom_text(candidate.short_description)
        candidate_cause = self._semantic_causal_text(analysis.root_cause)

        existing_texts = [
            (
                self._semantic_symptom_text(problem.get("short_description")),
                self._semantic_causal_text(problem.get("cause_notes")),
            )
            for problem in existing_problems
        ]

        # Deduplicate non-empty inputs while preserving their order.
        # Do not embed incident IDs, references or generic placeholders.
        texts = list(
            dict.fromkeys(
                text
                for pair in [(candidate_symptom, candidate_cause), *existing_texts]
                for text in pair
                if text
            )
        )

        try:
            embedding_result = orchestrator.embed(texts)
        except AIProviderUnavailableError:
            return self._semantic_unavailable(
                results,
                status="unavailable",
                reason=(
                    "Semantic provider unavailable. Deterministic evidence "
                    "was retained; an otherwise distinct comparison "
                    "requires review."
                ),
            )

        provider = embedding_result.provider_name
        model = embedding_result.model_name

        thresholds = self._SEMANTIC_REVIEW_THRESHOLDS.get(
            (provider.strip().casefold(), model.strip().casefold())
        )

        if thresholds is None:
            return self._semantic_unavailable(
                results,
                status="unsupported_model",
                provider=provider,
                model=model,
                reason=(
                    "No duplicate-review thresholds are configured for "
                    "the embedding provider and model used."
                ),
            )

        embeddings = embedding_result.embeddings

        if len(embeddings) != len(texts):
            # An internal alignment error must not be hidden as a
            # normal provider outage or a successful comparison.
            raise ValueError(
                "Embedding count does not match duplicate comparison inputs."
            )

        vectors = dict(zip(texts, embeddings))

        def compare(first: str, second: str) -> float | None:
            if not first or not second:
                return None

            return cosine_similarity(vectors[first], vectors[second])

        symptom_threshold, causal_threshold = thresholds

        enriched: list[DuplicateDetectionResult] = []

        for result, (existing_symptom, existing_cause) in zip(results, existing_texts):
            symptom_score = compare(candidate_symptom, existing_symptom)
            causal_score = compare(candidate_cause, existing_cause)

            reasons = list(result.reasons)
            semantic_match = False

            if symptom_score is not None and symptom_score >= symptom_threshold:
                semantic_match = True
                reasons.append(
                    f"Semantic symptom similarity {symptom_score:.4f} "
                    f"meets provisional review threshold {symptom_threshold:.2f}."
                )

            if causal_score is not None and causal_score >= causal_threshold:
                semantic_match = True
                reasons.append(
                    f"Semantic causal similarity {causal_score:.4f} "
                    f"meets provisional review threshold {causal_threshold:.2f}; "
                    "semantic similarity alone does not establish a shared cause."
                )

            escalated = result.decision == DuplicateDecision.DISTINCT and semantic_match

            if escalated:
                reasons.append(
                    "Potential semantic match requires review despite "
                    "the absence of a deterministic match."
                )

            enriched.append(
                replace(
                    result,
                    decision=(
                        DuplicateDecision.REQUIRES_REVIEW
                        if escalated
                        else result.decision
                    ),
                    reasons=reasons,
                    symptom_semantic_similarity=symptom_score,
                    causal_semantic_similarity=causal_score,
                    embedding_provider=provider,
                    embedding_model=model,
                    semantic_status="completed",
                    semantic_review_count=int(escalated),
                )
            )

        return enriched

    # ========================================================
    # Optional Automatic Relevance Review
    # ========================================================

    def _review_is_eligible(
        self,
        *,
        candidate: Problem,
        analysis: RCAAnalysis,
        existing_problem: dict,
        supporting_incidents: list[dict],
        result: DuplicateDetectionResult,
    ) -> bool:
        """Do not reconsider strong matches, safeguards or provider failures."""

        if (
            result.decision is not DuplicateDecision.REQUIRES_REVIEW
            or result.semantic_status != "completed"
            or result.semantic_review_count
        ):
            return False

        thresholds = self._SEMANTIC_REVIEW_THRESHOLDS.get((
            (result.embedding_provider or "").strip().casefold(),
            (result.embedding_model or "").strip().casefold(),
        ))

        if thresholds is None:
            return False

        symptom_threshold, causal_threshold = thresholds
        symptom = result.symptom_semantic_similarity
        cause = result.causal_semantic_similarity

        if symptom is None or not isfinite(symptom) or symptom >= symptom_threshold:
            return False

        if cause is not None and (not isfinite(cause) or cause >= causal_threshold):
            return False

        comparison = self._build_deterministic_comparison(
            candidate=candidate,
            analysis=analysis,
            existing_problem=existing_problem,
            supporting_incidents=supporting_incidents,
        )

        infrastructure = comparison.infrastructure

        if (
            comparison.symptom_exact_match
            or comparison.causal_exact_match
            or comparison.has_existing_association
            or infrastructure.has_infrastructure_match
            or infrastructure.has_infrastructure_conflict
            or infrastructure.has_classification_conflict
            or comparison.problem_state is None
        ):
            return False

        if comparison.has_comparable_causal_evidence and cause is None:
            return False

        return True

    def _review_uncertain_relevance(
        self,
        *,
        candidate: Problem,
        analysis: RCAAnalysis,
        supporting_incidents: list[dict],
        existing_problems: list[dict],
        results: list[DuplicateDetectionResult],
    ) -> list[DuplicateDetectionResult]:
        """Review one bounded batch, retaining original results on any failure."""

        provider = self._relevance_provider

        if provider is None or len(results) != len(existing_problems):
            return results

        if self._get_linked_problem_ids(supporting_incidents) or any(
            result.decision is DuplicateDecision.DUPLICATE for result in results
        ):
            return results

        # Ambiguous record identifiers are not eligible for automated review.
        all_ids = [
            self._get_reference_value(record.get("sys_id"))
            for record in existing_problems
        ]

        if (
            any(value is None or re.fullmatch(r"[0-9a-f]{32}", value) is None
                for value in all_ids)
            or len(set(all_ids)) != len(all_ids)
        ):
            return results

        candidate_text = {
            "short_description": self._clean_text(candidate.short_description),
            "description": self._clean_text(candidate.description),
            "root_cause": self._clean_text(analysis.root_cause),
            "cause_notes": self._clean_text(analysis.cause_notes),
        }

        eligible: list[dict[str, str]] = []
        indices: dict[str, int] = {}

        for index, (problem, result) in enumerate(zip(existing_problems, results)):

            if not self._review_is_eligible(
                candidate=candidate,
                analysis=analysis,
                existing_problem=problem,
                supporting_incidents=supporting_incidents,
                result=result,
            ):
                continue

            problem_id = self._get_reference_value(problem.get("sys_id"))

            if problem_id is None or result.matched_problem_sys_id != problem_id:
                return results

            eligible.append({
                "problem_sys_id": problem_id,
                "short_description": self._clean_text(problem.get("short_description")),
                "description": self._clean_text(problem.get("description")),
                "cause_notes": self._clean_text(problem.get("cause_notes")),
            })
            indices[problem_id] = index

        if not eligible:
            return results

        try:

            validate_relevance_inputs(
                candidate=candidate_text,
                existing_problems=eligible,
            )

            response_text = provider.review(
                candidate=dict(candidate_text),
                existing_problems=[dict(record) for record in eligible],
            )

            unrelated = parse_relevance_response(
                response_text=response_text,
                candidate=candidate_text,
                existing_problems=eligible,
            )

        except Exception as exc:

            logger.warning(
                "Duplicate relevance review did not complete (%s). "
                "Original screening decisions retained.",
                type(exc).__name__,
            )

            return results

        updated = list(results)

        # The entire response was validated, including uncertain items.
        # Never mark a comparison assessed after a failed/partial response.
        for index in indices.values():
            updated[index] = replace(updated[index], relevance_assessed=True)

        for problem_id in unrelated:

            index = indices[problem_id]
            result = updated[index]

            updated[index] = replace(
                result,
                decision=DuplicateDecision.DISTINCT,
                relevance_cleared_count=1,
                reasons=[
                    *result.reasons,
                    "Bounded relevance review found documented separation; "
                    "evidence quotations validated. Final human approval is required.",
                ],
            )

        logger.info(
            "Duplicate relevance review completed. Eligible: %s, "
            "cleared: %s, uncertain: %s.",
            len(eligible),
            len(unrelated),
            len(eligible) - len(unrelated),
        )

        return updated

    def _attach_residual_duplicate_review(
        self,
        final_result: DuplicateDetectionResult,
        comparisons: list[DuplicateDetectionResult],
        existing_problems: list[dict],
        linked_problem_ids: set[str],
    ) -> DuplicateDetectionResult:
        if (
            final_result.decision is not DuplicateDecision.REQUIRES_REVIEW
            or linked_problem_ids
            or len(comparisons) != len(existing_problems)
            or any(item.decision is DuplicateDecision.DUPLICATE for item in comparisons)
        ):
            return final_result

        unresolved = [
            (problem, result)
            for problem, result in zip(existing_problems, comparisons)
            if result.decision is DuplicateDecision.REQUIRES_REVIEW
        ]
        if not unresolved or any(
            not result.relevance_assessed
            or result.semantic_status != "completed"
            for _, result in unresolved
        ):
            return final_result

        try:
            matches: list[DuplicateReviewMatch] = []
            for problem, result in unresolved:
                problem_id = self._get_reference_value(problem.get("sys_id"))
                if problem_id is None or problem_id != result.matched_problem_sys_id:
                    raise ValueError("Invalid residual comparison identity.")
                state = result.matched_problem_state
                if state is None:
                    raise ValueError("Unknown residual comparison state.")
                matches.append(
                    DuplicateReviewMatch(
                        problem_sys_id=problem_id,
                        number=self._clean_text(problem.get("number")),
                        state=state,
                        short_description=self._clean_text(problem.get("short_description")),
                        description=self._clean_text(problem.get("description")),
                        cause_notes=self._clean_text(problem.get("cause_notes")),
                        reasons=tuple(result.reasons),
                    )
                )
            dossier = DuplicateReviewEvidence(
                existing_problems_fingerprint=build_existing_problems_fingerprint(
                    existing_problems
                ),
                comparisons=tuple(sorted(matches, key=lambda item: item.problem_sys_id)),
            )
        except (TypeError, ValueError):
            logger.warning("Residual duplicate review evidence could not be validated.")
            return final_result

        return replace(
            final_result,
            duplicate_review=dossier,
            reasons=[
                *final_result.reasons,
                "Remaining low-relevance comparisons are eligible for explicit "
                "review in the existing candidate approval workflow.",
            ],
        )

    @staticmethod
    def _attach_semantic_summary(
        final_result: DuplicateDetectionResult,
        comparisons: list[DuplicateDetectionResult],
    ) -> DuplicateDetectionResult:
        """
        Preserve batch provenance even when no single Problem is selected.

        Do not present an arbitrary Problem's similarity as the score for
        a multi-match or no-match aggregate result.
        """

        if not comparisons or comparisons[0].semantic_status == "not_attempted":
            return final_result

        first = comparisons[0]
        review_count = sum(result.semantic_review_count for result in comparisons)
        cleared_count = sum(result.relevance_cleared_count for result in comparisons)
        reasons = list(final_result.reasons)

        if cleared_count:
            reasons.append(
                f"Bounded AI relevance screening cleared {cleared_count} "
                "low-relevance comparison(s); final human approval is required."
            )

        if first.semantic_status == "completed":
            reasons.append(
                f"Semantic comparison completed for {len(comparisons)} "
                "existing Problem records using provisional review thresholds."
            )

            if review_count:
                reasons.append(
                    f"{review_count} otherwise distinct comparison(s) "
                    "were escalated to review by semantic evidence."
                )
        else:
            reasons.append(
                "Semantic comparison did not complete "
                f"({first.semantic_status}); deterministic safeguards were retained."
            )

        return replace(
            final_result,
            embedding_provider=first.embedding_provider,
            embedding_model=first.embedding_model,
            semantic_status=first.semantic_status,
            semantic_review_count=review_count,
            relevance_cleared_count=cleared_count,
            reasons=reasons,
        )

    # ========================================================
    # Public Duplicate Detection Interface
    # ========================================================

    def detect_duplicate(
        self,
        *,
        candidate: Problem,
        analysis: RCAAnalysis,
        supporting_incidents: list[dict],
        existing_problems: list[dict],
    ) -> DuplicateDetectionResult:
        """
        Evaluate a candidate Problem against all available
        existing native ServiceNow Problems.

        Evaluation sequence:
        1. Validate candidate and RCA outcome.
        2. Evaluate existing association safeguards.
        3. Compare individual existing Problems deterministically.
        4. Optionally enrich comparisons with semantic evidence.
        5. Optionally review low-relevance uncertain comparisons.
        6. Aggregate decisions without bypassing safeguards.

        This method does not authorize Problem creation
        or modify ServiceNow records.
        """

        validation_result = self._validate_candidate_analysis(
            candidate,
            analysis,
        )

        if validation_result is not None:
            return validation_result

        safeguard_result = self._evaluate_association_safeguards(
            supporting_incidents=supporting_incidents,
            existing_problems=existing_problems,
        )

        if safeguard_result is not None:
            return safeguard_result

        linked_problem_ids = self._get_linked_problem_ids(supporting_incidents)

        results: list[DuplicateDetectionResult] = []

        for existing_problem in existing_problems:

            result = self._evaluate_existing_problem(
                candidate=candidate,
                analysis=analysis,
                existing_problem=existing_problem,
                supporting_incidents=supporting_incidents,
            )

            results.append(result)

        results = self._enrich_with_semantic_evidence(
            candidate=candidate,
            analysis=analysis,
            existing_problems=existing_problems,
            results=results,
        )

        results = self._review_uncertain_relevance(
            candidate=candidate,
            analysis=analysis,
            supporting_incidents=supporting_incidents,
            existing_problems=existing_problems,
            results=results,
        )

        final_result = self._aggregate_decisions(
            results=results,
            linked_problem_ids=linked_problem_ids,
        )

        final_result = self._attach_semantic_summary(final_result, results)
        return self._attach_residual_duplicate_review(
            final_result, results, existing_problems, linked_problem_ids
        )
