"""
Unit tests for HybridIncidentPatternDetector.

Coverage:
- Incident preparation and validation.
- Incident deduplication.
- Deterministic incident ordering.
- Minimum supporting incident thresholds.
- Embedding generation and alignment.
- Model-specific semantic configuration.
- Hybrid similarity qualification.
- Blocking conflict rejection.
- Complete pairwise clustering.
- Independent recurring patterns.
- Embedding failure propagation.
- Custom configuration.
- Input immutability.

Embedding generation is mocked.
No external AI or ServiceNow API calls are required.
"""

from copy import deepcopy
from unittest.mock import Mock, patch

import pytest

from app.application.problem.embedding_orchestrator import (
    EmbeddingOrchestrator,
    EmbeddingResult,
)
from app.application.problem.hybrid_pattern_detector import (
    HybridIncidentPatternDetector,
)
from app.application.problem.hybrid_similarity import HybridSimilarityEngine
from app.application.problem.hybrid_similarity_config import (
    HybridSimilarityConfig,
    UnsupportedSemanticModelError,
    get_semantic_similarity_config,
)
from app.application.problem.incident_conflict_detector import IncidentConflictDetector
from app.application.problem.incident_text_builder import IncidentTextBuilder
from app.exceptions.ai import AIProviderUnavailableError

# ============================================================
# Test Helpers
# ============================================================


def make_incident(
    index: int,
    **overrides,
) -> dict:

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


def make_printer_incident(index: int) -> dict:

    return make_incident(
        index,
        short_description="Printer paper jam",
        description="Damaged printer rollers blocked paper movement",
        close_notes="Replaced damaged printer rollers cleared jams",
        category="hardware",
        subcategory="printer",
        cmdb_ci="office_printer",
        business_service="office_printing",
        assignment_group="desktop_support",
    )


def make_embedding_result(
    embeddings: list[list[float]],
    provider_name: str = "ollama",
    model_name: str = "nomic-embed-text",
) -> EmbeddingResult:

    return EmbeddingResult(
        provider_name=provider_name,
        model_name=model_name,
        embeddings=embeddings,
    )


def get_pattern_ids(
    patterns: list[list[dict]],
) -> list[list[str]]:

    return [[incident["sys_id"] for incident in pattern] for pattern in patterns]


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def orchestrator() -> Mock:

    return Mock(spec=EmbeddingOrchestrator)


@pytest.fixture
def detector(orchestrator) -> HybridIncidentPatternDetector:

    return HybridIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
    )


@pytest.fixture
def five_related_incidents() -> list[dict]:

    return [make_incident(index) for index in range(1, 6)]


@pytest.fixture
def similarity_engine() -> HybridSimilarityEngine:

    return HybridSimilarityEngine(
        semantic_config=get_semantic_similarity_config(
            "ollama",
            "nomic-embed-text",
        ),
    )


# ============================================================
# Minimum Incident Threshold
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
def test_invalid_minimum_incident_threshold(
    detector,
    orchestrator,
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

    orchestrator.embed.assert_not_called()


def test_empty_incidents_skip_embedding_generation(
    detector,
    orchestrator,
):

    assert detector.detect_patterns([]) == []

    orchestrator.embed.assert_not_called()


def test_four_incidents_skip_embedding_generation(
    detector,
    orchestrator,
):

    incidents = [make_incident(index) for index in range(1, 5)]

    assert detector.detect_patterns(incidents) == []

    orchestrator.embed.assert_not_called()


def test_five_related_incidents_form_one_pattern(
    detector,
    orchestrator,
    five_related_incidents,
):

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    patterns = detector.detect_patterns(
        five_related_incidents,
    )

    assert len(patterns) == 1
    assert len(patterns[0]) == 5

    assert patterns[0] == five_related_incidents

    orchestrator.embed.assert_called_once()


def test_custom_higher_threshold_skips_embedding(
    detector,
    orchestrator,
    five_related_incidents,
):

    patterns = detector.detect_patterns(
        five_related_incidents,
        minimum_incidents=6,
    )

    assert patterns == []

    orchestrator.embed.assert_not_called()


def test_custom_higher_threshold_is_satisfied(
    detector,
    orchestrator,
):

    incidents = [make_incident(index) for index in range(1, 7)]

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(6)]
    )

    patterns = detector.detect_patterns(
        incidents,
        minimum_incidents=6,
    )

    assert len(patterns) == 1
    assert len(patterns[0]) == 6


# ============================================================
# Incident Preparation
# ============================================================


def test_incidents_are_sorted_by_sys_id(detector):

    incidents = [
        make_incident(3),
        make_incident(1),
        make_incident(2),
    ]

    prepared = detector._prepare_incidents(incidents)

    assert [incident["sys_id"] for incident in prepared] == [
        make_incident(1)["sys_id"],
        make_incident(2)["sys_id"],
        make_incident(3)["sys_id"],
    ]


def test_duplicate_incidents_are_removed(detector):

    incident = make_incident(1)

    prepared = detector._prepare_incidents(
        [
            incident,
            incident.copy(),
            incident.copy(),
        ]
    )

    assert len(prepared) == 1


def test_duplicate_sys_id_retains_last_record(detector):

    first = make_incident(
        1,
        description="Original incident description",
    )

    second = make_incident(
        1,
        description="Updated incident description",
    )

    prepared = detector._prepare_incidents([first, second])

    assert prepared == [second]


def test_duplicate_ids_cannot_satisfy_minimum_threshold(
    detector,
    orchestrator,
):

    incidents = [make_incident(1) for _ in range(5)]

    assert detector.detect_patterns(incidents) == []

    orchestrator.embed.assert_not_called()


def test_unique_incidents_with_duplicate_text_are_preserved(
    detector,
    five_related_incidents,
):

    prepared = detector._prepare_incidents(
        five_related_incidents,
    )

    assert len(prepared) == 5

    assert len({incident["sys_id"] for incident in prepared}) == 5


def test_missing_sys_id_is_excluded(detector):

    incident = make_incident(1)
    incident.pop("sys_id")

    assert detector._prepare_incidents([incident]) == []


@pytest.mark.parametrize(
    "invalid_id",
    [
        None,
        "",
        "   ",
        {},
        {"link": "https://example.com/incident"},
    ],
)
def test_empty_sys_ids_are_excluded(
    detector,
    invalid_id,
):

    incident = make_incident(
        1,
        sys_id=invalid_id,
    )

    assert detector._prepare_incidents([incident]) == []


@pytest.mark.parametrize(
    "invalid_description",
    [
        None,
        "",
        "   ",
        "!!!",
        123,
        True,
        [],
        {},
    ],
)
def test_invalid_short_descriptions_are_excluded(
    detector,
    invalid_description,
):

    incident = make_incident(
        1,
        short_description=invalid_description,
    )

    assert detector._prepare_incidents([incident]) == []


def test_missing_short_description_is_excluded(detector):

    incident = make_incident(1)
    incident.pop("short_description")

    assert detector._prepare_incidents([incident]) == []


def test_missing_optional_text_fields_are_allowed(detector):

    incident = {
        "sys_id": "incident01",
        "short_description": "Database timeout",
    }

    assert detector._prepare_incidents([incident]) == [incident]


def test_reference_dictionary_sys_id_is_supported(detector):

    incident = make_incident(
        1,
        sys_id={
            "value": "incident01",
            "link": "https://example.com/incident01",
        },
    )

    assert detector._prepare_incidents([incident]) == [incident]


def test_reference_and_string_ids_are_deduplicated(
    detector,
):

    first = make_incident(
        1,
        sys_id={"value": "incident01"},
    )

    second = make_incident(
        2,
        sys_id="incident01",
    )

    prepared = detector._prepare_incidents([first, second])

    assert prepared == [second]


def test_sys_id_normalization_prevents_duplicates(
    detector,
):

    first = make_incident(
        1,
        sys_id=" INCIDENT01 ",
    )

    second = make_incident(
        2,
        sys_id="incident01",
    )

    assert detector._prepare_incidents([first, second]) == [second]


def test_empty_text_builder_output_excludes_incident(
    orchestrator,
):

    text_builder = Mock(spec=IncidentTextBuilder)
    text_builder.build.return_value = ""

    detector = HybridIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
        text_builder=text_builder,
    )

    assert detector._prepare_incidents([make_incident(1)]) == []


def test_invalid_records_do_not_satisfy_minimum_threshold(
    detector,
    orchestrator,
):

    incidents = [make_incident(index) for index in range(1, 5)]

    incidents.append(make_incident(5, sys_id=None))

    assert detector.detect_patterns(incidents) == []

    orchestrator.embed.assert_not_called()


# ============================================================
# Embedding Generation and Alignment
# ============================================================


def test_embedding_orchestrator_receives_prepared_text(
    detector,
    orchestrator,
    five_related_incidents,
):

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    detector.detect_patterns(five_related_incidents)

    expected_texts = IncidentTextBuilder().build_batch(five_related_incidents)

    orchestrator.embed.assert_called_once_with(expected_texts)


def test_embedding_input_preserves_sorted_incident_order(
    detector,
    orchestrator,
):

    incidents = [
        make_incident(
            index,
            short_description=f"Database timeout incident {index}",
        )
        for index in [5, 3, 1, 4, 2]
    ]

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    detector.detect_patterns(incidents)

    expected_incidents = sorted(
        incidents,
        key=lambda incident: incident["sys_id"],
    )

    expected_texts = IncidentTextBuilder().build_batch(expected_incidents)

    orchestrator.embed.assert_called_once_with(expected_texts)


def test_invalid_and_duplicate_records_are_not_embedded(
    detector,
    orchestrator,
    five_related_incidents,
):

    incidents = (
        five_related_incidents + [make_incident(1)] + [make_incident(6, sys_id=None)]
    )

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    detector.detect_patterns(incidents)

    texts = orchestrator.embed.call_args.args[0]

    assert len(texts) == 5


@pytest.mark.parametrize(
    "embedding_count",
    [0, 1, 4, 6, 10],
)
def test_embedding_count_mismatch_is_rejected(
    detector,
    orchestrator,
    five_related_incidents,
    embedding_count,
):

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(embedding_count)]
    )

    with pytest.raises(
        ValueError,
        match="Embedding count does not match",
    ):
        detector.detect_patterns(five_related_incidents)


def test_inconsistent_embedding_dimensions_are_rejected(
    detector,
    orchestrator,
    five_related_incidents,
):

    orchestrator.embed.return_value = make_embedding_result(
        [
            [1.0, 0.0],
            [1.0, 0.0, 0.0],
            [1.0, 0.0],
            [1.0, 0.0],
            [1.0, 0.0],
        ]
    )

    with pytest.raises(ValueError):
        detector.detect_patterns(five_related_incidents)


def test_zero_embedding_vector_is_rejected(
    detector,
    orchestrator,
    five_related_incidents,
):

    orchestrator.embed.return_value = make_embedding_result(
        [
            [1.0, 0.0],
            [0.0, 0.0],
            [1.0, 0.0],
            [1.0, 0.0],
            [1.0, 0.0],
        ]
    )

    with pytest.raises(ValueError):
        detector.detect_patterns(five_related_incidents)


def test_embedding_provider_failure_propagates(
    detector,
    orchestrator,
    five_related_incidents,
):

    orchestrator.embed.side_effect = AIProviderUnavailableError()

    with pytest.raises(AIProviderUnavailableError):
        detector.detect_patterns(five_related_incidents)


def test_unexpected_embedding_error_propagates(
    detector,
    orchestrator,
    five_related_incidents,
):

    orchestrator.embed.side_effect = RuntimeError("Unexpected embedding failure")

    with pytest.raises(
        RuntimeError,
        match="Unexpected embedding failure",
    ):
        detector.detect_patterns(five_related_incidents)


# ============================================================
# Model-Specific Configuration
# ============================================================


@pytest.mark.parametrize(
    "provider_name, model_name",
    [
        ("ollama", "nomic-embed-text"),
        ("ollama", "nomic-embed-text:latest"),
        ("gemini", "gemini-embedding-001"),
    ],
)
def test_supported_embedding_models(
    detector,
    orchestrator,
    five_related_incidents,
    provider_name,
    model_name,
):

    orchestrator.embed.return_value = make_embedding_result(
        embeddings=[[1.0, 0.0] for _ in range(5)],
        provider_name=provider_name,
        model_name=model_name,
    )

    patterns = detector.detect_patterns(five_related_incidents)

    assert len(patterns) == 1
    assert len(patterns[0]) == 5


@pytest.mark.parametrize(
    "provider_name, model_name",
    [
        ("ollama", "unknown-model"),
        ("gemini", "unknown-model"),
        ("unknown-provider", "nomic-embed-text"),
    ],
)
def test_unsupported_embedding_models_raise_dedicated_error(
    detector,
    orchestrator,
    five_related_incidents,
    provider_name,
    model_name,
):

    orchestrator.embed.return_value = make_embedding_result(
        embeddings=[[1.0, 0.0] for _ in range(5)],
        provider_name=provider_name,
        model_name=model_name,
    )

    with pytest.raises(UnsupportedSemanticModelError):
        detector.detect_patterns(five_related_incidents)


def test_actual_embedding_provider_controls_threshold(
    detector,
    orchestrator,
    five_related_incidents,
):

    # Cosine similarity between these two vectors is 0.80.
    embeddings = [[1.0, 0.0] for _ in range(4)] + [[0.8, 0.6]]

    orchestrator.embed.return_value = make_embedding_result(
        embeddings=embeddings,
        provider_name="ollama",
        model_name="nomic-embed-text",
    )

    ollama_patterns = detector.detect_patterns(five_related_incidents)

    orchestrator.embed.return_value = make_embedding_result(
        embeddings=embeddings,
        provider_name="gemini",
        model_name="gemini-embedding-001",
    )

    gemini_patterns = detector.detect_patterns(five_related_incidents)

    assert len(ollama_patterns) == 1
    assert len(ollama_patterns[0]) == 5

    assert gemini_patterns == []


# ============================================================
# Pairwise Qualification
# ============================================================


def test_identical_incident_pair_qualifies(
    detector,
    similarity_engine,
):

    qualifies, score = detector._evaluate_pair(
        first=make_incident(1),
        second=make_incident(2),
        first_embedding=[1.0, 0.0],
        second_embedding=[1.0, 0.0],
        similarity_engine=similarity_engine,
    )

    assert qualifies is True
    assert score == pytest.approx(1.0)


def test_low_semantic_similarity_rejects_pair(
    detector,
    similarity_engine,
):

    qualifies, score = detector._evaluate_pair(
        first=make_incident(1),
        second=make_incident(2),
        first_embedding=[1.0, 0.0],
        second_embedding=[0.0, 1.0],
        similarity_engine=similarity_engine,
    )

    assert qualifies is False
    assert score == pytest.approx(0.60)


def test_negative_semantic_similarity_rejects_pair(
    detector,
    similarity_engine,
):

    qualifies, score = detector._evaluate_pair(
        first=make_incident(1),
        second=make_incident(2),
        first_embedding=[1.0, 0.0],
        second_embedding=[-1.0, 0.0],
        similarity_engine=similarity_engine,
    )

    assert qualifies is False
    assert score == pytest.approx(0.60)


def test_high_semantic_similarity_with_unrelated_text_rejected(
    detector,
    similarity_engine,
):

    qualifies, score = detector._evaluate_pair(
        first=make_incident(1),
        second=make_printer_incident(2),
        first_embedding=[1.0, 0.0],
        second_embedding=[1.0, 0.0],
        similarity_engine=similarity_engine,
    )

    assert qualifies is False
    assert score < 0.65


def test_sparse_incident_pair_is_rejected(
    detector,
    similarity_engine,
):

    first = {
        "sys_id": "incident01",
        "short_description": "Database timeout",
    }

    second = {
        "sys_id": "incident02",
        "short_description": "Database timeout",
    }

    qualifies, score = detector._evaluate_pair(
        first=first,
        second=second,
        first_embedding=[1.0, 0.0],
        second_embedding=[1.0, 0.0],
        similarity_engine=similarity_engine,
    )

    assert qualifies is False
    assert score == pytest.approx(0.5125)


def test_blocking_conflict_overrides_hybrid_qualification(
    detector,
    similarity_engine,
):

    first = make_incident(1)

    second = make_incident(
        2,
        category="network",
        subcategory="firewall",
        cmdb_ci="firewall01",
    )

    preliminary_result = similarity_engine.calculate(
        first,
        second,
        1.0,
    )

    conflict_result = IncidentConflictDetector().detect(
        first,
        second,
    )

    # Text and embeddings match strongly, but the
    # metadata conflicts exceed the blocking threshold.

    assert preliminary_result.qualifies is True
    assert conflict_result.conflict_score == pytest.approx(0.55)
    assert conflict_result.has_blocking_conflict is True

    qualifies, score = detector._evaluate_pair(
        first=first,
        second=second,
        first_embedding=[1.0, 0.0],
        second_embedding=[1.0, 0.0],
        similarity_engine=similarity_engine,
    )

    assert qualifies is False
    assert score == pytest.approx(preliminary_result.hybrid_score)


def test_non_blocking_conflict_does_not_reject_pair(
    detector,
    similarity_engine,
):

    first = make_incident(1)

    second = make_incident(
        2,
        assignment_group="application_support",
    )

    qualifies, score = detector._evaluate_pair(
        first=first,
        second=second,
        first_embedding=[1.0, 0.0],
        second_embedding=[1.0, 0.0],
        similarity_engine=similarity_engine,
    )

    assert qualifies is True
    assert score == pytest.approx(0.97)


def test_conflict_detector_not_called_for_unqualified_pair(
    orchestrator,
    similarity_engine,
):

    conflict_detector = Mock(spec=IncidentConflictDetector)

    detector = HybridIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
        conflict_detector=conflict_detector,
    )

    qualifies, _ = detector._evaluate_pair(
        first=make_incident(1),
        second=make_incident(2),
        first_embedding=[1.0, 0.0],
        second_embedding=[0.0, 1.0],
        similarity_engine=similarity_engine,
    )

    assert qualifies is False

    conflict_detector.detect.assert_not_called()


# ============================================================
# Recurring Pattern Detection
# ============================================================


def test_two_independent_recurring_patterns(
    detector,
    orchestrator,
):

    database_incidents = [make_incident(index) for index in range(1, 6)]

    printer_incidents = [make_printer_incident(index) for index in range(6, 11)]

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)] + [[0.0, 1.0] for _ in range(5)]
    )

    patterns = detector.detect_patterns(database_incidents + printer_incidents)

    assert len(patterns) == 2

    assert patterns[0] == database_incidents
    assert patterns[1] == printer_incidents


def test_related_pattern_with_unrelated_incident(
    detector,
    orchestrator,
    five_related_incidents,
):

    incidents = five_related_incidents + [make_printer_incident(6)]

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)] + [[0.0, 1.0]]
    )

    patterns = detector.detect_patterns(incidents)

    assert len(patterns) == 1
    assert patterns[0] == five_related_incidents


def test_two_small_clusters_do_not_form_recurring_pattern(
    detector,
    orchestrator,
):

    incidents = [make_incident(index) for index in range(1, 5)] + [
        make_printer_incident(index) for index in range(5, 9)
    ]

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(4)] + [[0.0, 1.0] for _ in range(4)]
    )

    assert detector.detect_patterns(incidents) == []


def test_five_orthogonal_embeddings_produce_no_pattern(
    detector,
    orchestrator,
    five_related_incidents,
):

    embeddings = [
        [1.0 if row == column else 0.0 for column in range(5)] for row in range(5)
    ]

    orchestrator.embed.return_value = make_embedding_result(embeddings)

    assert detector.detect_patterns(five_related_incidents) == []


def test_conflicting_incident_cannot_complete_cluster(
    detector,
    orchestrator,
):

    incidents = [make_incident(index) for index in range(1, 5)]

    incidents.append(
        make_incident(
            5,
            category="network",
            subcategory="firewall",
            cmdb_ci="firewall01",
        )
    )

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    assert detector.detect_patterns(incidents) == []


def test_varied_short_descriptions_form_recurring_pattern(
    detector,
    orchestrator,
):

    descriptions = [
        "Database connection pool exhausted",
        "Database connection timeout",
        "Payment API database connection failure",
        "Reporting queries exhausting database connections",
        "Production database connection pool unavailable",
    ]

    incidents = [
        make_incident(
            index,
            short_description=description,
        )
        for index, description in enumerate(
            descriptions,
            start=1,
        )
    ]

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    patterns = detector.detect_patterns(incidents)

    assert len(patterns) == 1
    assert len(patterns[0]) == 5


def test_identical_embeddings_do_not_merge_unrelated_groups(
    detector,
    orchestrator,
):

    database_incidents = [make_incident(index) for index in range(1, 6)]

    printer_incidents = [make_printer_incident(index) for index in range(6, 11)]

    # Simulate misleading semantic similarity.

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(10)]
    )

    patterns = detector.detect_patterns(database_incidents + printer_incidents)

    assert len(patterns) == 2
    assert patterns[0] == database_incidents
    assert patterns[1] == printer_incidents


# ============================================================
# Complete Pairwise Clustering
# ============================================================


def test_transitive_similarity_chain_is_not_merged(
    detector,
    orchestrator,
    five_related_incidents,
):

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    def evaluate_pair(
        first,
        second,
        **kwargs,
    ):

        first_index = int(first["sys_id"], 16)
        second_index = int(second["sys_id"], 16)

        # Adjacent incidents qualify, but non-adjacent
        # incidents do not.

        if abs(first_index - second_index) == 1:
            return True, 0.85

        return False, 0.30

    with patch.object(
        detector,
        "_evaluate_pair",
        side_effect=evaluate_pair,
    ):

        patterns = detector.detect_patterns(five_related_incidents)

    assert patterns == []


def test_every_pair_is_evaluated_for_complete_cluster(
    detector,
    orchestrator,
    five_related_incidents,
):

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    with patch.object(
        detector,
        "_evaluate_pair",
        wraps=detector._evaluate_pair,
    ) as evaluate_pair:

        patterns = detector.detect_patterns(five_related_incidents)

    assert len(patterns) == 1

    # Five incidents contain 5 * 4 / 2 = 10 pairs.

    assert evaluate_pair.call_count == 10


def test_single_incompatible_pair_prevents_full_cluster(
    detector,
    orchestrator,
    five_related_incidents,
):

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    def evaluate_pair(
        first,
        second,
        **kwargs,
    ):

        pair = {
            int(first["sys_id"], 16),
            int(second["sys_id"], 16),
        }

        if pair == {1, 5}:
            return False, 0.30

        return True, 0.90

    with patch.object(
        detector,
        "_evaluate_pair",
        side_effect=evaluate_pair,
    ):

        patterns = detector.detect_patterns(five_related_incidents)

    assert patterns == []


def test_best_average_similarity_cluster_is_selected(
    detector,
    similarity_engine,
):

    incidents = [make_incident(index) for index in range(1, 4)]

    embeddings = [[1.0, 0.0] for _ in incidents]

    def evaluate_pair(
        first,
        second,
        **kwargs,
    ):

        pair = {
            int(first["sys_id"], 16),
            int(second["sys_id"], 16),
        }

        scores = {
            frozenset({1, 2}): (False, 0.30),
            frozenset({1, 3}): (True, 0.70),
            frozenset({2, 3}): (True, 0.90),
        }

        return scores[frozenset(pair)]

    with patch.object(
        detector,
        "_evaluate_pair",
        side_effect=evaluate_pair,
    ):

        clusters = detector._build_clusters(
            incidents=incidents,
            embeddings=embeddings,
            similarity_engine=similarity_engine,
        )

    assert clusters == [[0], [1, 2]]


def test_equal_cluster_scores_use_first_eligible_cluster(
    detector,
    similarity_engine,
):

    incidents = [make_incident(index) for index in range(1, 4)]

    embeddings = [[1.0, 0.0] for _ in incidents]

    def evaluate_pair(
        first,
        second,
        **kwargs,
    ):

        pair = {
            int(first["sys_id"], 16),
            int(second["sys_id"], 16),
        }

        if pair == {1, 2}:
            return False, 0.30

        return True, 0.85

    with patch.object(
        detector,
        "_evaluate_pair",
        side_effect=evaluate_pair,
    ):

        clusters = detector._build_clusters(
            incidents=incidents,
            embeddings=embeddings,
            similarity_engine=similarity_engine,
        )

    assert clusters == [[0, 2], [1]]


def test_empty_cluster_input_returns_empty_list(
    detector,
    similarity_engine,
):

    clusters = detector._build_clusters(
        incidents=[],
        embeddings=[],
        similarity_engine=similarity_engine,
    )

    assert clusters == []


def test_single_incident_creates_singleton_cluster(
    detector,
    similarity_engine,
):

    clusters = detector._build_clusters(
        incidents=[make_incident(1)],
        embeddings=[[1.0, 0.0]],
        similarity_engine=similarity_engine,
    )

    assert clusters == [[0]]


# ============================================================
# Custom Configuration
# ============================================================


def test_custom_higher_similarity_threshold_rejects_pattern(
    orchestrator,
    five_related_incidents,
):

    detector = HybridIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
        hybrid_config=HybridSimilarityConfig(
            similarity_threshold=0.99,
        ),
    )

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(4)] + [[0.8, 0.6]]
    )

    assert detector.detect_patterns(five_related_incidents) == []


def test_custom_conflict_detector_is_respected(
    orchestrator,
):

    detector = HybridIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
        conflict_detector=IncidentConflictDetector(
            conflict_threshold=0.05,
        ),
    )

    incidents = [make_incident(index) for index in range(1, 5)]

    incidents.append(
        make_incident(
            5,
            assignment_group="application_support",
        )
    )

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    assert detector.detect_patterns(incidents) == []


def test_custom_text_builder_is_used(
    orchestrator,
    five_related_incidents,
):

    text_builder = Mock(spec=IncidentTextBuilder)

    text_builder.build.return_value = "Prepared incident"

    text_builder.build_batch.return_value = [
        f"Prepared incident {index}" for index in range(5)
    ]

    detector = HybridIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
        text_builder=text_builder,
    )

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    patterns = detector.detect_patterns(five_related_incidents)

    assert len(patterns) == 1

    assert text_builder.build.call_count == 5

    text_builder.build_batch.assert_called_once_with(five_related_incidents)

    orchestrator.embed.assert_called_once_with(text_builder.build_batch.return_value)


# ============================================================
# Determinism and Input Immutability
# ============================================================


def test_reversed_input_order_produces_same_patterns(
    detector,
    orchestrator,
    five_related_incidents,
):

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    forward = detector.detect_patterns(five_related_incidents)

    reverse = detector.detect_patterns(list(reversed(five_related_incidents)))

    assert get_pattern_ids(forward) == get_pattern_ids(reverse)


def test_repeated_detection_produces_same_patterns(
    detector,
    orchestrator,
    five_related_incidents,
):

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    first = detector.detect_patterns(five_related_incidents)

    second = detector.detect_patterns(five_related_incidents)

    assert first == second


def test_detection_does_not_modify_input_incidents(
    detector,
    orchestrator,
    five_related_incidents,
):

    original = deepcopy(five_related_incidents)

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    detector.detect_patterns(five_related_incidents)

    assert five_related_incidents == original


def test_detection_does_not_modify_input_order(
    detector,
    orchestrator,
    five_related_incidents,
):

    incidents = list(reversed(five_related_incidents))

    original = deepcopy(incidents)

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)]
    )

    detector.detect_patterns(incidents)

    assert incidents == original


def test_incident_cannot_appear_in_multiple_patterns(
    detector,
    orchestrator,
):

    incidents = [make_incident(index) for index in range(1, 6)] + [
        make_printer_incident(index) for index in range(6, 11)
    ]

    orchestrator.embed.return_value = make_embedding_result(
        [[1.0, 0.0] for _ in range(5)] + [[0.0, 1.0] for _ in range(5)]
    )

    patterns = detector.detect_patterns(incidents)

    assert len(patterns) == 2

    ids = [incident["sys_id"] for pattern in patterns for incident in pattern]

    assert len(ids) == 10
    assert len(ids) == len(set(ids))
