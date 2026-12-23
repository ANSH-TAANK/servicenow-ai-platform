"""
Multi-view Semantic Similarity Calibration

Purpose:
- Evaluate actual Gemini and Ollama embeddings.
- Calibrate context and resolution similarity thresholds.
- Measure pairwise and cluster-level accuracy.
- Preserve existing conflict safeguards.
- Validate selected training configurations on holdout data.
- Reuse embeddings and cached pairwise scores.

This module only uses synthetic incident datasets.
No ServiceNow records are read or modified.
"""

import runpy
from dataclasses import dataclass, replace
from itertools import combinations, product
from pathlib import Path
from statistics import median

from app.application.problem.embedding_orchestrator import EmbeddingOrchestrator
from app.application.problem.incident_conflict_detector import IncidentConflictDetector
from app.application.problem.multi_view_pattern_detector import (
    MultiViewEmbeddingBatch,
    MultiViewIncidentPatternDetector,
)
from app.application.problem.multi_view_similarity import (
    MultiViewSimilarityConfig,
    MultiViewSimilarityEngine,
)
from app.application.problem.semantic_similarity import cosine_similarity
from app.infrastructure.ai.embedding_factory import get_embedding_providers

# ============================================================
# Reuse Existing Calibration Infrastructure
# ============================================================


context = runpy.run_path(
    str(Path(__file__).with_name("calibrate_hybrid_similarity.py"))
)

build_dataset = context["build_dataset"]

build_holdout_dataset = context["build_holdout_dataset"]

calculate_metrics = context["calculate_metrics"]

evaluate_clusters = context["evaluate_clusters"]


# ============================================================
# Calibration Configuration
# ============================================================


MINIMUM_INCIDENTS = 5

BATCH_SIZE = 16

CONTEXT_THRESHOLDS = [value / 100 for value in range(40, 96, 5)]

RESOLUTION_THRESHOLDS = [value / 100 for value in range(40, 96, 5)]

MISSING_RESOLUTION_THRESHOLDS = [value / 100 for value in range(45, 101, 5)]


# ============================================================
# Cached Pair Evidence
# ============================================================


@dataclass(frozen=True)
class PairEvidence:

    first_id: str

    second_id: str

    context_score: float

    resolution_score: float | None

    blocking_conflict: bool

    related: bool


# ============================================================
# Pairwise Score Preparation
# ============================================================


def build_pair_evidence(
    batch,
    labels,
):

    conflict_detector = IncidentConflictDetector()

    pairs = []

    for first, second in combinations(
        batch.incidents,
        2,
    ):

        first_id = first.incident["sys_id"]

        second_id = second.incident["sys_id"]

        context_score = cosine_similarity(
            first.context_embedding,
            second.context_embedding,
        )

        resolution_score = None

        if (
            first.resolution_embedding is not None
            and second.resolution_embedding is not None
        ):

            resolution_score = cosine_similarity(
                first.resolution_embedding,
                second.resolution_embedding,
            )

        conflict = conflict_detector.detect(
            first.incident,
            second.incident,
        )

        pairs.append(
            PairEvidence(
                first_id=first_id,
                second_id=second_id,
                context_score=context_score,
                resolution_score=resolution_score,
                blocking_conflict=(conflict.has_blocking_conflict),
                related=(labels[first_id] == labels[second_id]),
            )
        )

    return pairs


# ============================================================
# Cached Calibration Detector
# ============================================================


class CachedCalibrationDetector(MultiViewIncidentPatternDetector):
    """
    Reuse precomputed pair decisions while preserving the
    production detector's clustering algorithm.
    """

    def __init__(
        self,
        *,
        decisions,
        orchestrator,
        batch,
        config,
    ):

        super().__init__(
            embedding_orchestrator=orchestrator,
            model_configs={
                (
                    batch.provider_name,
                    batch.model_name,
                ): config,
            },
        )

        self._decisions = decisions

    def _evaluate_pair(
        self,
        first,
        second,
        similarity_engine,
    ):

        key = tuple(
            sorted(
                (
                    first.incident["sys_id"],
                    second.incident["sys_id"],
                )
            )
        )

        return self._decisions[key]


# ============================================================
# Acceptance Criteria
# ============================================================


def meets_acceptance(
    pair_metrics,
    cluster_metrics,
):

    return (
        pair_metrics["precision"] >= 0.95
        and pair_metrics["recall"] >= 0.80
        and cluster_metrics["precision"] >= 0.95
        and cluster_metrics["recall"] >= 0.80
        and cluster_metrics["mixed_clusters"] == 0
        and cluster_metrics["incorrectly_clustered_independent_incidents"] == 0
        and cluster_metrics["pure_groups_detected"]
        == cluster_metrics["expected_groups"]
    )


# ============================================================
# Evaluate One Configuration
# ============================================================


def evaluate_configuration(
    *,
    orchestrator,
    batch,
    labels,
    pairs,
    config,
):

    engine = MultiViewSimilarityEngine(config=config)

    decisions = {}

    actual = []

    predicted = []

    for pair in pairs:

        similarity = engine.calculate(
            context_score=pair.context_score,
            resolution_score=pair.resolution_score,
        )

        qualifies = similarity.qualifies and not pair.blocking_conflict

        key = tuple(
            sorted(
                (
                    pair.first_id,
                    pair.second_id,
                )
            )
        )

        decisions[key] = (
            qualifies,
            similarity.ranking_score,
        )

        actual.append(pair.related)

        predicted.append(qualifies)

    pair_metrics = calculate_metrics(
        actual,
        predicted,
    )

    detector = CachedCalibrationDetector(
        decisions=decisions,
        orchestrator=orchestrator,
        batch=batch,
        config=config,
    )

    clusters = detector.detect_prepared_patterns(
        batch=batch,
        minimum_incidents=MINIMUM_INCIDENTS,
    )

    incidents = [item.incident for item in batch.incidents]

    cluster_metrics = evaluate_clusters(
        incidents,
        labels,
        clusters,
    )

    return {
        "config": config,
        "pairs": pair_metrics,
        "clusters": cluster_metrics,
        "patterns": clusters,
        "accepted": meets_acceptance(
            pair_metrics,
            cluster_metrics,
        ),
    }


# ============================================================
# Configuration Ranking
# ============================================================


def rank_configuration(result):

    clusters = result["clusters"]

    pairs = result["pairs"]

    config = result["config"]

    safe_clusters = (
        clusters["mixed_clusters"] == 0
        and clusters["incorrectly_clustered_independent_incidents"] == 0
    )

    return (
        result["accepted"],
        safe_clusters,
        clusters["pure_groups_detected"],
        clusters["f1"],
        pairs["precision"],
        pairs["recall"],
        config.context_threshold
        + config.resolution_threshold
        + config.missing_resolution_context_threshold,
    )


# ============================================================
# Training Grid Search
# ============================================================


def calibrate_training_dataset(
    *,
    orchestrator,
    batch,
    labels,
    pairs,
):

    best = None

    evaluated = 0

    accepted = 0

    for (
        context_threshold,
        resolution_threshold,
        missing_threshold,
    ) in product(
        CONTEXT_THRESHOLDS,
        RESOLUTION_THRESHOLDS,
        MISSING_RESOLUTION_THRESHOLDS,
    ):

        # Missing resolution requires a stronger
        # context similarity threshold.

        if missing_threshold <= context_threshold:
            continue

        config = MultiViewSimilarityConfig(
            context_threshold=context_threshold,
            resolution_threshold=resolution_threshold,
            missing_resolution_context_threshold=(missing_threshold),
        )

        result = evaluate_configuration(
            orchestrator=orchestrator,
            batch=batch,
            labels=labels,
            pairs=pairs,
            config=config,
        )

        evaluated += 1

        accepted += int(result["accepted"])

        if best is None or rank_configuration(result) > rank_configuration(best):
            best = result

    assert best is not None

    print("\nTRAINING GRID SEARCH")

    print("Configurations evaluated:", evaluated)

    print("Configurations accepted:", accepted)

    return best


# ============================================================
# Diagnostic Score Distributions
# ============================================================


def print_score_distributions(pairs):

    print("\nPAIR SCORE DISTRIBUTIONS")

    for title, related in (
        ("RELATED", True),
        ("UNRELATED", False),
    ):

        selected = [pair for pair in pairs if pair.related is related]

        context_scores = [pair.context_score for pair in selected]

        resolution_scores = [
            pair.resolution_score
            for pair in selected
            if pair.resolution_score is not None
        ]

        print(f"\n{title} PAIRS: {len(selected)}")

        if context_scores:

            print(
                "Context:",
                f"min={min(context_scores):.4f}",
                f"median={median(context_scores):.4f}",
                f"max={max(context_scores):.4f}",
            )

        if resolution_scores:

            print(
                "Resolution:",
                f"min={min(resolution_scores):.4f}",
                f"median={median(resolution_scores):.4f}",
                f"max={max(resolution_scores):.4f}",
            )

        print(
            "Pairs without comparable resolution:",
            len(selected) - len(resolution_scores),
        )

        print(
            "Blocking conflicts:",
            sum(pair.blocking_conflict for pair in selected),
        )


# ============================================================
# Result Reporting
# ============================================================


def print_result(
    title,
    result,
    labels,
):

    config = result["config"]

    pairs = result["pairs"]

    clusters = result["clusters"]

    print("\n" + "=" * 70)

    print(title)

    print("=" * 70)

    print(
        "Context threshold:",
        config.context_threshold,
    )

    print(
        "Resolution threshold:",
        config.resolution_threshold,
    )

    print(
        "Missing resolution context threshold:",
        config.missing_resolution_context_threshold,
    )

    print("\nPAIRWISE METRICS")

    for key in (
        "precision",
        "recall",
        "f1",
        "tp",
        "fp",
        "fn",
        "tn",
    ):
        print(f"{key}: {pairs[key]}")

    print("\nCLUSTER METRICS")

    for key in (
        "precision",
        "recall",
        "f1",
        "clusters",
        "expected_groups",
        "pure_groups_detected",
        "mixed_clusters",
        "missed_recurring_incidents",
        "incorrectly_clustered_independent_incidents",
    ):
        print(f"{key}: {clusters[key]}")

    print("\nDETECTED CLUSTERS")

    for index, cluster in enumerate(
        result["patterns"],
        start=1,
    ):

        group_labels = sorted({labels[item["sys_id"]] for item in cluster})

        print(f"Cluster {index}: " f"size={len(cluster)}, " f"groups={group_labels}")

    print(
        "\nACCEPTANCE:",
        "PASSED" if result["accepted"] else "FAILED",
    )


# ============================================================
# Sparse Metadata Stress Dataset
# ============================================================


def build_sparse_batch(
    batch: MultiViewEmbeddingBatch,
) -> MultiViewEmbeddingBatch:

    modified_incidents = []

    for index, item in enumerate(batch.incidents):

        incident = dict(item.incident)

        incident.pop("subcategory", None)
        incident.pop("cmdb_ci", None)
        incident.pop("business_service", None)

        if index % 3 == 1:

            incident["assignment_group"] = "service_desk"

        if index % 3 == 2:

            incident["category"] = (
                "software" if incident.get("category") == "network" else "network"
            )

        modified_incidents.append(
            replace(
                item,
                incident=incident,
            )
        )

    return replace(
        batch,
        incidents=tuple(modified_incidents),
    )


# ============================================================
# Verify Cached Calibration Matches Actual Detector
# ============================================================


def verify_detector_equivalence(
    orchestrator,
    batch,
    result,
):

    detector = MultiViewIncidentPatternDetector(
        embedding_orchestrator=orchestrator,
        model_configs={
            (
                batch.provider_name,
                batch.model_name,
            ): result["config"],
        },
    )

    actual_patterns = detector.detect_prepared_patterns(
        batch,
        minimum_incidents=MINIMUM_INCIDENTS,
    )

    expected_ids = [
        [item["sys_id"] for item in cluster] for cluster in result["patterns"]
    ]

    actual_ids = [[item["sys_id"] for item in cluster] for cluster in actual_patterns]

    assert actual_ids == expected_ids, (
        "Cached calibration does not match " "the actual detector."
    )

    print("Actual detector equivalence: VERIFIED")


# ============================================================
# Main Calibration Workflow
# ============================================================


def main():

    training_incidents, training_labels = build_dataset()

    holdout_incidents, holdout_labels = build_holdout_dataset()

    providers = get_embedding_providers()

    if not providers:
        raise RuntimeError("No embedding providers available.")

    summaries = []

    for provider in providers:

        print("\n" + "=" * 70)

        print("PROVIDER:", provider.provider_name)

        print("MODEL:", provider.model_name)

        print("=" * 70)

        # Evaluate providers independently.
        # No cross-provider fallback during calibration.

        orchestrator = EmbeddingOrchestrator(
            providers=[provider],
            batch_size=BATCH_SIZE,
        )

        preparer = MultiViewIncidentPatternDetector(
            embedding_orchestrator=orchestrator,
            model_configs={},
        )

        # ----------------------------------------------------
        # Training
        # ----------------------------------------------------

        try:

            training_batch = preparer.prepare_batch(training_incidents)

            holdout_batch = preparer.prepare_batch(holdout_incidents)

        except Exception as exc:

            print(
                "PROVIDER CALIBRATION FAILED:",
                type(exc).__name__,
            )

            summaries.append((provider.provider_name, False))

            continue

        assert training_batch is not None

        assert holdout_batch is not None

        training_pairs = build_pair_evidence(
            training_batch,
            training_labels,
        )

        print("\nTRAINING DATASET")

        print_score_distributions(training_pairs)

        training_result = calibrate_training_dataset(
            orchestrator=orchestrator,
            batch=training_batch,
            labels=training_labels,
            pairs=training_pairs,
        )

        print_result(
            "BEST TRAINING CONFIGURATION",
            training_result,
            training_labels,
        )

        verify_detector_equivalence(
            orchestrator,
            training_batch,
            training_result,
        )

        selected_config = training_result["config"]

        # ----------------------------------------------------
        # Holdout evaluation
        # ----------------------------------------------------

        holdout_pairs = build_pair_evidence(
            holdout_batch,
            holdout_labels,
        )

        print("\nHOLDOUT DATASET")

        print_score_distributions(holdout_pairs)

        holdout_result = evaluate_configuration(
            orchestrator=orchestrator,
            batch=holdout_batch,
            labels=holdout_labels,
            pairs=holdout_pairs,
            config=selected_config,
        )

        print_result(
            "HOLDOUT VALIDATION",
            holdout_result,
            holdout_labels,
        )

        verify_detector_equivalence(
            orchestrator,
            holdout_batch,
            holdout_result,
        )

        # ----------------------------------------------------
        # Sparse metadata stress evaluation
        # ----------------------------------------------------

        sparse_batch = build_sparse_batch(holdout_batch)

        sparse_pairs = build_pair_evidence(
            sparse_batch,
            holdout_labels,
        )

        print("\nSPARSE METADATA DATASET")

        print_score_distributions(sparse_pairs)

        sparse_result = evaluate_configuration(
            orchestrator=orchestrator,
            batch=sparse_batch,
            labels=holdout_labels,
            pairs=sparse_pairs,
            config=selected_config,
        )

        print_result(
            "SPARSE METADATA VALIDATION",
            sparse_result,
            holdout_labels,
        )

        verify_detector_equivalence(
            orchestrator,
            sparse_batch,
            sparse_result,
        )

        accepted = (
            training_result["accepted"]
            and holdout_result["accepted"]
            and sparse_result["accepted"]
        )

        summaries.append((provider.provider_name, accepted))

        print(
            "\nPROVIDER ACCEPTANCE:",
            "PASSED" if accepted else "FAILED",
        )

    print("\n" + "=" * 70)

    print("FINAL CALIBRATION SUMMARY")

    print("=" * 70)

    for provider_name, accepted in summaries:

        print(
            provider_name,
            "PASSED" if accepted else "FAILED",
        )

    print("\nNo production configuration was changed.")

    print("No ServiceNow records were read or modified.")

    print("Further independent validation is required.")


if __name__ == "__main__":

    main()
