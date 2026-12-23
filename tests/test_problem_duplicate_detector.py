"""
Unit tests for the advanced Problem duplicate detector.

Run with:
    python -m pytest tests/test_problem_duplicate_detector.py -v

All incidents, Problems and vectors are synthetic. No ServiceNow,
Ollama, Gemini, environment configuration or network calls are needed.
"""

import json
from copy import deepcopy
from dataclasses import replace
from typing import Any
from unittest import TestCase
from unittest.mock import Mock

from app.application.problem.duplicate_detector import (
    DuplicateDecision,
    DuplicateDetectionResult,
    ProblemDuplicateDetector,
)
from app.application.problem.embedding_orchestrator import (
    EmbeddingOrchestrator,
    EmbeddingResult,
)
from app.domain.problem.entities import Problem, RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, ProblemState, RCAStatus
from app.exceptions.ai import AIProviderUnavailableError

PROBLEM_A = "a" * 32
PROBLEM_B = "b" * 32
CI_A = "c" * 32
CI_B = "d" * 32
SERVICE_A = "e" * 32
SERVICE_B = "f" * 32

SYMPTOM = "Database connection failure"
CAUSE = "Expired database credentials"
PARAPHRASED_SYMPTOM = "SQL access denied"
PARAPHRASED_CAUSE = "Password validity lapsed"
UNRELATED_SYMPTOM = "Printer paper jam"
UNRELATED_CAUSE = "Damaged mechanical roller"


class FakeEmbeddingOrchestrator(EmbeddingOrchestrator):
    """Return controlled vectors; record each logical embedding request."""

    def __init__(
        self,
        *,
        provider_name: str = "ollama",
        model_name: str = "nomic-embed-text",
        vectors: dict[str, list[float]] | None = None,
        error: Exception | None = None,
        truncate: bool = False,
    ) -> None:
        # No real embedding providers are registered during unit tests.
        super().__init__(providers=[])
        self.provider_name = provider_name
        self.model_name = model_name
        self.error = error
        self.truncate = truncate
        self.calls: list[list[str]] = []

        self.vectors: dict[str, list[float]] = {
            SYMPTOM: [1.0, 0.0, 0.0, 0.0],
            CAUSE: [0.0, 1.0, 0.0, 0.0],
            PARAPHRASED_SYMPTOM: [0.99, 0.0, 0.1, 0.0],
            PARAPHRASED_CAUSE: [0.0, 0.99, 0.0, 0.1],
            UNRELATED_SYMPTOM: [0.0, 0.0, 1.0, 0.0],
            UNRELATED_CAUSE: [0.0, 0.0, 0.0, 1.0],
            "Connection pool exhaustion": [0.0, 0.99, 0.0, 0.1],
            **(vectors or {}),
        }

    def embed(self, texts: list[str]) -> EmbeddingResult:
        self.calls.append(list(texts))

        if self.error is not None:
            raise self.error

        # An unspecified text is a test failure, not an arbitrary vector.
        embeddings = [list(self.vectors[text]) for text in texts]

        if self.truncate:
            embeddings.pop()

        return EmbeddingResult(
            provider_name=self.provider_name,
            model_name=self.model_name,
            embeddings=embeddings,
        )


class DuplicateDetectorTestCase(TestCase):
    """Shared fresh fixtures; never mutate another test's input."""

    def setUp(self) -> None:
        self.detector = ProblemDuplicateDetector()

        self.candidate = Problem(
            short_description=SYMPTOM,
            description="Recurring authentication failures",
            configuration_item=CI_A,
            business_service=SERVICE_A,
            category="database",
            supporting_incident_sys_ids=[f"{i:032x}" for i in range(1, 6)],
        )

        self.analysis = RCAAnalysis(
            status=RCAStatus.COMPLETED,
            outcome=AnalysisOutcome.ROOT_CAUSE_IDENTIFIED,
            root_cause=CAUSE,
            cause_notes="Historical evidence supports expired credentials.",
            confidence=0.95,
            evidence_incident_sys_ids=list(self.candidate.supporting_incident_sys_ids),
        )

        self.duplicate: dict[str, Any] = {
            "sys_id": PROBLEM_A,
            "number": "PRB0000001",
            "short_description": SYMPTOM,
            "cause_notes": f"<p>{CAUSE}</p>",
            "cmdb_ci": CI_A,
            "business_service": SERVICE_A,
            "category": "database",
            "state": "103",
        }

        self.unrelated: dict[str, Any] = {
            "sys_id": PROBLEM_B,
            "number": "PRB0000002",
            "short_description": UNRELATED_SYMPTOM,
            "cause_notes": UNRELATED_CAUSE,
            "cmdb_ci": CI_B,
            "business_service": SERVICE_B,
            "category": "hardware",
            "state": "103",
        }

        self.paraphrased: dict[str, Any] = {
            **self.unrelated,
            "short_description": PARAPHRASED_SYMPTOM,
            "cause_notes": PARAPHRASED_CAUSE,
        }

        self.incidents: list[dict[str, Any]] = [
            {"sys_id": incident_id, "problem_id": ""}
            for incident_id in self.candidate.supporting_incident_sys_ids
        ]

    def detect(
        self,
        existing_problems: list[dict[str, Any]],
        *,
        incidents: list[dict[str, Any]] | None = None,
        candidate: Problem | None = None,
        analysis: RCAAnalysis | None = None,
        detector: ProblemDuplicateDetector | None = None,
    ) -> DuplicateDetectionResult:
        result = (self.detector if detector is None else detector).detect_duplicate(
            candidate=self.candidate if candidate is None else candidate,
            analysis=self.analysis if analysis is None else analysis,
            supporting_incidents=(self.incidents if incidents is None else incidents),
            existing_problems=existing_problems,
        )
        self.assertIsInstance(result, DuplicateDetectionResult)
        self.assertTrue(result.reasons)
        return result

    def link(self, *problem_ids: object) -> list[dict[str, Any]]:
        return [
            {"sys_id": f"{index:032x}", "problem_id": problem_id}
            for index, problem_id in enumerate(problem_ids, start=1)
        ]

    def assertDecision(
        self,
        result: DuplicateDetectionResult,
        expected: DuplicateDecision,
    ) -> None:
        self.assertEqual(result.decision, expected, result.reasons)

    @staticmethod
    def require_score(score: float | None) -> float:
        """Fail if a numeric score was expected but not produced."""

        if score is None:
            raise AssertionError("Expected a numeric similarity score, received None.")

        return score


class TestTextAndReferenceHandling(DuplicateDetectorTestCase):

    def test_rich_text_cleaning(self):
        cases = [
            (f"<p>{CAUSE}</p>", CAUSE),
            ("<p>Database</p><p>connection failure</p>", "Database connection failure"),
            ("Database &amp; API", "Database & API"),
            ("Data<b>base</b> failure", "Database failure"),
            ("<script>hidden</script>Database failure", "Database failure"),
            ("<style>hidden</style>Network failure", "Network failure"),
            (" \n\tDatabase    failure ", "Database failure"),
            ("<p><br></p>", ""),
            (None, ""),
            (42, ""),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(self.detector._clean_text(raw), expected)

    def test_deterministic_normalization(self):
        self.assertEqual(
            self.detector._normalize_text("<p>DATABASE_connection Failed!</p>"),
            "database connection failed",
        )

    def test_reference_normalization(self):
        cases = [
            (CI_A, CI_A),
            (f" {CI_A.upper()} ", CI_A),
            ({"value": CI_A, "link": "unused"}, CI_A),
            ({"value": ""}, None),
            ({"value": None}, None),
            ({"display_value": "Not a reference"}, None),
            ("", None),
            (" ", None),
            (None, None),
            (123, None),
            (True, None),
            ([], None),
        ]
        for raw, expected in cases:
            with self.subTest(raw=raw):
                self.assertEqual(self.detector._get_reference_value(raw), expected)

    def test_missing_reference_is_neither_match_nor_conflict(self):
        for first, second in [(None, None), ("", CI_A), (CI_A, None)]:
            with self.subTest(first=first, second=second):
                self.assertFalse(self.detector._references_match(first, second))
                self.assertFalse(self.detector._references_conflict(first, second))

    def test_available_reference_match_and_conflict(self):
        self.assertTrue(self.detector._references_match({"value": CI_A}, CI_A))
        self.assertFalse(self.detector._references_conflict(CI_A, CI_A))
        self.assertTrue(self.detector._references_conflict(CI_A, CI_B))

    def test_generic_causes_are_not_meaningful(self):
        for text in [
            None,
            "",
            "Unknown",
            "N/A",
            "Identified root cause",
            "Root cause not identified",
            "Under investigation",
            "<p>Intermittent issue</p>",
            123,
        ]:
            with self.subTest(text=text):
                self.assertFalse(self.detector._has_meaningful_causal_text(text))

    def test_meaningful_causal_text(self):
        for text in [CAUSE, "DNS misconfiguration", "<p>Database pool exhausted</p>"]:
            with self.subTest(text=text):
                self.assertTrue(self.detector._has_meaningful_causal_text(text))

    def test_lexical_similarity(self):
        cases = [
            ("Database failure", "DATABASE failure!", 1.0),
            ("Database failure", "Network outage", 0.0),
            ("Database failure", "Network failure", 1 / 3),
            ("Database database failure", "Database failure", 1.0),
            ("Database failure", "", None),
            (None, None, None),
        ]
        for first, second, expected in cases:
            with self.subTest(first=first, second=second):
                actual = self.detector._lexical_similarity(first, second)
                if expected is None:
                    self.assertIsNone(actual)
                else:
                    self.assertAlmostEqual(self.require_score(actual), expected)


class TestDeterministicDecisions(DuplicateDetectorTestCase):

    def test_default_detector_uses_no_embeddings(self):
        self.assertIsNone(self.detector._embedding_orchestrator)
        result = self.detect([self.duplicate])
        self.assertEqual(result.semantic_status, "not_attempted")
        self.assertIsNone(result.embedding_provider)
        self.assertIsNone(result.symptom_semantic_similarity)
        self.assertIsNone(result.causal_semantic_similarity)

    def test_no_existing_problems(self):
        self.assertDecision(self.detect([]), DuplicateDecision.DISTINCT)

    def test_unrelated_problem(self):
        self.assertDecision(self.detect([self.unrelated]), DuplicateDecision.DISTINCT)

    def test_exact_active_duplicate_metadata(self):
        result = self.detect([self.duplicate])
        self.assertDecision(result, DuplicateDecision.DUPLICATE)
        self.assertEqual(result.matched_problem_sys_id, PROBLEM_A)
        self.assertEqual(result.matched_problem_number, "PRB0000001")
        self.assertEqual(result.matched_problem_state, "103")
        self.assertEqual(result.symptom_similarity, 1.0)
        self.assertEqual(result.causal_similarity, 1.0)

    def test_all_supported_active_states(self):
        for state in [
            ProblemState.NEW,
            ProblemState.ASSESS,
            ProblemState.ROOT_CAUSE_ANALYSIS,
            ProblemState.FIX_IN_PROGRESS,
        ]:
            with self.subTest(state=state):
                result = self.detect([{**self.duplicate, "state": state.value}])
                self.assertDecision(result, DuplicateDecision.DUPLICATE)

    def test_terminal_states_require_review(self):
        for state in [ProblemState.RESOLVED, ProblemState.CLOSED]:
            with self.subTest(state=state):
                result = self.detect([{**self.duplicate, "state": state.value}])
                self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)

    def test_unknown_states_require_review_for_relevant_problem(self):
        for state in [None, "", "999", "105", 103, True, {"display_value": "Closed"}]:
            with self.subTest(state=state):
                result = self.detect([{**self.duplicate, "state": state}])
                self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)

    def test_dictionary_references_and_state(self):
        existing = {
            **self.duplicate,
            "cmdb_ci": {"value": CI_A},
            "business_service": {"value": SERVICE_A},
            "state": {"value": "103", "display_value": "Root Cause Analysis"},
        }
        self.assertDecision(self.detect([existing]), DuplicateDecision.DUPLICATE)

    def test_infrastructure_and_category_conflicts(self):
        for key, value in [
            ("cmdb_ci", CI_B),
            ("business_service", SERVICE_B),
            ("category", "network"),
        ]:
            with self.subTest(field=key):
                self.assertDecision(
                    self.detect([{**self.duplicate, key: value}]),
                    DuplicateDecision.REQUIRES_REVIEW,
                )

    def test_missing_ci_cannot_confirm_duplicate(self):
        self.assertDecision(
            self.detect([{**self.duplicate, "cmdb_ci": ""}]),
            DuplicateDecision.REQUIRES_REVIEW,
        )

    def test_missing_existing_sys_id_requires_review(self):
        self.assertDecision(
            self.detect([{**self.duplicate, "sys_id": ""}]),
            DuplicateDecision.REQUIRES_REVIEW,
        )

    def test_missing_and_generic_existing_cause(self):
        for cause in [None, "", "Unknown", "<p>Intermittent issue</p>"]:
            with self.subTest(cause=cause):
                result = self.detect([{**self.duplicate, "cause_notes": cause}])
                self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
                self.assertIsNone(result.causal_similarity)

    def test_same_symptom_different_cause_requires_review(self):
        self.assertDecision(
            self.detect(
                [{**self.duplicate, "cause_notes": "Connection pool exhaustion"}]
            ),
            DuplicateDecision.REQUIRES_REVIEW,
        )

    def test_causal_punctuation_difference_requires_review(self):
        result = self.detect(
            [{**self.duplicate, "cause_notes": "Expired database-credentials"}]
        )
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertEqual(result.causal_similarity, 1.0)

    def test_insufficient_comparison_evidence_requires_review(self):
        result = self.detect(
            [
                {
                    **self.unrelated,
                    "short_description": "",
                    "cause_notes": "",
                    "cmdb_ci": "",
                    "business_service": "",
                    "category": "",
                }
            ]
        )
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)

    def test_multiple_duplicate_matches_require_review(self):
        second = {**self.duplicate, "sys_id": PROBLEM_B}
        result = self.detect([self.duplicate, second])
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertIsNone(result.matched_problem_sys_id)

    def test_duplicate_with_uncertain_match_requires_review(self):
        uncertain = {
            **self.duplicate,
            "sys_id": PROBLEM_B,
            "cause_notes": "Unknown",
        }
        self.assertDecision(
            self.detect([self.duplicate, uncertain]),
            DuplicateDecision.REQUIRES_REVIEW,
        )

    def test_duplicate_with_unrelated_match_is_order_independent(self):
        for records in [
            [self.duplicate, self.unrelated],
            [self.unrelated, self.duplicate],
        ]:
            with self.subTest(records=records):
                result = self.detect(records)
                self.assertDecision(result, DuplicateDecision.DUPLICATE)
                self.assertEqual(result.matched_problem_sys_id, PROBLEM_A)

    def test_invalid_rca_cannot_promote_candidate(self):
        cases = [
            replace(self.analysis, status=RCAStatus.PENDING),
            replace(self.analysis, status=RCAStatus.IN_PROGRESS),
            replace(self.analysis, status=RCAStatus.INCONCLUSIVE),
            replace(self.analysis, outcome=AnalysisOutcome.WORKAROUND_IDENTIFIED),
            replace(self.analysis, outcome=AnalysisOutcome.INSUFFICIENT_EVIDENCE),
            replace(self.analysis, outcome=AnalysisOutcome.NO_RECURRING_PATTERN),
            replace(self.analysis, root_cause=None),
            replace(self.analysis, root_cause="Unknown"),
        ]
        for analysis in cases:
            with self.subTest(analysis=analysis):
                self.assertDecision(
                    self.detect([self.duplicate], analysis=analysis),
                    DuplicateDecision.REQUIRES_REVIEW,
                )

    def test_missing_candidate_title_requires_review(self):
        self.assertDecision(
            self.detect(
                [self.duplicate],
                candidate=replace(self.candidate, short_description=" "),
            ),
            DuplicateDecision.REQUIRES_REVIEW,
        )


class TestAssociationSafeguards(DuplicateDetectorTestCase):

    def test_existing_matching_association(self):
        result = self.detect(
            [self.duplicate], incidents=self.link(PROBLEM_A, {"value": PROBLEM_A})
        )
        self.assertDecision(result, DuplicateDecision.DUPLICATE)

    def test_missing_linked_problem_requires_review(self):
        result = self.detect([self.unrelated], incidents=self.link(PROBLEM_A))
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertEqual(result.matched_problem_sys_id, PROBLEM_A)

    def test_multiple_associations_require_review(self):
        result = self.detect(
            [self.duplicate, self.unrelated],
            incidents=self.link(PROBLEM_A, PROBLEM_B),
        )
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)

    def test_conflicting_association_requires_review(self):
        self.assertDecision(
            self.detect(
                [self.duplicate, self.unrelated],
                incidents=self.link(PROBLEM_B),
            ),
            DuplicateDecision.REQUIRES_REVIEW,
        )

    def test_terminal_or_unknown_linked_problem_requires_review(self):
        for state in ["106", "107", "999", None]:
            with self.subTest(state=state):
                result = self.detect(
                    [{**self.duplicate, "state": state}],
                    incidents=self.link(PROBLEM_A),
                )
                self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
                self.assertEqual(result.matched_problem_sys_id, PROBLEM_A)

    def test_ambiguous_linked_records_require_review(self):
        result = self.detect(
            [self.duplicate, deepcopy(self.duplicate)],
            incidents=self.link(PROBLEM_A),
        )
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)

    def test_malformed_nonempty_references_require_review(self):
        for value in [
            "invalid",
            "z" * 32,
            "a" * 31,
            123,
            True,
            [],
            {},
            {"display_value": "PRB0000001"},
            {"value": 123},
        ]:
            with self.subTest(value=value):
                result = self.detect([self.duplicate], incidents=self.link(value))
                self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)

    def test_empty_references_do_not_block(self):
        for value in [None, "", "   ", {"value": ""}, {"value": None}]:
            with self.subTest(value=value):
                self.assertDecision(
                    self.detect([self.duplicate], incidents=self.link(value)),
                    DuplicateDecision.DUPLICATE,
                )

    def test_uppercase_and_padded_problem_reference(self):
        self.assertDecision(
            self.detect(
                [self.duplicate],
                incidents=self.link(f" {PROBLEM_A.upper()} "),
            ),
            DuplicateDecision.DUPLICATE,
        )

    def test_duplicate_incident_ids_are_counted_once(self):
        linked = self.link(PROBLEM_A, {"value": PROBLEM_A})
        counts = self.detector._get_problem_association_counts(
            [*linked, deepcopy(linked[0])]
        )
        self.assertEqual(counts, {PROBLEM_A: 2})

    def test_incidents_without_ids_are_not_counted(self):
        self.assertEqual(
            self.detector._get_problem_association_counts(
                [{"problem_id": PROBLEM_A}, {"sys_id": "", "problem_id": PROBLEM_A}]
            ),
            {},
        )


class TestSemanticDecisions(DuplicateDetectorTestCase):

    def semantic_detector(
        self, **kwargs: Any
    ) -> tuple[ProblemDuplicateDetector, FakeEmbeddingOrchestrator]:
        fake = FakeEmbeddingOrchestrator(**kwargs)
        return ProblemDuplicateDetector(embedding_orchestrator=fake), fake

    def test_semantic_paraphrase_escalates_distinct_to_review(self):
        self.assertDecision(self.detect([self.paraphrased]), DuplicateDecision.DISTINCT)
        detector, fake = self.semantic_detector()
        result = self.detect([self.paraphrased], detector=detector)
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertEqual(result.symptom_similarity, 0.0)
        self.assertEqual(result.causal_similarity, 0.0)
        self.assertGreater(self.require_score(result.symptom_semantic_similarity), 0.95)
        self.assertGreater(self.require_score(result.causal_semantic_similarity), 0.95)
        self.assertEqual(result.semantic_review_count, 1)
        self.assertEqual(result.semantic_status, "completed")
        self.assertEqual(result.embedding_provider, "ollama")
        self.assertEqual(result.embedding_model, "nomic-embed-text")
        self.assertEqual(len(fake.calls), 1)

    def test_symptom_only_semantic_match_requires_review(self):
        detector, _ = self.semantic_detector()
        existing = {
            **self.unrelated,
            "short_description": PARAPHRASED_SYMPTOM,
        }
        result = self.detect([existing], detector=detector)
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertEqual(result.semantic_review_count, 1)
        self.assertGreater(self.require_score(result.symptom_semantic_similarity), 0.95)
        self.assertEqual(result.causal_semantic_similarity, 0.0)

    def test_causal_only_semantic_match_requires_review(self):
        detector, _ = self.semantic_detector()
        existing = {**self.unrelated, "cause_notes": PARAPHRASED_CAUSE}
        result = self.detect([existing], detector=detector)
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertGreater(self.require_score(result.causal_semantic_similarity), 0.95)
        self.assertEqual(result.symptom_semantic_similarity, 0.0)

    def test_semantically_unrelated_problem_stays_distinct(self):
        detector, _ = self.semantic_detector()
        result = self.detect([self.unrelated], detector=detector)
        self.assertDecision(result, DuplicateDecision.DISTINCT)
        self.assertEqual(result.semantic_status, "completed")
        self.assertEqual(result.semantic_review_count, 0)
        # No selected Problem: do not expose arbitrary aggregate scores.
        self.assertIsNone(result.symptom_semantic_similarity)
        self.assertIsNone(result.causal_semantic_similarity)

    def test_exact_duplicate_remains_duplicate(self):
        detector, _ = self.semantic_detector()
        result = self.detect([self.duplicate], detector=detector)
        self.assertDecision(result, DuplicateDecision.DUPLICATE)
        self.assertAlmostEqual(
            self.require_score(result.symptom_semantic_similarity), 1.0
        )
        self.assertAlmostEqual(
            self.require_score(result.causal_semantic_similarity), 1.0
        )
        self.assertEqual(result.semantic_review_count, 0)

    def test_high_semantic_similarity_cannot_confirm_different_cause(self):
        detector, _ = self.semantic_detector()
        result = self.detect(
            [{**self.duplicate, "cause_notes": "Connection pool exhaustion"}],
            detector=detector,
        )
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertGreater(self.require_score(result.causal_semantic_similarity), 0.95)

    def test_semantic_match_cannot_override_infrastructure_conflicts(self):
        for key, value in [
            ("cmdb_ci", CI_B),
            ("business_service", SERVICE_B),
            ("category", "network"),
        ]:
            with self.subTest(field=key):
                detector, _ = self.semantic_detector()
                result = self.detect(
                    [{**self.duplicate, key: value}], detector=detector
                )
                self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
                self.assertAlmostEqual(
                    self.require_score(result.causal_semantic_similarity), 1.0
                )

    def test_semantic_match_cannot_override_terminal_or_unknown_states(self):
        for state in ["106", "107", "999", None]:
            with self.subTest(state=state):
                detector, _ = self.semantic_detector()
                result = self.detect(
                    [{**self.duplicate, "state": state}], detector=detector
                )
                self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)

    def test_semantic_match_cannot_override_missing_ci(self):
        detector, _ = self.semantic_detector()
        self.assertDecision(
            self.detect([{**self.duplicate, "cmdb_ci": ""}], detector=detector),
            DuplicateDecision.REQUIRES_REVIEW,
        )

    def test_blank_and_generic_causes_are_not_embedded(self):
        for cause in ["", None, "<p>Unknown</p>", "N/A"]:
            with self.subTest(cause=cause):
                detector, fake = self.semantic_detector()
                result = self.detect(
                    [{**self.duplicate, "cause_notes": cause}], detector=detector
                )
                self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
                self.assertIsNone(result.causal_semantic_similarity)
                self.assertEqual(fake.calls, [[SYMPTOM, CAUSE]])

    def test_blank_existing_symptom_is_not_embedded(self):
        detector, fake = self.semantic_detector()
        result = self.detect(
            [{**self.duplicate, "short_description": "<p><br></p>"}],
            detector=detector,
        )
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertIsNone(result.symptom_semantic_similarity)
        self.assertEqual(fake.calls, [[SYMPTOM, CAUSE]])

    def test_single_logical_batch_with_deduplicated_cleaned_texts(self):
        detector, fake = self.semantic_detector()
        self.detect([self.duplicate, self.unrelated], detector=detector)
        self.assertEqual(
            fake.calls,
            [[SYMPTOM, CAUSE, UNRELATED_SYMPTOM, UNRELATED_CAUSE]],
        )

    def test_provider_and_model_thresholds_are_resolved_from_result(self):
        # A cosine score of 0.7 is above the Ollama symptom-review
        # threshold, but below the configured Gemini symptom threshold.
        vectors = {
            PARAPHRASED_SYMPTOM: [0.7, 0.0, (1 - 0.7**2) ** 0.5, 0.0],
        }
        existing = {**self.unrelated, "short_description": PARAPHRASED_SYMPTOM}
        for provider, model, expected in [
            ("ollama", "nomic-embed-text", DuplicateDecision.REQUIRES_REVIEW),
            ("ollama", "nomic-embed-text:latest", DuplicateDecision.REQUIRES_REVIEW),
            ("gemini", "gemini-embedding-001", DuplicateDecision.DISTINCT),
            ("gemini", "models/gemini-embedding-001", DuplicateDecision.DISTINCT),
        ]:
            with self.subTest(provider=provider, model=model):
                detector, _ = self.semantic_detector(
                    provider_name=provider, model_name=model, vectors=vectors
                )
                result = self.detect([existing], detector=detector)
                self.assertDecision(result, expected)
                self.assertEqual(result.embedding_provider, provider)
                self.assertEqual(result.embedding_model, model)

    def test_same_detector_reembeds_on_subsequent_requests(self):
        detector, fake = self.semantic_detector()
        for _ in range(2):
            self.detect([self.duplicate], detector=detector)
        self.assertEqual(fake.calls, [[SYMPTOM, CAUSE], [SYMPTOM, CAUSE]])

    def test_semantic_uncertainty_can_block_an_additional_exact_duplicate(self):
        for problems in [
            [self.duplicate, self.paraphrased],
            [self.paraphrased, self.duplicate],
        ]:
            with self.subTest(problems=problems):
                detector, _ = self.semantic_detector()
                result = self.detect(problems, detector=detector)
                self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
                self.assertEqual(result.semantic_review_count, 1)
                self.assertEqual(result.matched_problem_sys_id, PROBLEM_A)
                # Aggregation must preserve the selected match's scores.
                self.assertAlmostEqual(
                    self.require_score(result.symptom_semantic_similarity), 1.0
                )

    def test_multiple_semantic_review_matches_preserve_batch_provenance(self):
        detector, _ = self.semantic_detector()
        second = {**self.paraphrased, "sys_id": "1" * 32}
        result = self.detect([self.paraphrased, second], detector=detector)
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertEqual(result.semantic_review_count, 2)
        self.assertEqual(result.semantic_status, "completed")
        self.assertEqual(result.embedding_provider, "ollama")
        self.assertIsNone(result.matched_problem_sys_id)
        self.assertIsNone(result.symptom_semantic_similarity)

    def test_no_existing_problems_skips_embedding_call(self):
        detector, fake = self.semantic_detector()
        result = self.detect([], detector=detector)
        self.assertDecision(result, DuplicateDecision.DISTINCT)
        self.assertEqual(fake.calls, [])

    def test_invalid_rca_skips_embedding_call(self):
        detector, fake = self.semantic_detector()
        result = self.detect(
            [self.duplicate],
            analysis=replace(self.analysis, status=RCAStatus.PENDING),
            detector=detector,
        )
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertEqual(fake.calls, [])

    def test_failed_association_safeguard_skips_embedding_call(self):
        for incidents in [
            self.link("invalid"),
            self.link(PROBLEM_B),
            self.link(PROBLEM_A, PROBLEM_B),
        ]:
            with self.subTest(incidents=incidents):
                detector, fake = self.semantic_detector()
                result = self.detect(
                    [self.duplicate], incidents=incidents, detector=detector
                )
                self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
                self.assertEqual(fake.calls, [])

    def test_unavailable_embeddings_escalate_distinct_to_review(self):
        detector, _ = self.semantic_detector(
            error=AIProviderUnavailableError("Test provider unavailable")
        )
        result = self.detect([self.unrelated], detector=detector)
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertEqual(result.semantic_status, "unavailable")
        self.assertIsNone(result.symptom_semantic_similarity)

    def test_outage_preserves_single_strong_deterministic_duplicate(self):
        detector, _ = self.semantic_detector(
            error=AIProviderUnavailableError("Test provider unavailable")
        )
        result = self.detect([self.duplicate], detector=detector)
        self.assertDecision(result, DuplicateDecision.DUPLICATE)
        self.assertEqual(result.semantic_status, "unavailable")

    def test_outage_with_other_unresolved_comparison_requires_review(self):
        detector, _ = self.semantic_detector(
            error=AIProviderUnavailableError("Test provider unavailable")
        )
        result = self.detect([self.duplicate, self.unrelated], detector=detector)
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertEqual(result.semantic_status, "unavailable")

    def test_unsupported_embedding_model_uses_safe_review(self):
        detector, _ = self.semantic_detector(model_name="unconfigured-model")
        result = self.detect([self.unrelated], detector=detector)
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertEqual(result.semantic_status, "unsupported_model")
        self.assertEqual(result.embedding_model, "unconfigured-model")
        self.assertIsNone(result.symptom_semantic_similarity)

    def test_unexpected_embedding_errors_propagate(self):
        detector, _ = self.semantic_detector(error=RuntimeError("Unexpected error"))
        with self.assertRaises(RuntimeError):
            self.detect([self.unrelated], detector=detector)

    def test_incorrect_embedding_count_propagates(self):
        detector, _ = self.semantic_detector(truncate=True)
        with self.assertRaisesRegex(ValueError, "Embedding count"):
            self.detect([self.unrelated], detector=detector)

    def test_invalid_vector_is_not_silently_accepted(self):
        for vector in [[0.0, 0.0, 0.0, 0.0], [1.0, 0.0], [float("nan"), 0.0, 0.0, 0.0]]:
            with self.subTest(vector=vector):
                detector, _ = self.semantic_detector(
                    vectors={UNRELATED_SYMPTOM: vector}
                )
                with self.assertRaises(ValueError):
                    self.detect([self.unrelated], detector=detector)

    def test_inputs_are_not_modified_by_detection(self):
        records = [self.duplicate, self.unrelated]
        candidate_before = deepcopy(self.candidate)
        analysis_before = deepcopy(self.analysis)
        incidents_before = deepcopy(self.incidents)
        records_before = deepcopy(records)
        detector, _ = self.semantic_detector()
        self.detect(records, detector=detector)

        self.assertEqual(self.candidate, candidate_before)
        self.assertEqual(self.analysis, analysis_before)
        self.assertEqual(self.incidents, incidents_before)
        self.assertEqual(records, records_before)


class TestAutomaticDuplicateRelevance(DuplicateDetectorTestCase):

    def setUp(self) -> None:
        super().setUp()
        self.reviewer = Mock()
        self.record = {
            **self.unrelated,
            "cmdb_ci": "",
            "business_service": "",
            "category": "",
            "cause_notes": "",
            "description": "Mechanical printer paper jam.",
        }

    def detector_with_review(
        self, orchestrator: FakeEmbeddingOrchestrator | None = None
    ) -> ProblemDuplicateDetector:
        return ProblemDuplicateDetector(
            embedding_orchestrator=orchestrator or FakeEmbeddingOrchestrator(),
            relevance_provider=self.reviewer,
        )

    @staticmethod
    def assessment(
        problem_id: str = PROBLEM_B,
        **overrides: Any,
    ) -> dict[str, Any]:
        return {
            "problem_sys_id": problem_id,
            "decision": "clearly_unrelated",
            "candidate_field": "root_cause",
            "candidate_quote": CAUSE,
            "existing_field": "short_description",
            "existing_quote": UNRELATED_SYMPTOM,
            **overrides,
        }

    def set_response(self, *assessments: dict[str, Any]) -> None:
        self.reviewer.review.return_value = json.dumps(
            {"comparisons": list(assessments)}
        )

    def test_grounded_unrelated_comparison_is_cleared(self):
        self.set_response(self.assessment())
        result = self.detect(
            [self.record], detector=self.detector_with_review()
        )
        self.assertDecision(result, DuplicateDecision.DISTINCT)
        self.assertEqual(result.relevance_cleared_count, 1)
        self.reviewer.review.assert_called_once()
        self.assertIsNone(result.duplicate_review)

    def test_uncertain_comparison_stays_under_review(self):
        self.set_response(self.assessment(
            decision="uncertain",
            candidate_field=None, candidate_quote=None,
            existing_field=None, existing_quote=None,
        ))
        result = self.detect(
            [self.record], detector=self.detector_with_review()
        )
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertEqual(result.relevance_cleared_count, 0)
        assert result.duplicate_review is not None
        self.assertEqual(len(result.duplicate_review.comparisons), 1)
        self.assertEqual(result.duplicate_review.comparisons[0].problem_sys_id, PROBLEM_B)
        self.assertEqual(result.duplicate_review.comparisons[0].description, self.record["description"])

    def test_fabricated_quote_retains_original_decision(self):
        self.set_response(self.assessment(
            existing_quote="Fabricated mechanical cause"
        ))
        self.assertDecision(
            self.detect([self.record], detector=self.detector_with_review()),
            DuplicateDecision.REQUIRES_REVIEW,
        )

    def test_unknown_id_retains_original_decision(self):
        self.set_response(self.assessment(problem_id="9" * 32))
        self.assertDecision(
            self.detect([self.record], detector=self.detector_with_review()),
            DuplicateDecision.REQUIRES_REVIEW,
        )

    def test_omitted_record_retains_original_decision(self):
        self.set_response()
        self.assertDecision(
            self.detect([self.record], detector=self.detector_with_review()),
            DuplicateDecision.REQUIRES_REVIEW,
        )

    def test_duplicate_response_key_retains_original_decision(self):
        self.reviewer.review.return_value = (
            '{"comparisons": [], "comparisons": []}'
        )
        self.assertDecision(
            self.detect([self.record], detector=self.detector_with_review()),
            DuplicateDecision.REQUIRES_REVIEW,
        )

    def test_relevance_provider_failure_retains_review(self):
        self.reviewer.review.side_effect = RuntimeError("Synthetic outage")
        self.assertDecision(
            self.detect([self.record], detector=self.detector_with_review()),
            DuplicateDecision.REQUIRES_REVIEW,
        )

    def test_high_semantic_similarity_does_not_enter_relevance_review(self):
        record = dict(self.record, short_description=PARAPHRASED_SYMPTOM)
        self.assertDecision(
            self.detect([record], detector=self.detector_with_review()),
            DuplicateDecision.REQUIRES_REVIEW,
        )
        self.reviewer.review.assert_not_called()

    def test_shared_infrastructure_does_not_enter_relevance_review(self):
        record = dict(self.record, cmdb_ci=CI_A)
        self.assertDecision(
            self.detect([record], detector=self.detector_with_review()),
            DuplicateDecision.REQUIRES_REVIEW,
        )
        self.reviewer.review.assert_not_called()

    def test_known_duplicate_protects_against_relevance_override(self):
        result = self.detect(
            [self.duplicate, self.record], detector=self.detector_with_review()
        )
        self.assertNotEqual(result.decision, DuplicateDecision.DISTINCT)
        self.reviewer.review.assert_not_called()
        self.assertIsNone(result.duplicate_review)

    def test_existing_incident_association_is_protected(self):
        self.assertDecision(
            self.detect(
                [self.record],
                incidents=self.link(PROBLEM_B),
                detector=self.detector_with_review(),
            ),
            DuplicateDecision.REQUIRES_REVIEW,
        )
        self.reviewer.review.assert_not_called()

    def test_semantic_outage_never_enables_relevance_assessment(self):
        self.assertDecision(
            self.detect(
                [self.record],
                detector=self.detector_with_review(
                    FakeEmbeddingOrchestrator(
                        error=AIProviderUnavailableError("Synthetic provider unavailable")
                    )
                ),
            ),
            DuplicateDecision.REQUIRES_REVIEW,
        )
        self.reviewer.review.assert_not_called()

    def test_partial_clearance_cannot_hide_remaining_uncertainty(self):
        second_id = "9" * 32
        self.set_response(
            self.assessment(),
            self.assessment(
                problem_id=second_id,
                decision="uncertain",
                candidate_field=None,
                candidate_quote=None,
                existing_field=None,
                existing_quote=None,
            ),
        )
        result = self.detect(
            [self.record, dict(self.record, sys_id=second_id)],
            detector=self.detector_with_review(),
        )
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertEqual(result.relevance_cleared_count, 1)
        self.reviewer.review.assert_called_once()
        assert result.duplicate_review is not None
        self.assertEqual(
            [item.problem_sys_id for item in result.duplicate_review.comparisons],
            [second_id],
        )

    def test_invalid_batch_does_not_apply_partial_clearance(self):
        second_id = "9" * 32
        self.set_response(
            self.assessment(),
            self.assessment(
                problem_id=second_id,
                existing_quote="Invented cause quotation",
            ),
        )
        result = self.detect(
            [self.record, dict(self.record, sys_id=second_id)],
            detector=self.detector_with_review(),
        )
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertEqual(result.relevance_cleared_count, 0)
        self.assertIsNone(result.duplicate_review)

    def test_protected_comparison_blocks_residual_duplicate_review(self):
        self.set_response(self.assessment(
            decision="uncertain",
            candidate_field=None, candidate_quote=None,
            existing_field=None, existing_quote=None,
        ))
        protected = dict(
            self.record,
            sys_id="9" * 32,
            short_description=PARAPHRASED_SYMPTOM,
        )
        result = self.detect(
            [self.record, protected], detector=self.detector_with_review()
        )
        self.assertDecision(result, DuplicateDecision.REQUIRES_REVIEW)
        self.assertIsNone(result.duplicate_review)

    def test_unknown_lifecycle_is_not_cleared(self):
        self.assertDecision(
            self.detect(
                [dict(self.record, state="999")],
                detector=self.detector_with_review(),
            ),
            DuplicateDecision.REQUIRES_REVIEW,
        )
        self.reviewer.review.assert_not_called()
