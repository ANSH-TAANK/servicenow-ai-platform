"""
Hybrid Incident Similarity Calibration.

Purpose:
- Evaluate semantic and hybrid incident similarity.
- Evaluate conflicting incident evidence.
- Measure recurring incident clustering accuracy.
- Identify weaknesses in the current configuration.

Uses synthetic historical incidents and actual embeddings.

Does not read or modify ServiceNow records.
"""

from itertools import combinations
from statistics import mean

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
    get_semantic_similarity_config,
)
from app.application.problem.incident_conflict_detector import IncidentConflictDetector
from app.application.problem.incident_text_builder import IncidentTextBuilder
from app.application.problem.pattern_detector import IncidentPatternDetector
from app.application.problem.semantic_similarity import cosine_similarity
from app.infrastructure.ai.embedding_factory import get_embedding_providers

# ============================================================
# Calibration Configuration
# ============================================================

MINIMUM_INCIDENTS = 5
BATCH_SIZE = 16


# ============================================================
# Synthetic Incident Dataset
# ============================================================

INCIDENT_GROUPS = {
    "database_connection_exhaustion": {
        "category": "database",
        "subcategory": "sql server",
        "cmdb_ci": "production_database",
        "business_service": "payment_service",
        "assignment_group": "database_support",
        "incidents": [
            (
                "Database connection pool exhausted",
                "Reporting queries occupied every available database connection.",
                "Optimized reporting queries and released blocked database sessions.",
            ),
            (
                "Payment API returning 504 errors",
                "Payment requests timed out because the database connection pool was exhausted.",
                "Terminated long-running database queries and restored connection availability.",
            ),
            (
                "Application cannot acquire database connection",
                "Maximum database sessions were reached during peak transaction volume.",
                "Corrected connection handling and released unused database sessions.",
            ),
            (
                "Checkout requests failing intermittently",
                "Checkout service could not obtain connections while reporting queries occupied the database pool.",
                "Optimized database queries and recovered exhausted connection pool.",
            ),
            (
                "Database sessions reaching maximum capacity",
                "Unindexed reporting queries retained connections and blocked application transactions.",
                "Added missing indexes and cleared blocked database sessions.",
            ),
            (
                "Production database connection timeout",
                "Application requests waited indefinitely for available database connections.",
                "",
            ),
        ],
    },
    "dns_resolution_failure": {
        "category": "network",
        "subcategory": "dns",
        "cmdb_ci": "corporate_dns",
        "business_service": "internal_network",
        "assignment_group": "network_support",
        "incidents": [
            (
                "Internal DNS resolution failing",
                "Corporate DNS servers failed to resolve internal application hostnames.",
                "Restarted DNS resolver and restored hostname resolution.",
            ),
            (
                "Internal websites inaccessible",
                "Users could not access internal websites because DNS lookup requests timed out.",
                "Restored DNS forwarding configuration and verified hostname resolution.",
            ),
            (
                "Payment API hostname unavailable",
                "Payment service hostname could not be resolved by the corporate DNS server.",
                "Repaired DNS records and restored name resolution.",
            ),
            (
                "Host not found errors across applications",
                "Applications reported unknown host errors due to unavailable DNS resolution.",
                "Recovered DNS resolver and cleared invalid DNS cache entries.",
            ),
            (
                "Corporate name resolution timeout",
                "Internal hostname lookup requests failed because the DNS service was unresponsive.",
                "Restarted DNS service and verified successful hostname lookups.",
            ),
            (
                "Application endpoints cannot be resolved",
                "Multiple internal application endpoints failed DNS lookup requests.",
                "",
            ),
        ],
    },
    "expired_authentication_certificate": {
        "category": "software",
        "subcategory": "authentication",
        "cmdb_ci": "identity_provider",
        "business_service": "employee_authentication",
        "assignment_group": "identity_support",
        "incidents": [
            (
                "SSO authentication certificate expired",
                "Single sign-on failed because the SAML signing certificate had expired.",
                "Renewed SAML signing certificate and restored authentication.",
            ),
            (
                "Employee portal login failures",
                "Identity provider rejected authentication requests using an expired certificate.",
                "Replaced expired identity provider certificate and updated federation metadata.",
            ),
            (
                "SAML signature validation failed",
                "Authentication assertions could not be validated after signing certificate expiration.",
                "Installed renewed signing certificate and verified SAML authentication.",
            ),
            (
                "Users unable to authenticate through SSO",
                "Federated login requests failed due to expired authentication credentials.",
                "Renewed identity federation certificate and restored user access.",
            ),
            (
                "Identity provider rejecting login requests",
                "SSO authentication stopped after the configured signing certificate expired.",
                "Updated signing certificate and synchronized service provider metadata.",
            ),
            (
                "Federated authentication unavailable",
                "Employee authentication failed because the identity certificate was no longer valid.",
                "",
            ),
        ],
    },
    "printer_paper_jam": {
        "category": "hardware",
        "subcategory": "printer",
        "cmdb_ci": "office_printer",
        "business_service": "printing_service",
        "assignment_group": "end_user_computing",
        "incidents": [
            (
                "Office printer paper jam",
                "Paper became trapped inside the printer feed mechanism.",
                "Removed jammed paper and verified successful printing.",
            ),
            (
                "Print jobs blocked",
                "Printer rollers could not move paper because of a physical obstruction.",
                "Cleared trapped paper from the printer rollers.",
            ),
            (
                "Documents cannot be printed",
                "The printer displayed a paper feed jam error during document printing.",
                "Removed obstructed paper and restarted printing.",
            ),
            (
                "Printer reporting feed obstruction",
                "Paper was stuck inside the printer feed tray and prevented print jobs.",
                "Cleared paper feed obstruction and tested printer operation.",
            ),
            (
                "Printing service interrupted",
                "Printer stopped processing jobs after paper became jammed inside the rollers.",
                "Removed jammed sheets and cleaned paper feed rollers.",
            ),
            (
                "Printer rollers unable to move paper",
                "A physical paper jam prevented the printer from feeding documents.",
                "",
            ),
        ],
    },
    "application_memory_leak": {
        "category": "software",
        "subcategory": "application",
        "cmdb_ci": "payment_application",
        "business_service": "payment_service",
        "assignment_group": "application_support",
        "incidents": [
            (
                "Application memory usage continuously increasing",
                "Application heap memory increased because allocated objects were never released.",
                "Corrected memory leak and restarted affected application processes.",
            ),
            (
                "Payment API returning 504 errors",
                "Payment requests timed out after uncontrolled application memory growth exhausted available RAM.",
                "Patched memory leak and restarted the payment application.",
            ),
            (
                "Production service crashing",
                "Backend processes exhausted physical memory because of unreleased allocations.",
                "Fixed unreleased memory allocations and restored application processes.",
            ),
            (
                "Application becoming unresponsive",
                "Heap memory continued increasing until the application could no longer process requests.",
                "Corrected object retention and restarted application instances.",
            ),
            (
                "Backend process out of memory",
                "Application retained unused objects and exhausted available heap memory.",
                "Released retained objects and deployed memory management fix.",
            ),
            (
                "Application performance degrading over time",
                "Memory consumption increased continuously due to a suspected application memory leak.",
                "",
            ),
        ],
    },
    "firewall_configuration_failure": {
        "category": "network",
        "subcategory": "firewall",
        "cmdb_ci": "corporate_firewall",
        "business_service": "internal_network",
        "assignment_group": "network_support",
        "incidents": [
            (
                "Application traffic blocked by firewall",
                "A recently deployed firewall rule denied legitimate application traffic.",
                "Corrected firewall access rules and restored application connectivity.",
            ),
            (
                "Payment API connection timeout",
                "Payment service requests were blocked by an incorrect firewall access policy.",
                "Updated firewall allow rules for payment service traffic.",
            ),
            (
                "Internal applications unreachable",
                "Firewall configuration changes prevented approved network connections.",
                "Reverted incorrect firewall configuration and verified connectivity.",
            ),
            (
                "Network connections denied unexpectedly",
                "Legitimate traffic was rejected after deployment of a firewall policy.",
                "Corrected firewall policy and restored permitted connections.",
            ),
            (
                "Service endpoints inaccessible",
                "Firewall access control rules blocked connections to internal application endpoints.",
                "Updated access control rules and restored service connectivity.",
            ),
            (
                "Application requests failing after network change",
                "An incorrect firewall rule prevented application network traffic.",
                "",
            ),
        ],
    },
    "disk_storage_exhaustion": {
        "category": "hardware",
        "subcategory": "storage",
        "cmdb_ci": "production_storage",
        "business_service": "application_hosting",
        "assignment_group": "infrastructure_support",
        "incidents": [
            (
                "Production server disk full",
                "Accumulated application logs exhausted available disk storage.",
                "Removed obsolete logs and restored available disk capacity.",
            ),
            (
                "Application unable to write files",
                "Server filesystem had no free storage because application logs accumulated.",
                "Archived old log files and recovered disk space.",
            ),
            (
                "Storage capacity exhausted",
                "Unrotated application logs consumed all available filesystem space.",
                "Configured log rotation and cleared obsolete log files.",
            ),
            (
                "Backend service unable to persist data",
                "Disk storage was exhausted by accumulated application log files.",
                "Cleaned application logs and restored filesystem write operations.",
            ),
            (
                "Production filesystem utilization at maximum",
                "Excessive log accumulation consumed the remaining disk capacity.",
                "Archived accumulated logs and configured retention policies.",
            ),
            (
                "Application failing with no space left error",
                "The server filesystem was full because historical logs were not removed.",
                "",
            ),
        ],
    },
}


# ============================================================
# Independent Incidents
# ============================================================

INDEPENDENT_INCIDENTS = [
    {
        "short_description": "Laptop battery not charging",
        "description": "Laptop battery failed to charge using a working power adapter.",
        "close_notes": "Replaced defective laptop battery.",
        "category": "hardware",
        "subcategory": "laptop",
        "cmdb_ci": "employee_laptop",
        "assignment_group": "end_user_computing",
    },
    {
        "short_description": "Employee account locked",
        "description": "Repeated incorrect password attempts locked an employee account.",
        "close_notes": "Unlocked account and assisted with password reset.",
        "category": "software",
        "subcategory": "authentication",
        "cmdb_ci": "identity_provider",
        "assignment_group": "identity_support",
    },
    {
        "short_description": "Printer toner depleted",
        "description": "Printed documents were blank because the toner cartridge was empty.",
        "close_notes": "Replaced empty toner cartridge.",
        "category": "hardware",
        "subcategory": "printer",
        "cmdb_ci": "office_printer",
        "assignment_group": "end_user_computing",
    },
    {
        "short_description": "Database authentication failed",
        "description": "Application database credentials became invalid after password rotation.",
        "close_notes": "Updated application database credentials.",
        "category": "database",
        "subcategory": "sql server",
        "cmdb_ci": "production_database",
        "assignment_group": "database_support",
    },
    {
        "short_description": "Payment API returning 504 errors",
        "description": "External payment gateway provider experienced a temporary service outage.",
        "close_notes": "External provider restored its payment gateway service.",
        "category": "software",
        "subcategory": "integration",
        "business_service": "payment_service",
        "assignment_group": "application_support",
    },
    {
        "short_description": "Network cable disconnected",
        "description": "Employee workstation lost network access after Ethernet cable disconnected.",
        "close_notes": "Reconnected Ethernet cable and verified network connectivity.",
        "category": "network",
        "subcategory": "connectivity",
        "assignment_group": "network_support",
    },
    {
        "short_description": "Server processor overheating",
        "description": "Production server shut down because its cooling fan failed.",
        "close_notes": "Replaced defective cooling fan and verified CPU temperature.",
        "category": "hardware",
        "subcategory": "server",
        "assignment_group": "infrastructure_support",
    },
    {
        "short_description": "Email attachment rejected",
        "description": "Mail gateway rejected an attachment exceeding its configured size limit.",
        "close_notes": "User shared the large attachment through approved file storage.",
        "category": "software",
        "subcategory": "email",
        "assignment_group": "application_support",
    },
]


# ============================================================
# Dataset Preparation
# ============================================================


def build_dataset() -> tuple[list[dict], dict[str, str]]:

    incidents = []
    labels = {}

    def add_incident(
        group: str,
        evidence: dict,
    ) -> None:

        index = len(incidents) + 1

        sys_id = f"{index:032x}"

        incident = {
            "sys_id": sys_id,
            "number": f"INC{index:07d}",
            "state": "6",
            "u_created_from": "fastapi_ai_platform",
            **evidence,
        }

        incidents.append(incident)

        # Ground truth is stored separately.
        labels[sys_id] = group

    for group, group_data in INCIDENT_GROUPS.items():

        metadata = {
            key: value for key, value in group_data.items() if key != "incidents"
        }

        for index, incident_data in enumerate(group_data["incidents"]):

            short_description, description, close_notes = incident_data

            evidence = {
                **metadata,
                "short_description": short_description,
                "description": description,
                "close_notes": close_notes,
            }

            # Simulate incomplete historical metadata.
            if index == 2:
                evidence.pop("business_service", None)

            # Simulate incidents handled by different teams.
            if index == 3:
                evidence["assignment_group"] = "service_desk"

            # Simulate a different affected configuration item.
            if index == 4:
                evidence["cmdb_ci"] = f"{metadata['cmdb_ci']}_secondary"

            add_incident(group, evidence)

    for index, incident in enumerate(INDEPENDENT_INCIDENTS):

        add_incident(
            f"independent_{index + 1}",
            incident,
        )

    return incidents, labels


# ============================================================
# Cached Embedding Orchestrator
# ============================================================


class CachedEmbeddingOrchestrator(EmbeddingOrchestrator):
    """
    Reuse actual embeddings during calibration.

    Prevents repeated embedding API calls when evaluating
    different thresholds.
    """

    def __init__(
        self,
        texts: list[str],
        result: EmbeddingResult,
    ) -> None:

        super().__init__(providers=[])

        if len(texts) != result.count:
            raise ValueError("Text and embedding counts must match.")

        self._result = result

        self._cache = dict(zip(texts, result.embeddings))

    def embed(
        self,
        texts: list[str],
    ) -> EmbeddingResult:

        embeddings = [self._cache[text] for text in texts]

        return EmbeddingResult(
            provider_name=self._result.provider_name,
            model_name=self._result.model_name,
            embeddings=embeddings,
        )


# ============================================================
# Evaluation Metrics
# ============================================================


def calculate_metrics(
    actual: list[bool],
    predicted: list[bool],
) -> dict:

    if len(actual) != len(predicted):
        raise ValueError("Actual and predicted counts must match.")

    tp = tn = fp = fn = 0

    for expected, prediction in zip(actual, predicted):

        if expected and prediction:
            tp += 1

        elif not expected and prediction:
            fp += 1

        elif expected and not prediction:
            fn += 1

        else:
            tn += 1

    precision = tp / (tp + fp) if tp + fp else 0.0

    recall = tp / (tp + fn) if tp + fn else 0.0

    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0

    accuracy = (tp + tn) / len(actual) if actual else 0.0

    return {
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1": f1,
        "accuracy": accuracy,
    }


def print_metrics(
    title: str,
    metrics: dict,
) -> None:

    print(f"\n{title}")
    print("-" * 65)

    print(f"True positives:  {metrics['tp']}")
    print(f"True negatives:  {metrics['tn']}")
    print(f"False positives: {metrics['fp']}")
    print(f"False negatives: {metrics['fn']}")

    print(f"Precision:       {metrics['precision']:.4f}")
    print(f"Recall:          {metrics['recall']:.4f}")
    print(f"F1 score:        {metrics['f1']:.4f}")
    print(f"Accuracy:        {metrics['accuracy']:.4f}")


# ============================================================
# Pairwise Evaluation
# ============================================================


def calculate_pairwise_scores(
    incidents: list[dict],
    labels: dict[str, str],
    result: EmbeddingResult,
) -> list[dict]:

    if len(incidents) != result.count:
        raise ValueError("Incident and embedding counts must match.")

    semantic_config = get_semantic_similarity_config(
        provider_name=result.provider_name,
        model_name=result.model_name,
    )

    similarity_engine = HybridSimilarityEngine(
        semantic_config=semantic_config,
    )

    conflict_detector = IncidentConflictDetector()

    pairs = []

    for i, j in combinations(range(len(incidents)), 2):

        first = incidents[i]
        second = incidents[j]

        semantic_score = cosine_similarity(
            result.embeddings[i],
            result.embeddings[j],
        )

        similarity = similarity_engine.calculate(
            first,
            second,
            semantic_score,
        )

        conflict = conflict_detector.detect(
            first,
            second,
        )

        first_group = labels[first["sys_id"]]
        second_group = labels[second["sys_id"]]

        pairs.append(
            {
                "first": first,
                "second": second,
                "first_group": first_group,
                "second_group": second_group,
                "related": first_group == second_group,
                "similarity": similarity,
                "conflict": conflict,
                "semantic_prediction": (similarity.semantic_candidate),
                "hybrid_prediction": (similarity.qualifies),
                "final_prediction": (
                    similarity.qualifies and not conflict.has_blocking_conflict
                ),
            }
        )

    return pairs


def evaluate_pairwise_detection(
    pairs: list[dict],
) -> None:

    actual = [pair["related"] for pair in pairs]

    for title, field in [
        (
            "SEMANTIC-ONLY DETECTION",
            "semantic_prediction",
        ),
        (
            "HYBRID DETECTION WITHOUT CONFLICT GUARD",
            "hybrid_prediction",
        ),
        (
            "HYBRID DETECTION WITH CONFLICT GUARD",
            "final_prediction",
        ),
    ]:

        predicted = [pair[field] for pair in pairs]

        metrics = calculate_metrics(
            actual,
            predicted,
        )

        print_metrics(title, metrics)


# ============================================================
# Similarity Distribution
# ============================================================


def print_similarity_distribution(
    pairs: list[dict],
) -> None:

    print("\nSIMILARITY DISTRIBUTION")
    print("-" * 65)

    for related, title in [
        (True, "Related pairs"),
        (False, "Unrelated pairs"),
    ]:

        selected = [pair for pair in pairs if pair["related"] == related]

        print(f"\n{title}: {len(selected)}")

        for field in [
            "semantic_score",
            "lexical_score",
            "resolution_score",
            "metadata_score",
            "hybrid_score",
        ]:

            scores = [getattr(pair["similarity"], field) for pair in selected]

            if scores:

                print(
                    f"{field:<22}"
                    f"min={min(scores):.4f}  "
                    f"max={max(scores):.4f}  "
                    f"avg={mean(scores):.4f}"
                )


# ============================================================
# Conflict Evaluation
# ============================================================


def evaluate_conflict_detection(
    pairs: list[dict],
) -> None:

    prevented_false_positives = [
        pair
        for pair in pairs
        if not pair["related"]
        and pair["hybrid_prediction"]
        and pair["conflict"].has_blocking_conflict
    ]

    introduced_false_negatives = [
        pair
        for pair in pairs
        if pair["related"]
        and pair["hybrid_prediction"]
        and pair["conflict"].has_blocking_conflict
    ]

    blocked_related = [
        pair
        for pair in pairs
        if pair["related"] and pair["conflict"].has_blocking_conflict
    ]

    blocked_unrelated = [
        pair
        for pair in pairs
        if not pair["related"] and pair["conflict"].has_blocking_conflict
    ]

    print("\nCONFLICT DETECTION EVALUATION")
    print("-" * 65)

    print("Unrelated pairs blocked: " f"{len(blocked_unrelated)}")

    print("Related pairs blocked: " f"{len(blocked_related)}")

    print("Hybrid false positives prevented: " f"{len(prevented_false_positives)}")

    print("New false negatives introduced: " f"{len(introduced_false_negatives)}")


# ============================================================
# Difficult Pair Diagnostics
# ============================================================


def print_pair_details(
    pair: dict,
) -> None:

    similarity = pair["similarity"]
    conflict = pair["conflict"]

    print(f"\nA: {pair['first']['number']} - " f"{pair['first']['short_description']}")

    print(f"B: {pair['second']['number']} - " f"{pair['second']['short_description']}")

    print(f"Group A: {pair['first_group']}")
    print(f"Group B: {pair['second_group']}")

    print(f"Semantic:   {similarity.semantic_score:.4f}")
    print(f"Lexical:    {similarity.lexical_score:.4f}")
    print(f"Resolution: {similarity.resolution_score:.4f}")
    print(f"Metadata:   {similarity.metadata_score:.4f}")
    print(f"Hybrid:     {similarity.hybrid_score:.4f}")
    print(f"Conflict:   {conflict.conflict_score:.4f}")

    print(f"Semantic candidate: " f"{similarity.semantic_candidate}")

    print(f"Blocking conflict: " f"{conflict.has_blocking_conflict}")

    for evidence in conflict.conflicts:

        print(f"Conflict evidence: " f"{evidence.field} - {evidence.reason}")


def print_difficult_pairs(
    pairs: list[dict],
) -> None:

    false_positives = sorted(
        [pair for pair in pairs if not pair["related"] and pair["final_prediction"]],
        key=lambda pair: (pair["similarity"].hybrid_score),
        reverse=True,
    )

    false_negatives = sorted(
        [pair for pair in pairs if pair["related"] and not pair["final_prediction"]],
        key=lambda pair: (pair["similarity"].hybrid_score),
    )

    print("\nTOP HYBRID FALSE POSITIVES")
    print("-" * 65)

    if not false_positives:
        print("None")

    for pair in false_positives[:5]:
        print_pair_details(pair)

    print("\nTOP HYBRID FALSE NEGATIVES")
    print("-" * 65)

    if not false_negatives:
        print("None")

    for pair in false_negatives[:5]:
        print_pair_details(pair)


# ============================================================
# Cluster Evaluation
# ============================================================


def evaluate_clusters(
    incidents: list[dict],
    labels: dict[str, str],
    clusters: list[list[dict]],
) -> dict:

    predicted_membership = {}

    for cluster_index, cluster in enumerate(clusters):

        for incident in cluster:

            sys_id = incident["sys_id"]

            if sys_id in predicted_membership:

                raise ValueError("Incident appears in multiple clusters.")

            predicted_membership[sys_id] = cluster_index

    actual = []
    predicted = []

    for first, second in combinations(incidents, 2):

        first_id = first["sys_id"]
        second_id = second["sys_id"]

        actual.append(labels[first_id] == labels[second_id])

        predicted.append(
            first_id in predicted_membership
            and second_id in predicted_membership
            and (predicted_membership[first_id] == predicted_membership[second_id])
        )

    metrics = calculate_metrics(actual, predicted)

    expected_groups = {
        label for label in labels.values() if not label.startswith("independent_")
    }

    pure_groups = set()
    mixed_clusters = 0

    for cluster in clusters:

        cluster_labels = {labels[incident["sys_id"]] for incident in cluster}

        if len(cluster_labels) == 1:

            label = next(iter(cluster_labels))

            if label in expected_groups:
                pure_groups.add(label)

        else:
            mixed_clusters += 1

    recurring_ids = {
        sys_id
        for sys_id, label in labels.items()
        if not label.startswith("independent_")
    }

    assigned_ids = set(predicted_membership)

    metrics.update(
        {
            "clusters": len(clusters),
            "expected_groups": len(expected_groups),
            "pure_groups_detected": len(pure_groups),
            "mixed_clusters": mixed_clusters,
            "assigned_incidents": len(assigned_ids),
            "missed_recurring_incidents": len(recurring_ids - assigned_ids),
            "incorrectly_clustered_independent_incidents": len(
                assigned_ids - recurring_ids
            ),
        }
    )

    return metrics


def print_clusters(
    clusters: list[list[dict]],
    labels: dict[str, str],
) -> None:

    print("\nDETECTED CLUSTERS")
    print("-" * 65)

    if not clusters:
        print("No recurring patterns detected.")

    for index, cluster in enumerate(clusters, start=1):

        print(f"\nCluster {index}: " f"{len(cluster)} supporting incidents")

        for incident in cluster:

            print(
                f"  {incident['number']} | "
                f"{labels[incident['sys_id']]} | "
                f"{incident['short_description']}"
            )


def print_cluster_metrics(
    title: str,
    metrics: dict,
) -> None:

    print_metrics(title, metrics)

    print(f"Detected clusters: {metrics['clusters']}")

    print("Expected root-cause groups: " f"{metrics['expected_groups']}")

    print("Pure groups detected: " f"{metrics['pure_groups_detected']}")

    print("Mixed clusters: " f"{metrics['mixed_clusters']}")

    print("Assigned incidents: " f"{metrics['assigned_incidents']}")

    print("Missed recurring incidents: " f"{metrics['missed_recurring_incidents']}")

    print(
        "Incorrectly clustered independent incidents: "
        f"{metrics['incorrectly_clustered_independent_incidents']}"
    )


# ============================================================
# Hybrid Threshold Calibration
# ============================================================


def evaluate_hybrid_thresholds(incidents, labels, cached_orchestrator):
    weights = {
        "current": (0.40, 0.25, 0.20, 0.15),
        "candidate_a": (0.55, 0.15, 0.10, 0.20),
        "candidate_b": (0.60, 0.10, 0.10, 0.20),
        "candidate_c": (0.65, 0.10, 0.05, 0.20),
    }
    results = []
    print("\nHYBRID WEIGHT AND THRESHOLD CALIBRATION")
    for name, w in weights.items():
        for threshold in (0.35, 0.40, 0.45, 0.50, 0.55, 0.60, 0.65, 0.70, 0.75):
            config = HybridSimilarityConfig(
                semantic_weight=w[0],
                lexical_weight=w[1],
                resolution_weight=w[2],
                metadata_weight=w[3],
                similarity_threshold=threshold,
            )
            detector = HybridIncidentPatternDetector(
                embedding_orchestrator=cached_orchestrator, hybrid_config=config
            )
            clusters = detector.detect_patterns(
                incidents=incidents, minimum_incidents=MINIMUM_INCIDENTS
            )
            metrics = evaluate_clusters(incidents, labels, clusters)
            results.append((name, threshold, metrics, clusters, w))
            print(
                f"{name:16} {threshold:.2f} clusters={metrics['clusters']} precision={metrics['precision']:.4f} recall={metrics['recall']:.4f} F1={metrics['f1']:.4f}"
            )
    ranked = sorted(
        results,
        key=lambda x: (x[2]["f1"], x[2]["precision"], -x[2]["mixed_clusters"], x[1]),
        reverse=True,
    )
    print("\nTOP 5 CALIBRATION CONFIGURATIONS")
    for name, threshold, metrics, clusters, w in ranked[:5]:
        print(f"{name}: weights={w}, threshold={threshold:.2f}")
        print_cluster_metrics(name, metrics)
    print_clusters(ranked[0][3], labels)
    print("Calibration candidates only; independent validation required.")


# ============================================================
# Main Calibration Workflow
# ============================================================


def build_holdout_dataset() -> tuple[list[dict], dict[str, str]]:
    groups = {
        "expired_database_credentials": {
            "category": "database",
            "subcategory": "authentication",
            "cmdb_ci": "orders_database",
            "business_service": "order_processing",
            "assignment_group": "database_support",
            "incidents": [
                (
                    "Order database login rejected",
                    "Database authentication failed after the service "
                    "account password expired.",
                    "Rotated expired database credentials and "
                    "restored connectivity.",
                ),
                (
                    "Order processing service unavailable",
                    "The application could not authenticate using "
                    "expired database credentials.",
                    "Updated the database password in application " "configuration.",
                ),
                (
                    "Database access denied",
                    "Expired service account credentials prevented "
                    "database connections.",
                    "Renewed service account password and verified " "database access.",
                ),
                (
                    "Backend authentication errors",
                    "Database login requests were rejected because "
                    "the configured password had expired.",
                    "Replaced expired database password and restarted "
                    "backend workers.",
                ),
                (
                    "Order transactions failing",
                    "Application database authentication stopped "
                    "after credential expiration.",
                    "",
                ),
            ],
        },
        "load_balancer_health_check_failure": {
            "category": "network",
            "subcategory": "load balancer",
            "cmdb_ci": "production_load_balancer",
            "business_service": "customer_portal",
            "assignment_group": "network_support",
            "incidents": [
                (
                    "Customer portal returning 503",
                    "Incorrect load balancer health check "
                    "configuration marked healthy servers "
                    "unavailable.",
                    "Corrected health check endpoint and " "restored backend routing.",
                ),
                (
                    "Backend servers marked unhealthy",
                    "Load balancer probes targeted an incorrect " "health check path.",
                    "Updated probe path and recovered healthy " "backend targets.",
                ),
                (
                    "Customer website inaccessible",
                    "All backend targets were removed from "
                    "routing due to incorrect health probes.",
                    "Fixed load balancer health probe " "configuration.",
                ),
                (
                    "Service unavailable despite healthy " "servers",
                    "Incorrect load balancer health checks "
                    "rejected functioning application "
                    "instances.",
                    "Corrected health check configuration and "
                    "verified traffic routing.",
                ),
                (
                    "Application traffic not reaching servers",
                    "Misconfigured health checks caused the "
                    "load balancer to exclude healthy targets.",
                    "",
                ),
            ],
        },
        "message_queue_consumer_failure": {
            "category": "software",
            "subcategory": "messaging",
            "cmdb_ci": "notification_queue",
            "business_service": "notification_service",
            "assignment_group": "application_support",
            "incidents": [
                (
                    "Notification queue backlog increasing",
                    "Message queue consumers stopped processing "
                    "messages after a worker failure.",
                    "Restarted failed consumers and processed " "queued messages.",
                ),
                (
                    "Customer notifications delayed",
                    "Notification messages accumulated because "
                    "queue consumer workers had crashed.",
                    "Recovered queue consumer processes and cleared " "the backlog.",
                ),
                (
                    "Asynchronous tasks not completing",
                    "Failed message consumers prevented queued "
                    "tasks from being processed.",
                    "Restarted message processing workers and "
                    "verified queue consumption.",
                ),
                (
                    "Pending messages continuously increasing",
                    "Message queue consumers were unavailable "
                    "following a worker process crash.",
                    "Restored consumer workers and drained pending " "messages.",
                ),
                (
                    "Notification delivery stopped",
                    "Queued notifications remained pending because "
                    "message consumer processes failed.",
                    "",
                ),
            ],
        },
        "incorrect_system_clock": {
            "category": "software",
            "subcategory": "authentication",
            "cmdb_ci": "authentication_server",
            "business_service": "employee_access",
            "assignment_group": "identity_support",
            "incidents": [
                (
                    "Authentication tokens rejected",
                    "Server clock drift caused valid authentication tokens "
                    "to fail timestamp validation.",
                    "Synchronized server clock with the NTP time source.",
                ),
                (
                    "Employee portal login failures",
                    "Authentication failed because server time differed "
                    "significantly from identity provider time.",
                    "Corrected server clock and restored time " "synchronization.",
                ),
                (
                    "Valid sessions immediately expiring",
                    "Incorrect system time caused authentication tokens to "
                    "appear expired.",
                    "Restored NTP synchronization and verified token " "validation.",
                ),
                (
                    "Identity token timestamp mismatch",
                    "Authentication server clock drift invalidated "
                    "otherwise valid identity tokens.",
                    "Corrected system clock and restarted time "
                    "synchronization service.",
                ),
                (
                    "Users repeatedly logged out",
                    "Server time mismatch caused valid session tokens to "
                    "fail expiration checks.",
                    "",
                ),
            ],
        },
    }
    independent_incidents = [
        {
            "category": "database",
            "subcategory": "authentication",
            "cmdb_ci": "orders_database",
            "business_service": "order_processing",
            "assignment_group": "database_support",
            "short_description": "Order database login rejected",
            "description": "Database access was denied because the service account lacked the required "
            "database permissions.",
            "close_notes": "Granted missing database permissions.",
        },
        {
            "category": "software",
            "subcategory": "application",
            "cmdb_ci": "customer_portal_backend",
            "business_service": "customer_portal",
            "assignment_group": "application_support",
            "short_description": "Customer portal returning 503",
            "description": "Application servers were unavailable because all worker processes crashed after "
            "deployment.",
            "close_notes": "Rolled back the faulty application release.",
        },
        {
            "category": "software",
            "subcategory": "messaging",
            "cmdb_ci": "notification_queue",
            "business_service": "notification_service",
            "assignment_group": "application_support",
            "short_description": "Notification queue backlog increasing",
            "description": "An unexpected traffic surge exceeded the processing capacity of healthy message "
            "consumers.",
            "close_notes": "Scaled message consumer worker capacity.",
        },
        {
            "category": "software",
            "subcategory": "authentication",
            "cmdb_ci": "authentication_server",
            "business_service": "employee_access",
            "assignment_group": "identity_support",
            "short_description": "Employee portal login failures",
            "description": "Authentication requests failed because the identity provider signing certificate "
            "expired.",
            "close_notes": "Renewed expired signing certificate.",
        },
    ]
    incidents = []
    labels = {}

    def add_incident(group, evidence):
        index = len(incidents) + 1001
        sys_id = f"{index:032x}"
        incidents.append(
            {
                "sys_id": sys_id,
                "number": f"INC{index:07d}",
                "state": "6",
                "u_created_from": "fastapi_ai_platform",
                **evidence,
            }
        )
        labels[sys_id] = group

    for group, data in groups.items():
        metadata = {k: v for k, v in data.items() if k != "incidents"}
        for index, (short, description, notes) in enumerate(data["incidents"]):
            evidence = {
                **metadata,
                "short_description": short,
                "description": description,
                "close_notes": notes,
            }
            if index == 1:
                evidence.pop("business_service", None)
            if index == 2:
                evidence["assignment_group"] = "service_desk"
            if index == 3:
                evidence["cmdb_ci"] = f"{metadata['cmdb_ci']}_secondary"
            add_incident(group, evidence)
    for index, incident in enumerate(independent_incidents):
        add_incident(f"independent_{index + 1}", incident)
    return incidents, labels


def evaluate_holdout_dataset() -> None:
    incidents, labels = build_holdout_dataset()
    texts = IncidentTextBuilder().build_batch(incidents)
    configurations = {
        "candidate_c": (0.65, 0.10, 0.05, 0.20, 0.60),
        "candidate_a": (0.55, 0.15, 0.10, 0.20, 0.55),
        "original_weights": (0.40, 0.25, 0.20, 0.15, 0.40),
    }
    print("\nINDEPENDENT HOLDOUT VALIDATION")
    print(
        f"Total incidents: {len(incidents)}; expected groups: 4; independent incidents: 4"
    )
    providers = get_embedding_providers()
    if not providers:
        raise RuntimeError("No embedding providers are configured.")
    for provider in providers:
        result = EmbeddingOrchestrator(
            providers=[provider], batch_size=BATCH_SIZE
        ).embed(texts)
        cached = CachedEmbeddingOrchestrator(texts=texts, result=result)
        print(
            f"Provider: {result.provider_name}; model: {result.model_name}; embeddings: {result.count}; dimensions: {result.dimensions}"
        )
        results = []
        for name, w in configurations.items():
            config = HybridSimilarityConfig(
                semantic_weight=w[0],
                lexical_weight=w[1],
                resolution_weight=w[2],
                metadata_weight=w[3],
                similarity_threshold=w[4],
            )
            detector = HybridIncidentPatternDetector(
                embedding_orchestrator=cached, hybrid_config=config
            )
            clusters = detector.detect_patterns(
                incidents=incidents, minimum_incidents=MINIMUM_INCIDENTS
            )
            metrics = evaluate_clusters(incidents, labels, clusters)
            print(f"\nHOLDOUT CONFIGURATION: {name}; weights and threshold: {w}")
            print_clusters(clusters, labels)
            print_cluster_metrics(f"HOLDOUT RESULTS: {name}", metrics)
            assigned = {
                incident["sys_id"] for cluster in clusters for incident in cluster
            }
            for title, selected in (
                (
                    "MISSED RECURRING INCIDENTS",
                    [
                        i
                        for i in incidents
                        if i["sys_id"] not in assigned
                        and not labels[i["sys_id"]].startswith("independent_")
                    ],
                ),
                (
                    "INCORRECTLY CLUSTERED INDEPENDENT INCIDENTS",
                    [
                        i
                        for i in incidents
                        if i["sys_id"] in assigned
                        and labels[i["sys_id"]].startswith("independent_")
                    ],
                ),
            ):
                print(f"\n{title}")
                for i in selected:
                    print(
                        f"{i['number']} | {labels[i['sys_id']]} | {i['short_description']}"
                    )
                if not selected:
                    print("None")
            results.append((name, metrics))
        print("\nHOLDOUT CONFIGURATION COMPARISON")
        for name, m in results:
            print(
                f"{name}: clusters={m['clusters']} pure={m['pure_groups_detected']} mixed={m['mixed_clusters']} precision={m['precision']:.4f} recall={m['recall']:.4f} F1={m['f1']:.4f} missed={m['missed_recurring_incidents']} incorrect={m['incorrectly_clustered_independent_incidents']}"
            )
        print("\nHOLDOUT ACCEPTANCE CHECK")
        for name, m in results:
            passed = (
                m["precision"] >= 0.95
                and m["recall"] >= 0.80
                and m["f1"] >= 0.85
                and m["mixed_clusters"] == 0
                and m["pure_groups_detected"] == 4
                and m["incorrectly_clustered_independent_incidents"] == 0
                and m["missed_recurring_incidents"] == 0
            )
            print(f"{name}: {'PASSED' if passed else 'FAILED'}")
    print("\nHOLDOUT VALIDATION COMPLETED")


def evaluate_rca_holdout_dataset(
    selected_provider: str | None = None,
) -> None:
    """
    Validate RCA providers against synthetic holdout clusters.

    This evaluation:
    - Reuses the existing synthetic holdout dataset.
    - Reconstructs previously detected mixed clusters.
    - Evaluates each RCA provider independently.
    - Measures supporting evidence selection.
    - Does not read or modify ServiceNow records.
    """

    from time import perf_counter

    from app.domain.problem.entities import Problem
    from app.domain.problem.enums import AnalysisOutcome, RCAStatus
    from app.infrastructure.ai.providers.gemini_rca import GeminiRCAProvider
    from app.infrastructure.ai.providers.ollama_rca import OllamaRCAProvider
    from app.infrastructure.ai.providers.rule_engine_rca import RuleEngineRCAProvider

    print("\n" + "=" * 75)
    print("RCA HOLDOUT VALIDATION")
    print("=" * 75)

    incidents, labels = build_holdout_dataset()

    incidents_by_number = {incident["number"]: incident for incident in incidents}

    # --------------------------------------------------------
    # Reconstruct previously detected candidate clusters
    # --------------------------------------------------------

    cluster_definitions = [
        {
            "name": "Database authentication failures",
            "expected_label": "expired_database_credentials",
            "numbers": [
                "INC0001001",
                "INC0001002",
                "INC0001003",
                "INC0001004",
                "INC0001005",
                "INC0001021",
            ],
        },
        {
            "name": "Customer portal availability failures",
            "expected_label": "load_balancer_health_check_failure",
            "numbers": [
                "INC0001006",
                "INC0001007",
                "INC0001008",
                "INC0001009",
                "INC0001010",
            ],
        },
        {
            "name": "Notification queue backlog",
            "expected_label": "message_queue_consumer_failure",
            "numbers": [
                "INC0001011",
                "INC0001012",
                "INC0001013",
                "INC0001014",
                "INC0001015",
                "INC0001023",
            ],
        },
        {
            "name": "Authentication token failures",
            "expected_label": "incorrect_system_clock",
            "numbers": [
                "INC0001016",
                "INC0001017",
                "INC0001018",
                "INC0001019",
                "INC0001020",
            ],
        },
    ]

    provider_classes = [
        ("Gemini", GeminiRCAProvider),
        ("Ollama", OllamaRCAProvider),
        ("Rule Engine", RuleEngineRCAProvider),
    ]

    if selected_provider is not None:

        provider_classes = [
            (name, provider_class)
            for name, provider_class in provider_classes
            if name.casefold() == selected_provider.strip().casefold()
        ]

        if not provider_classes:
            raise ValueError(f"Unknown RCA provider: {selected_provider}")

    provider_summaries = []

    # --------------------------------------------------------
    # Evaluate each provider independently
    # --------------------------------------------------------

    for provider_name, provider_class in provider_classes:

        print("\n" + "=" * 75)
        print(f"PROVIDER: {provider_name}")
        print("=" * 75)

        try:
            provider = provider_class()

        except Exception as exc:

            print(f"Provider initialization failed: " f"{type(exc).__name__}: {exc}")

            provider_summaries.append(
                {
                    "provider": provider_name,
                    "initialization_failed": True,
                }
            )

            continue

        total_expected = 0
        total_correct = 0
        total_incorrect = 0
        total_missed = 0

        successful_analyses = 0
        failed_analyses = 0

        root_causes_identified = 0
        eligible_clusters = 0
        exact_evidence_matches = 0

        total_duration = 0.0

        # ----------------------------------------------------
        # Evaluate individual candidate clusters
        # ----------------------------------------------------

        for index, definition in enumerate(
            cluster_definitions,
            start=1,
        ):

            cluster = [incidents_by_number[number] for number in definition["numbers"]]

            candidate_ids = {incident["sys_id"] for incident in cluster}

            expected_ids = {
                incident["sys_id"]
                for incident in cluster
                if labels[incident["sys_id"]] == definition["expected_label"]
            }

            total_expected += len(expected_ids)

            number_by_id = {
                incident["sys_id"]: incident["number"] for incident in cluster
            }

            problem = Problem(
                short_description=definition["name"],
                description=(
                    f"Candidate recurring pattern identified "
                    f"from {len(cluster)} historical incidents."
                ),
                supporting_incident_sys_ids=[
                    incident["sys_id"] for incident in cluster
                ],
            )

            print("\n" + "-" * 75)
            print(f"CLUSTER {index}: {definition['name']}")
            print("-" * 75)

            print(f"Candidate incidents: {len(cluster)}")
            print(f"Expected supporting incidents: {len(expected_ids)}")

            print("\nExpected supporting incident numbers:")

            for incident_id in sorted(expected_ids):
                print(f"  {number_by_id[incident_id]}")

            start_time = perf_counter()

            try:

                analysis = provider.analyze(
                    problem=problem,
                    incidents=cluster,
                )

            except Exception as exc:

                duration = perf_counter() - start_time

                total_duration += duration

                failed_analyses += 1
                total_missed += len(expected_ids)

                print(f"\nRCA FAILED: " f"{type(exc).__name__}: {exc}")

                print(f"Duration: {duration:.2f} seconds")

                continue

            duration = perf_counter() - start_time

            total_duration += duration
            successful_analyses += 1

            # ------------------------------------------------
            # Evaluate returned evidence
            # ------------------------------------------------

            returned_ids = set(analysis.evidence_incident_sys_ids)

            correct_ids = returned_ids & expected_ids

            incorrect_ids = returned_ids - expected_ids

            missed_ids = expected_ids - returned_ids

            unknown_ids = returned_ids - candidate_ids

            has_duplicate_ids = len(analysis.evidence_incident_sys_ids) != len(
                returned_ids
            )

            total_correct += len(correct_ids)
            total_incorrect += len(incorrect_ids)
            total_missed += len(missed_ids)

            exact_match = returned_ids == expected_ids and not has_duplicate_ids

            if exact_match:
                exact_evidence_matches += 1

            # ------------------------------------------------
            # Evaluate RCA outcome
            # ------------------------------------------------

            root_cause_identified = (
                analysis.status == RCAStatus.COMPLETED
                and analysis.outcome == AnalysisOutcome.ROOT_CAUSE_IDENTIFIED
                and isinstance(analysis.root_cause, str)
                and bool(analysis.root_cause.strip())
            )

            if root_cause_identified:
                root_causes_identified += 1

            # Preliminary structural eligibility only.
            # This is not authorization to create a Problem.

            eligible = (
                root_cause_identified
                and len(returned_ids) >= 5
                and not unknown_ids
                and not has_duplicate_ids
            )

            if eligible:
                eligible_clusters += 1

            # ------------------------------------------------
            # Display RCA results
            # ------------------------------------------------

            print("\nRCA RESULT")

            print(f"Status: {analysis.status.value}")
            print(f"Outcome: {analysis.outcome.value}")
            print(f"Root cause: {analysis.root_cause}")
            print(f"Cause notes: {analysis.cause_notes}")
            print(f"Workaround: {analysis.workaround}")
            print(f"Permanent fix: {analysis.fix_recommendation}")
            print(f"Confidence: {analysis.confidence:.4f}")
            print(f"Duration: {duration:.2f} seconds")

            print("\nRETAINED EVIDENCE")

            if not returned_ids:
                print("  None")

            for incident_id in sorted(returned_ids):

                number = number_by_id.get(
                    incident_id,
                    incident_id,
                )

                marker = "CORRECT" if incident_id in expected_ids else "INCORRECT"

                print(f"  {number} | {marker}")

            print("\nMISSED SUPPORTING INCIDENTS")

            if not missed_ids:
                print("  None")

            for incident_id in sorted(missed_ids):
                print(f"  {number_by_id[incident_id]}")

            print("\nINCORRECTLY RETAINED INCIDENTS")

            if not incorrect_ids:
                print("  None")

            for incident_id in sorted(incorrect_ids):

                print(f"  {number_by_id.get(incident_id, incident_id)}")

            print("\nCLUSTER VALIDATION")

            print(f"Correct evidence: {len(correct_ids)}")
            print(f"Incorrect evidence: {len(incorrect_ids)}")
            print(f"Missed evidence: {len(missed_ids)}")
            print(f"Unknown IDs: {len(unknown_ids)}")
            print(f"Duplicate IDs: {has_duplicate_ids}")
            print(f"Exact evidence match: {exact_match}")
            print(f"Root cause identified: {root_cause_identified}")
            print(f"Structural eligibility: {eligible}")

        # ----------------------------------------------------
        # Calculate provider-level metrics
        # ----------------------------------------------------

        precision = (
            total_correct / (total_correct + total_incorrect)
            if total_correct + total_incorrect
            else 0.0
        )

        recall = total_correct / total_expected if total_expected else 0.0

        f1 = (
            2 * precision * recall / (precision + recall) if precision + recall else 0.0
        )

        # Evidence-selection acceptance criteria.
        # Root-cause text must still be reviewed manually.

        evidence_validation_passed = (
            successful_analyses == len(cluster_definitions)
            and failed_analyses == 0
            and root_causes_identified == len(cluster_definitions)
            and exact_evidence_matches == len(cluster_definitions)
            and eligible_clusters == len(cluster_definitions)
            and total_incorrect == 0
            and total_missed == 0
        )

        summary = {
            "provider": provider_name,
            "initialization_failed": False,
            "successful_analyses": successful_analyses,
            "failed_analyses": failed_analyses,
            "expected_evidence": total_expected,
            "correct_evidence": total_correct,
            "incorrect_evidence": total_incorrect,
            "missed_evidence": total_missed,
            "precision": precision,
            "recall": recall,
            "f1": f1,
            "root_causes_identified": root_causes_identified,
            "exact_evidence_matches": exact_evidence_matches,
            "eligible_clusters": eligible_clusters,
            "duration": total_duration,
            "passed": evidence_validation_passed,
        }

        provider_summaries.append(summary)

        print("\n" + "=" * 75)
        print(f"PROVIDER SUMMARY: {provider_name}")
        print("=" * 75)

        for key, value in summary.items():

            if isinstance(value, float):
                print(f"{key}: {value:.4f}")

            else:
                print(f"{key}: {value}")

    # --------------------------------------------------------
    # Final provider comparison
    # --------------------------------------------------------

    print("\n" + "=" * 75)
    print("FINAL RCA PROVIDER COMPARISON")
    print("=" * 75)

    for summary in provider_summaries:

        if summary["initialization_failed"]:

            print(f"{summary['provider']}: " "INITIALIZATION FAILED")

            continue

        print(
            f"{summary['provider']}: "
            f"precision={summary['precision']:.4f}, "
            f"recall={summary['recall']:.4f}, "
            f"F1={summary['f1']:.4f}, "
            f"correct={summary['correct_evidence']}, "
            f"incorrect={summary['incorrect_evidence']}, "
            f"missed={summary['missed_evidence']}, "
            f"exact_matches={summary['exact_evidence_matches']}/4, "
            f"root_causes={summary['root_causes_identified']}/4, "
            f"eligible={summary['eligible_clusters']}/4, "
            f"duration={summary['duration']:.2f}s"
        )

    print("\nRCA EVIDENCE ACCEPTANCE CHECK")

    for summary in provider_summaries:

        passed = summary.get("passed", False)

        print(f"{summary['provider']}: " f"{'PASSED' if passed else 'FAILED'}")

    print("\nRoot-cause conclusions require manual verification.")
    print("Rule Engine is not expected to identify root causes.")
    print("No ServiceNow records were read or modified.")

    print("\nRCA HOLDOUT VALIDATION COMPLETED")


def main() -> None:

    incidents, labels = build_dataset()

    text_builder = IncidentTextBuilder()

    texts = text_builder.build_batch(incidents)

    print("\n" + "=" * 70)
    print("HYBRID INCIDENT PATTERN CALIBRATION")
    print("=" * 70)

    print(f"Total incidents: {len(incidents)}")

    print(f"Recurring root-cause groups: " f"{len(INCIDENT_GROUPS)}")

    print(f"Independent incidents: " f"{len(INDEPENDENT_INCIDENTS)}")

    print(f"Minimum supporting incidents: " f"{MINIMUM_INCIDENTS}")

    # --------------------------------------------------------
    # Deterministic Baseline
    # --------------------------------------------------------

    deterministic_detector = IncidentPatternDetector()

    deterministic_clusters = deterministic_detector.detect_patterns(
        incidents=incidents,
        minimum_incidents=MINIMUM_INCIDENTS,
    )

    deterministic_metrics = evaluate_clusters(
        incidents,
        labels,
        deterministic_clusters,
    )

    print_cluster_metrics(
        "DETERMINISTIC CLUSTER BASELINE",
        deterministic_metrics,
    )

    # --------------------------------------------------------
    # Actual Embedding Providers
    # --------------------------------------------------------

    providers = get_embedding_providers()

    if not providers:
        raise RuntimeError("No embedding providers are configured.")

    # Evaluate providers independently.
    # Never mix embedding models during calibration.

    for provider in providers:

        orchestrator = EmbeddingOrchestrator(
            providers=[provider],
            batch_size=BATCH_SIZE,
        )

        result = orchestrator.embed(texts)

        print("\n" + "=" * 70)
        print("EMBEDDING PROVIDER INFORMATION")
        print("=" * 70)

        print(f"Provider:   {result.provider_name}")
        print(f"Model:      {result.model_name}")
        print(f"Embeddings: {result.count}")
        print(f"Dimensions: {result.dimensions}")

        cached_orchestrator = CachedEmbeddingOrchestrator(
            texts=texts,
            result=result,
        )

        # ----------------------------------------------------
        # Pairwise Evaluation
        # ----------------------------------------------------

        pairs = calculate_pairwise_scores(
            incidents,
            labels,
            result,
        )

        print(f"\nTotal incident pairs: {len(pairs)}")

        print("Related pairs: " f"{sum(pair['related'] for pair in pairs)}")

        print_similarity_distribution(pairs)

        evaluate_pairwise_detection(pairs)

        evaluate_conflict_detection(pairs)

        print_difficult_pairs(pairs)

        # ----------------------------------------------------
        # Actual Hybrid Detector
        # ----------------------------------------------------

        hybrid_detector = HybridIncidentPatternDetector(
            embedding_orchestrator=cached_orchestrator,
        )

        clusters = hybrid_detector.detect_patterns(
            incidents=incidents,
            minimum_incidents=MINIMUM_INCIDENTS,
        )

        print_clusters(clusters, labels)

        cluster_metrics = evaluate_clusters(
            incidents,
            labels,
            clusters,
        )

        print_cluster_metrics(
            "DEFAULT HYBRID CLUSTER EVALUATION",
            cluster_metrics,
        )

        # ----------------------------------------------------
        # Threshold Calibration
        # ----------------------------------------------------

        evaluate_hybrid_thresholds(
            incidents,
            labels,
            cached_orchestrator,
        )

    print("\n" + "=" * 70)
    print("HYBRID CALIBRATION COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()
