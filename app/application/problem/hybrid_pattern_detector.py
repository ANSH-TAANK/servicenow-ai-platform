
"""
Hybrid Incident Pattern Detector

Purpose:
- Prepare historical incidents for semantic analysis.
- Generate incident embeddings in batches.
- Resolve model-specific similarity configuration.
- Combine semantic and deterministic evidence.
- Reject pairs with blocking conflicts.
- Build conservative recurring incident clusters.

This component does not modify ServiceNow records.
"""

from app.application.problem.embedding_orchestrator import (
    EmbeddingOrchestrator,
)
from app.application.problem.hybrid_similarity import (
    HybridSimilarityEngine,
)
from app.application.problem.hybrid_similarity_config import (
    HybridSimilarityConfig,
    get_semantic_similarity_config,
)
from app.application.problem.incident_conflict_detector import (
    IncidentConflictDetector,
)
from app.application.problem.incident_text_builder import (
    IncidentTextBuilder,
)
from app.application.problem.pattern_detector import (
    IncidentPatternDetector,
)
from app.application.problem.semantic_similarity import (
    cosine_similarity,
)
from app.core.logging import get_logger


logger = get_logger(__name__)


class HybridIncidentPatternDetector:
    """Detect recurring incidents using hybrid similarity."""

    def __init__(
        self,
        embedding_orchestrator: EmbeddingOrchestrator,
        hybrid_config: HybridSimilarityConfig | None = None,
        text_builder: IncidentTextBuilder | None = None,
        conflict_detector: IncidentConflictDetector | None = None,
    ) -> None:

        self._embedding_orchestrator = embedding_orchestrator

        self._hybrid_config = (
            hybrid_config
            if hybrid_config is not None
            else HybridSimilarityConfig()
        )

        self._text_builder = (
            text_builder
            if text_builder is not None
            else IncidentTextBuilder()
        )

        self._conflict_detector = (
            conflict_detector
            if conflict_detector is not None
            else IncidentConflictDetector()
        )

    # --------------------------------------------------------
    # Incident Preparation
    # --------------------------------------------------------

    def _prepare_incidents(
        self,
        incidents: list[dict],
    ) -> list[dict]:
        """Deduplicate and consistently order incidents."""

        unique_incidents: dict[str, dict] = {}

        for incident in incidents:

            sys_id = (
                IncidentPatternDetector._get_reference_value(
                    incident.get("sys_id")
                )
            )

            if not sys_id:
                continue

            short_description = incident.get(
                "short_description"
            )

            if not isinstance(short_description, str):
                continue

            if not IncidentPatternDetector._normalize_text(
                short_description
            ):
                continue

            if not self._text_builder.build(incident):
                continue

            unique_incidents[sys_id] = incident

        return [
            unique_incidents[sys_id]
            for sys_id in sorted(unique_incidents)
        ]

    # --------------------------------------------------------
    # Pairwise Incident Evaluation
    # --------------------------------------------------------

    def _evaluate_pair(
        self,
        first: dict,
        second: dict,
        first_embedding: list[float],
        second_embedding: list[float],
        similarity_engine: HybridSimilarityEngine,
    ) -> tuple[bool, float]:
        """Evaluate whether an incident pair can be clustered."""

        semantic_score = cosine_similarity(
            first_embedding,
            second_embedding,
        )

        similarity_result = similarity_engine.calculate(
            first=first,
            second=second,
            semantic_score=semantic_score,
        )

        if not similarity_result.qualifies:
            return False, similarity_result.hybrid_score

        conflict_result = self._conflict_detector.detect(
            first,
            second,
        )

        if conflict_result.has_blocking_conflict:
            return False, similarity_result.hybrid_score

        return True, similarity_result.hybrid_score

    # --------------------------------------------------------
    # Conservative Incident Clustering
    # --------------------------------------------------------

    def _build_clusters(
        self,
        incidents: list[dict],
        embeddings: list[list[float]],
        similarity_engine: HybridSimilarityEngine,
    ) -> list[list[int]]:
        """Build clusters using complete pairwise qualification."""

        clusters: list[list[int]] = []

        for incident_index, incident in enumerate(incidents):

            best_cluster: list[int] | None = None
            best_score = -1.0

            for cluster in clusters:

                scores: list[float] = []

                qualifies_for_cluster = True

                for member_index in cluster:

                    qualifies, score = self._evaluate_pair(
                        first=incident,
                        second=incidents[member_index],
                        first_embedding=embeddings[
                            incident_index
                        ],
                        second_embedding=embeddings[
                            member_index
                        ],
                        similarity_engine=similarity_engine,
                    )

                    # Every pair must qualify.
                    # Reject immediately when any member fails.

                    if not qualifies:

                        qualifies_for_cluster = False
                        break

                    scores.append(score)

                if not qualifies_for_cluster:
                    continue

                average_score = sum(scores) / len(scores)

                if average_score > best_score:

                    best_score = average_score
                    best_cluster = cluster

            if best_cluster is None:

                clusters.append(
                    [incident_index]
                )

            else:

                best_cluster.append(
                    incident_index
                )

        return clusters

    # --------------------------------------------------------
    # Hybrid Pattern Detection
    # --------------------------------------------------------

    def detect_patterns(
        self,
        incidents: list[dict],
        minimum_incidents: int = 5,
    ) -> list[list[dict]]:
        """Identify recurring incident clusters."""

        if (
            isinstance(minimum_incidents, bool)
            or not isinstance(minimum_incidents, int)
            or minimum_incidents < 5
        ):
            raise ValueError(
                "Minimum incident threshold must be "
                "an integer of at least 5."
            )

        ordered_incidents = self._prepare_incidents(
            incidents
        )

        # Avoid unnecessary embedding requests when there
        # are insufficient eligible supporting incidents.

        if len(ordered_incidents) < minimum_incidents:

            logger.info(
                "Hybrid pattern detection skipped. "
                "Eligible incidents: %s, Required: %s.",
                len(ordered_incidents),
                minimum_incidents,
            )

            return []

        # Preserve incident-to-embedding alignment.

        texts = self._text_builder.build_batch(
            ordered_incidents
        )

        embedding_result = (
            self._embedding_orchestrator.embed(texts)
        )

        embeddings = embedding_result.embeddings

        if len(embeddings) != len(ordered_incidents):

            raise ValueError(
                "Embedding count does not match "
                "the number of prepared incidents."
            )

        # Resolve thresholds using the provider and model
        # that actually generated the complete batch.

        semantic_config = (
            get_semantic_similarity_config(
                provider_name=(
                    embedding_result.provider_name
                ),
                model_name=(
                    embedding_result.model_name
                ),
            )
        )

        similarity_engine = HybridSimilarityEngine(
            semantic_config=semantic_config,
            hybrid_config=self._hybrid_config,
        )

        logger.info(
            "Starting hybrid incident clustering. "
            "Provider: %s, Model: %s, Incidents: %s.",
            embedding_result.provider_name,
            embedding_result.model_name,
            len(ordered_incidents),
        )

        clusters = self._build_clusters(
            incidents=ordered_incidents,
            embeddings=embeddings,
            similarity_engine=similarity_engine,
        )

        recurring_patterns = [
            [
                ordered_incidents[index]
                for index in cluster
            ]
            for cluster in clusters
            if len(cluster) >= minimum_incidents
        ]

        logger.info(
            "Hybrid pattern detection completed. "
            "Incidents: %s, Clusters: %s, "
            "Recurring patterns: %s.",
            len(ordered_incidents),
            len(clusters),
            len(recurring_patterns),
        )

        return recurring_patterns
