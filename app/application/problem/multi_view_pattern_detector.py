"""
Multi-view Incident Pattern Detector

Purpose:
- Prepare independent context and resolution texts.
- Generate embeddings using a shared provider.
- Evaluate multi-view incident similarity.
- Preserve existing conflict validation.
- Build conservative recurring incident clusters.
- Support reusable embedding batches for calibration.

This module DOES NOT:
- Confirm root causes.
- Perform RCA.
- Create or update ServiceNow records.
- Authorize Problem creation.
"""

from collections.abc import Mapping
from dataclasses import dataclass

from app.application.problem.embedding_orchestrator import EmbeddingOrchestrator
from app.application.problem.hybrid_similarity_config import (
    UnsupportedSemanticModelError,
)
from app.application.problem.incident_conflict_detector import IncidentConflictDetector
from app.application.problem.incident_text_builder import IncidentTextBuilder
from app.application.problem.multi_view_similarity import (
    MultiViewSimilarityConfig,
    MultiViewSimilarityEngine,
)
from app.application.problem.pattern_detector import IncidentPatternDetector
from app.application.problem.semantic_similarity import cosine_similarity
from app.core.logging import get_logger

logger = get_logger(__name__)


# ============================================================
# Prepared Incident Embeddings
# ============================================================


@dataclass(frozen=True, slots=True)
class MultiViewIncidentEmbedding:
    """
    Context and optional resolution embeddings for one incident.
    """

    incident: dict

    context_embedding: list[float]

    resolution_embedding: list[float] | None


# ============================================================
# Prepared Embedding Batch
# ============================================================


@dataclass(frozen=True, slots=True)
class MultiViewEmbeddingBatch:
    """
    Embedding batch generated using one provider and model.

    Intended for internal detection and calibration workflows.
    """

    provider_name: str

    model_name: str

    incidents: tuple[MultiViewIncidentEmbedding, ...]


# ============================================================
# Multi-view Incident Pattern Detector
# ============================================================


class MultiViewIncidentPatternDetector:
    """
    Detect recurring historical incidents using independent
    context and resolution semantic similarity.
    """

    def __init__(
        self,
        embedding_orchestrator: EmbeddingOrchestrator,
        model_configs: Mapping[
            tuple[str, str],
            MultiViewSimilarityConfig,
        ],
        conflict_detector: IncidentConflictDetector | None = None,
    ) -> None:

        self._embedding_orchestrator = embedding_orchestrator

        self._model_configs: dict[
            tuple[str, str],
            MultiViewSimilarityConfig,
        ] = {}

        for (provider_name, model_name), config in model_configs.items():

            key = self._normalize_model_key(
                provider_name,
                model_name,
            )

            if key in self._model_configs:
                raise ValueError("Duplicate multi-view model configuration.")

            if not isinstance(config, MultiViewSimilarityConfig):
                raise ValueError("Invalid multi-view similarity configuration.")

            self._model_configs[key] = config

        self._conflict_detector = (
            conflict_detector
            if conflict_detector is not None
            else IncidentConflictDetector()
        )

    # ========================================================
    # Model Configuration
    # ========================================================

    @staticmethod
    def _normalize_model_key(
        provider_name: str,
        model_name: str,
    ) -> tuple[str, str]:
        """Normalize provider and model identifiers."""

        provider_name = provider_name.strip().lower()
        model_name = model_name.strip().lower()

        if not provider_name or not model_name:
            raise ValueError("Provider and model names cannot be empty.")

        if provider_name == "ollama" and model_name == "nomic-embed-text:latest":
            model_name = "nomic-embed-text"

        return provider_name, model_name

    def _get_model_config(
        self,
        provider_name: str,
        model_name: str,
    ) -> MultiViewSimilarityConfig:

        key = self._normalize_model_key(
            provider_name,
            model_name,
        )

        config = self._model_configs.get(key)

        if config is None:
            raise UnsupportedSemanticModelError(
                "No multi-view similarity configuration exists "
                f"for provider '{provider_name}' "
                f"and model '{model_name}'."
            )

        return config

    # ========================================================
    # Minimum Incident Validation
    # ========================================================

    @staticmethod
    def _validate_minimum_incidents(
        minimum_incidents: int,
    ) -> None:

        if (
            isinstance(minimum_incidents, bool)
            or not isinstance(minimum_incidents, int)
            or minimum_incidents < 5
        ):
            raise ValueError(
                "Minimum incident threshold must be " "an integer of at least 5."
            )

    # ========================================================
    # Incident Preparation
    # ========================================================

    def _prepare_incidents(
        self,
        incidents: list[dict],
    ) -> list[dict]:

        unique_incidents: dict[str, dict] = {}

        for incident in incidents:

            if not isinstance(incident, dict):
                continue

            sys_id = IncidentPatternDetector._get_reference_value(
                incident.get("sys_id")
            )

            if not sys_id:
                continue

            short_description = incident.get("short_description")

            if not isinstance(short_description, str):
                continue

            if not IncidentPatternDetector._normalize_text(short_description):
                continue

            unique_incidents[sys_id] = incident

        return [unique_incidents[sys_id] for sys_id in sorted(unique_incidents)]

    # ========================================================
    # Context Text Preparation
    # ========================================================

    @staticmethod
    def _build_context_text(
        incident: dict,
    ) -> str:

        sections = []

        for field, label in (
            ("short_description", "Short description"),
            ("description", "Description"),
        ):

            value = IncidentTextBuilder._normalize_text(incident.get(field))

            if value:
                sections.append(f"{label}: {value}")

        return "\n\n".join(sections)

    # ========================================================
    # Resolution Text Preparation
    # ========================================================

    @staticmethod
    def _build_resolution_text(
        incident: dict,
    ) -> str | None:

        value = IncidentTextBuilder._normalize_text(incident.get("close_notes"))

        if not value:
            return None

        placeholders = {
            "n/a",
            "na",
            "none",
            "unknown",
            "not available",
            "not applicable",
            "no resolution notes",
        }

        if value.casefold() in placeholders:
            return None

        if not IncidentPatternDetector._tokenize(value):
            return None

        return f"Resolution notes: {value}"

    # ========================================================
    # Prepare Multi-view Embedding Batch
    # ========================================================

    def prepare_batch(
        self,
        incidents: list[dict],
        minimum_incidents: int = 5,
    ) -> MultiViewEmbeddingBatch | None:
        """
        Prepare independent context and resolution embeddings.

        Both views are generated within one orchestrator call,
        preventing provider or model mixing during failover.
        """

        self._validate_minimum_incidents(minimum_incidents)

        ordered_incidents = self._prepare_incidents(incidents)

        if len(ordered_incidents) < minimum_incidents:

            logger.info(
                "Multi-view detection skipped. "
                "Eligible incidents: %s, Required: %s.",
                len(ordered_incidents),
                minimum_incidents,
            )

            return None

        # All context texts appear first.

        texts = [self._build_context_text(incident) for incident in ordered_incidents]

        # Resolution texts follow context texts.
        # Preserve their exact index positions.

        resolution_indices: list[int | None] = []

        for incident in ordered_incidents:

            resolution_text = self._build_resolution_text(incident)

            if resolution_text is None:

                resolution_indices.append(None)

            else:

                resolution_indices.append(len(texts))

                texts.append(resolution_text)

        # One complete embedding request.

        result = self._embedding_orchestrator.embed(texts)

        # Reuse existing embedding batch validation.

        EmbeddingOrchestrator._validate_batch(
            embeddings=result.embeddings,
            expected_count=len(texts),
        )

        prepared_incidents = []

        for index, incident in enumerate(ordered_incidents):

            resolution_index = resolution_indices[index]

            prepared_incidents.append(
                MultiViewIncidentEmbedding(
                    incident=incident,
                    context_embedding=result.embeddings[index],
                    resolution_embedding=(
                        result.embeddings[resolution_index]
                        if resolution_index is not None
                        else None
                    ),
                )
            )

        logger.info(
            "Multi-view embeddings prepared. "
            "Provider: %s, Model: %s, Contexts: %s, "
            "Resolutions: %s.",
            result.provider_name,
            result.model_name,
            len(ordered_incidents),
            sum(index is not None for index in resolution_indices),
        )

        return MultiViewEmbeddingBatch(
            provider_name=result.provider_name,
            model_name=result.model_name,
            incidents=tuple(prepared_incidents),
        )

    # ========================================================
    # Pairwise Incident Evaluation
    # ========================================================

    def _evaluate_pair(
        self,
        first: MultiViewIncidentEmbedding,
        second: MultiViewIncidentEmbedding,
        similarity_engine: MultiViewSimilarityEngine,
    ) -> tuple[bool, float]:

        context_score = cosine_similarity(
            first.context_embedding,
            second.context_embedding,
        )

        resolution_score: float | None = None

        if (
            first.resolution_embedding is not None
            and second.resolution_embedding is not None
        ):

            resolution_score = cosine_similarity(
                first.resolution_embedding,
                second.resolution_embedding,
            )

        similarity = similarity_engine.calculate(
            context_score=context_score,
            resolution_score=resolution_score,
        )

        if not similarity.qualifies:

            return False, similarity.ranking_score

        # Existing conflict safeguards remain mandatory.

        conflict = self._conflict_detector.detect(
            first.incident,
            second.incident,
        )

        if conflict.has_blocking_conflict:

            return False, similarity.ranking_score

        return True, similarity.ranking_score

    # ========================================================
    # Complete Pairwise Clustering
    # ========================================================

    def _build_clusters(
        self,
        incidents: tuple[MultiViewIncidentEmbedding, ...],
        similarity_engine: MultiViewSimilarityEngine,
    ) -> list[list[int]]:

        clusters: list[list[int]] = []

        for incident_index, incident in enumerate(incidents):

            best_cluster: list[int] | None = None

            best_score = -1.0

            for cluster in clusters:

                scores: list[float] = []

                for member_index in cluster:

                    qualifies, score = self._evaluate_pair(
                        first=incident,
                        second=incidents[member_index],
                        similarity_engine=similarity_engine,
                    )

                    if not qualifies:
                        break

                    scores.append(score)

                # Every pair must qualify.

                if len(scores) != len(cluster):
                    continue

                average_score = sum(scores) / len(scores)

                if average_score > best_score:

                    best_score = average_score

                    best_cluster = cluster

            if best_cluster is None:

                clusters.append([incident_index])

            else:

                best_cluster.append(incident_index)

        return clusters

    # ========================================================
    # Cluster Prepared Embeddings
    # ========================================================

    def detect_prepared_patterns(
        self,
        batch: MultiViewEmbeddingBatch,
        minimum_incidents: int = 5,
    ) -> list[list[dict]]:
        """
        Detect recurring patterns from an internally prepared
        embedding batch.

        Allows calibration to reuse embeddings without
        repeatedly calling external providers.
        """

        self._validate_minimum_incidents(minimum_incidents)

        if len(batch.incidents) < minimum_incidents:
            return []

        # Resolve configuration for the actual provider
        # and model that generated the embeddings.

        config = self._get_model_config(
            provider_name=batch.provider_name,
            model_name=batch.model_name,
        )

        similarity_engine = MultiViewSimilarityEngine(
            config=config,
        )

        clusters = self._build_clusters(
            incidents=batch.incidents,
            similarity_engine=similarity_engine,
        )

        recurring_patterns = [
            [batch.incidents[index].incident for index in cluster]
            for cluster in clusters
            if len(cluster) >= minimum_incidents
        ]

        logger.info(
            "Multi-view detection completed. "
            "Provider: %s, Model: %s, Incidents: %s, "
            "Clusters: %s, Recurring patterns: %s.",
            batch.provider_name,
            batch.model_name,
            len(batch.incidents),
            len(clusters),
            len(recurring_patterns),
        )

        return recurring_patterns

    # ========================================================
    # Public Detection Workflow
    # ========================================================

    def detect_patterns(
        self,
        incidents: list[dict],
        minimum_incidents: int = 5,
    ) -> list[list[dict]]:

        batch = self.prepare_batch(
            incidents=incidents,
            minimum_incidents=minimum_incidents,
        )

        if batch is None:
            return []

        return self.detect_prepared_patterns(
            batch=batch,
            minimum_incidents=minimum_incidents,
        )
