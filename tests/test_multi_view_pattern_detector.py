"""
Multi-view Incident Pattern Detector Tests

Coverage:
- Incident preparation.
- Independent embedding views.
- Missing resolution evidence.
- Model-specific configuration.
- Provider failover.
- Conflict detection.
- Complete pairwise clustering.
- Prepared embedding reuse.
- Embedding response validation.

No external API calls are required.
"""

from copy import deepcopy
from math import sqrt
from unittest.mock import Mock

import pytest

from app.application.problem.embedding_orchestrator import (
    EmbeddingOrchestrator,
    EmbeddingResult,
)
from app.application.problem.hybrid_similarity_config import (
    UnsupportedSemanticModelError,
)
from app.application.problem.multi_view_pattern_detector import (
    MultiViewIncidentPatternDetector,
)
from app.application.problem.multi_view_similarity import MultiViewSimilarityConfig

# ============================================================
# Test Helpers
# ============================================================


def make_incident(index, **overrides):

    incident = {
        "sys_id": f"{index:032x}",
        "number": f"INC{index:07d}",
        "short_description": "Database connection failure",
        "description": (
            f"Worker {index} failed due to expired " "database credentials"
        ),
        "close_notes": (
            "Rotated expired database credentials " "and restored connectivity"
        ),
        "category": "database",
        "subcategory": "authentication",
        "cmdb_ci": "production_database",
        "business_service": "order_service",
        "assignment_group": "database_support",
    }

    incident.update(overrides)

    return incident


def make_result(
    embeddings,
    provider_name="gemini",
    model_name="gemini-embedding-001",
):

    return EmbeddingResult(
        provider_name=provider_name,
        model_name=model_name,
        embeddings=embeddings,
    )


def set_embeddings(orchestrator, embeddings, **kwargs):

    orchestrator.embed.side_effect = None

    orchestrator.embed.return_value = make_result(
        embeddings,
        **kwargs,
    )


def cluster_ids(patterns):

    return [[item["sys_id"] for item in cluster] for cluster in patterns]


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def config():

    return MultiViewSimilarityConfig(
        context_threshold=0.75,
        resolution_threshold=0.75,
        missing_resolution_context_threshold=0.90,
    )


@pytest.fixture
def orchestrator():

    provider = Mock(spec=EmbeddingOrchestrator)

    provider.embed.side_effect = lambda texts: make_result([[1.0, 0.0] for _ in texts])

    return provider


@pytest.fixture
def detector(orchestrator, config):

    return MultiViewIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
        model_configs={
            ("gemini", "gemini-embedding-001"): config,
            ("ollama", "nomic-embed-text"): config,
        },
    )


@pytest.fixture
def incidents():

    return [make_incident(index) for index in range(1, 6)]


# ============================================================
# Minimum Incident Threshold
# ============================================================


@pytest.mark.parametrize(
    "minimum",
    [-1, 0, 1, 2, 3, 4, True, 5.0, None, "5"],
)
def test_invalid_minimum_incidents(
    detector,
    incidents,
    minimum,
):

    with pytest.raises(ValueError):

        detector.detect_patterns(
            incidents,
            minimum_incidents=minimum,
        )


def test_empty_incidents_skip_embeddings(
    detector,
    orchestrator,
):

    assert detector.detect_patterns([]) == []

    orchestrator.embed.assert_not_called()


def test_four_incidents_skip_embeddings(
    detector,
    orchestrator,
    incidents,
):

    assert detector.detect_patterns(incidents[:4]) == []

    orchestrator.embed.assert_not_called()


def test_custom_minimum_incidents(
    detector,
    orchestrator,
    incidents,
):

    assert (
        detector.detect_patterns(
            incidents,
            minimum_incidents=6,
        )
        == []
    )

    orchestrator.embed.assert_not_called()


# ============================================================
# Incident Preparation
# ============================================================


def test_duplicate_incidents_do_not_inflate_count(
    detector,
    orchestrator,
    incidents,
):

    records = incidents[:4] + [deepcopy(incidents[0])]

    assert detector.detect_patterns(records) == []

    orchestrator.embed.assert_not_called()


def test_reference_dictionary_ids_are_deduplicated(
    detector,
    orchestrator,
    incidents,
):

    duplicate = deepcopy(incidents[0])

    duplicate["sys_id"] = {"value": incidents[0]["sys_id"]}

    records = incidents[:4] + [duplicate]

    assert detector.detect_patterns(records) == []

    orchestrator.embed.assert_not_called()


def test_invalid_incidents_are_excluded(
    detector,
    incidents,
):

    records = incidents + [
        make_incident(6, sys_id=None),
        make_incident(7, short_description=""),
        make_incident(8, short_description=None),
        make_incident(9, short_description="!!!"),
    ]

    patterns = detector.detect_patterns(records)

    assert len(patterns) == 1
    assert len(patterns[0]) == 5


def test_incident_order_is_deterministic(
    detector,
    incidents,
):

    first = detector.detect_patterns(incidents)

    second = detector.detect_patterns(list(reversed(incidents)))

    assert cluster_ids(first) == cluster_ids(second)


def test_input_incidents_are_not_modified(
    detector,
    incidents,
):

    original = deepcopy(incidents)

    detector.detect_patterns(incidents)

    assert incidents == original


# ============================================================
# Independent Embedding Views
# ============================================================


def test_context_and_resolution_are_embedded_separately(
    detector,
    orchestrator,
    incidents,
):

    batch = detector.prepare_batch(incidents)

    assert batch is not None

    texts = orchestrator.embed.call_args.args[0]

    assert len(texts) == 10

    assert all("Short description:" in text for text in texts[:5])

    assert all("Resolution notes:" not in text for text in texts[:5])

    assert all(text.startswith("Resolution notes:") for text in texts[5:])

    orchestrator.embed.assert_called_once()


def test_embedding_alignment(
    detector,
    orchestrator,
    incidents,
):

    vectors = [[1.0, float(index)] for index in range(10)]

    set_embeddings(orchestrator, vectors)

    batch = detector.prepare_batch(list(reversed(incidents)))

    assert batch is not None

    for index, item in enumerate(batch.incidents):

        assert item.incident["sys_id"] == (incidents[index]["sys_id"])

        assert item.context_embedding == vectors[index]

        assert item.resolution_embedding == (vectors[index + 5])


@pytest.mark.parametrize(
    "notes",
    [
        None,
        "",
        "   ",
        "N/A",
        "unknown",
        "none",
        "not applicable",
        "...",
        123,
    ],
)
def test_unavailable_resolution_is_not_embedded(
    detector,
    orchestrator,
    incidents,
    notes,
):

    incidents[2]["close_notes"] = notes

    batch = detector.prepare_batch(incidents)

    assert batch is not None

    assert batch.incidents[2].resolution_embedding is None

    texts = orchestrator.embed.call_args.args[0]

    assert len(texts) == 9


def test_sparse_resolution_embedding_alignment(
    detector,
    orchestrator,
    incidents,
):

    incidents[1]["close_notes"] = ""
    incidents[3]["close_notes"] = None

    vectors = [[1.0, float(index)] for index in range(8)]

    set_embeddings(orchestrator, vectors)

    batch = detector.prepare_batch(incidents)

    assert batch is not None

    expected = [
        vectors[5],
        None,
        vectors[6],
        None,
        vectors[7],
    ]

    assert [item.resolution_embedding for item in batch.incidents] == expected


def test_prepared_batch_can_be_reused(
    detector,
    orchestrator,
    incidents,
):

    batch = detector.prepare_batch(incidents)

    assert batch is not None

    first = detector.detect_prepared_patterns(batch)

    second = detector.detect_prepared_patterns(batch)

    assert cluster_ids(first) == cluster_ids(second)

    orchestrator.embed.assert_called_once()


# ============================================================
# Clustering
# ============================================================


def test_five_related_incidents_form_cluster(
    detector,
    incidents,
):

    patterns = detector.detect_patterns(incidents)

    assert len(patterns) == 1

    assert len(patterns[0]) == 5


def test_different_resolution_prevents_cluster(
    detector,
    orchestrator,
    incidents,
):

    vectors = (
        [[1.0, 0.0] for _ in range(5)] + [[1.0, 0.0] for _ in range(4)] + [[0.0, 1.0]]
    )

    set_embeddings(orchestrator, vectors)

    assert detector.detect_patterns(incidents) == []


def test_different_context_prevents_cluster(
    detector,
    orchestrator,
    incidents,
):

    vectors = (
        [[1.0, 0.0] for _ in range(4)] + [[0.0, 1.0]] + [[1.0, 0.0] for _ in range(5)]
    )

    set_embeddings(orchestrator, vectors)

    assert detector.detect_patterns(incidents) == []


def test_two_independent_clusters(
    detector,
    orchestrator,
):

    records = [make_incident(index) for index in range(1, 11)]

    contexts = [[1.0, 0.0] for _ in range(5)] + [[0.0, 1.0] for _ in range(5)]

    resolutions = deepcopy(contexts)

    set_embeddings(
        orchestrator,
        contexts + resolutions,
    )

    patterns = detector.detect_patterns(records)

    assert len(patterns) == 2

    assert [len(cluster) for cluster in patterns] == [5, 5]

    ids = [incident["sys_id"] for cluster in patterns for incident in cluster]

    assert len(ids) == len(set(ids))


def test_transitive_similarity_chain_is_not_merged(
    detector,
    orchestrator,
    incidents,
):

    # 0-degree and 60-degree vectors fail the
    # context threshold, even though both qualify
    # against the intermediate 30-degree vector.

    first = [1.0, 0.0]

    middle = [sqrt(3) / 2, 0.5]

    last = [0.5, sqrt(3) / 2]

    contexts = [
        first,
        middle,
        middle,
        middle,
        last,
    ]

    resolutions = [[1.0, 0.0] for _ in range(5)]

    set_embeddings(
        orchestrator,
        contexts + resolutions,
    )

    assert detector.detect_patterns(incidents) == []


# ============================================================
# Missing Resolution Evidence
# ============================================================


def test_missing_resolution_with_strong_context(
    detector,
    incidents,
):

    incidents[4]["close_notes"] = ""

    patterns = detector.detect_patterns(incidents)

    assert len(patterns) == 1

    assert len(patterns[0]) == 5


def test_missing_resolution_requires_stronger_context(
    detector,
    orchestrator,
    incidents,
):

    incidents[4]["close_notes"] = ""

    contexts = [[1.0, 0.0] for _ in range(4)] + [[0.85, sqrt(1 - 0.85**2)]]

    resolutions = [[1.0, 0.0] for _ in range(4)]

    set_embeddings(
        orchestrator,
        contexts + resolutions,
    )

    assert detector.detect_patterns(incidents) == []


def test_all_resolution_notes_missing(
    detector,
    orchestrator,
    incidents,
):

    for incident in incidents:
        incident["close_notes"] = None

    patterns = detector.detect_patterns(incidents)

    assert len(patterns) == 1

    assert len(patterns[0]) == 5

    texts = orchestrator.embed.call_args.args[0]

    assert len(texts) == 5


# ============================================================
# Conflict Detection
# ============================================================


def test_blocking_metadata_conflict(
    detector,
    incidents,
):

    incidents[4].update(
        {
            "category": "network",
            "subcategory": "dns",
            "cmdb_ci": "dns_server",
            "business_service": "network_service",
        }
    )

    assert detector.detect_patterns(incidents) == []


def test_nonblocking_assignment_group_difference(
    detector,
    incidents,
):

    incidents[4]["assignment_group"] = "service_desk"

    patterns = detector.detect_patterns(incidents)

    assert len(patterns) == 1

    assert len(patterns[0]) == 5


# ============================================================
# Model-Specific Configuration
# ============================================================


def test_actual_provider_configuration_is_used(
    orchestrator,
    incidents,
):

    detector = MultiViewIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
        model_configs={
            (
                "gemini",
                "gemini-embedding-001",
            ): MultiViewSimilarityConfig(
                context_threshold=0.95,
                resolution_threshold=0.75,
                missing_resolution_context_threshold=0.98,
            ),
            (
                "ollama",
                "nomic-embed-text",
            ): MultiViewSimilarityConfig(
                context_threshold=0.75,
                resolution_threshold=0.75,
                missing_resolution_context_threshold=0.90,
            ),
        },
    )

    contexts = [[1.0, 0.0] for _ in range(4)] + [[0.85, sqrt(1 - 0.85**2)]]

    resolutions = [[1.0, 0.0] for _ in range(5)]

    set_embeddings(
        orchestrator,
        contexts + resolutions,
    )

    assert detector.detect_patterns(incidents) == []

    set_embeddings(
        orchestrator,
        contexts + resolutions,
        provider_name="ollama",
        model_name="nomic-embed-text",
    )

    patterns = detector.detect_patterns(incidents)

    assert len(patterns) == 1


def test_unsupported_model_is_rejected(
    detector,
    orchestrator,
    incidents,
):

    set_embeddings(
        orchestrator,
        [[1.0, 0.0] for _ in range(10)],
        model_name="unsupported-model",
    )

    with pytest.raises(UnsupportedSemanticModelError):

        detector.detect_patterns(incidents)


def test_ollama_latest_model_alias(
    detector,
    orchestrator,
    incidents,
):

    set_embeddings(
        orchestrator,
        [[1.0, 0.0] for _ in range(10)],
        provider_name="ollama",
        model_name="nomic-embed-text:latest",
    )

    assert len(detector.detect_patterns(incidents)) == 1


def test_duplicate_normalized_configurations(
    orchestrator,
    config,
):

    with pytest.raises(ValueError):

        MultiViewIncidentPatternDetector(
            embedding_orchestrator=orchestrator,
            model_configs={
                ("ollama", "nomic-embed-text"): config,
                ("OLLAMA", "nomic-embed-text:latest"): config,
            },
        )


# ============================================================
# Provider Failover
# ============================================================


def test_failover_never_mixes_embedding_providers(
    incidents,
    config,
):

    gemini = Mock()
    gemini.provider_name = "gemini"
    gemini.model_name = "gemini-embedding-001"

    # First batch succeeds, second batch fails.

    gemini.embed.side_effect = [
        [[1.0, 0.0] for _ in range(4)],
        RuntimeError("Gemini batch failed"),
    ]

    ollama = Mock()
    ollama.provider_name = "ollama"
    ollama.model_name = "nomic-embed-text"

    ollama.embed.side_effect = lambda texts: [[0.0, 1.0] for _ in texts]

    orchestrator = EmbeddingOrchestrator(
        providers=[gemini, ollama],
        batch_size=4,
    )

    detector = MultiViewIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
        model_configs={
            ("gemini", "gemini-embedding-001"): config,
            ("ollama", "nomic-embed-text"): config,
        },
    )

    batch = detector.prepare_batch(incidents)

    assert batch is not None

    assert batch.provider_name == "ollama"

    assert gemini.embed.call_count == 2

    assert ollama.embed.call_count == 3

    for item in batch.incidents:

        assert item.context_embedding == [0.0, 1.0]

        assert item.resolution_embedding == [0.0, 1.0]


# ============================================================
# Embedding Response Validation
# ============================================================


def test_embedding_count_mismatch(
    detector,
    orchestrator,
    incidents,
):

    set_embeddings(
        orchestrator,
        [[1.0, 0.0] for _ in range(9)],
    )

    with pytest.raises(ValueError):

        detector.detect_patterns(incidents)


@pytest.mark.parametrize(
    "invalid_vector",
    [
        [],
        [0.0, 0.0],
        [1.0],
        [1.0, 0.0, 0.0],
        [float("nan"), 0.0],
        [float("inf"), 0.0],
        [True, False],
        ["1", "0"],
    ],
)
def test_invalid_embedding_vectors(
    detector,
    orchestrator,
    incidents,
    invalid_vector,
):

    vectors = [[1.0, 0.0] for _ in range(9)] + [invalid_vector]

    set_embeddings(orchestrator, vectors)

    with pytest.raises(ValueError):

        detector.detect_patterns(incidents)


def test_embedding_failure_propagates(
    detector,
    orchestrator,
    incidents,
):

    orchestrator.embed.side_effect = RuntimeError("Embedding generation failed")

    with pytest.raises(RuntimeError):

        detector.detect_patterns(incidents)
