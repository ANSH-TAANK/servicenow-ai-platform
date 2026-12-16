"""
Semantic Similarity Calibration

Purpose:
- Evaluate semantic similarity using synthetic incidents.
- Compare related and unrelated incident pairs.
- Measure precision, recall, F1-score and accuracy.
- Identify candidate semantic similarity thresholds.

This script makes actual embedding API requests.
It does not read or modify ServiceNow records.
"""

from itertools import combinations
from statistics import mean

from app.application.problem.embedding_orchestrator import EmbeddingOrchestrator
from app.application.problem.semantic_similarity import cosine_similarity
from app.infrastructure.ai.embedding_factory import get_embedding_providers

# ============================================================
# Synthetic Incident Dataset
# ============================================================


INCIDENT_GROUPS = {
    "database_connection_exhaustion": [
        "Production database connection pool exhausted.",
        "Maximum database connections reached.",
        "Payment API returning 504 errors because all database connections are occupied.",
        "Reporting queries consuming all available database sessions.",
        "Application unable to acquire a database connection from the pool.",
    ],
    "dns_resolution_failure": [
        "Internal DNS server failing to resolve application hostnames.",
        "Users unable to access internal websites due to DNS lookup failures.",
        "Payment API unavailable because its hostname cannot be resolved.",
        "Name resolution requests timing out on the corporate network.",
        "Applications returning host not found errors due to DNS server failure.",
    ],
    "expired_authentication_certificate": [
        "Single sign-on failing because the authentication certificate expired.",
        "Users unable to authenticate due to an expired SAML signing certificate.",
        "Identity provider rejecting login requests after certificate expiration.",
        "SSO authentication interrupted by an invalid expired certificate.",
        "Employee portal login failures caused by expired identity federation credentials.",
    ],
    "printer_paper_jam": [
        "Office printer reporting a paper jam.",
        "Print jobs blocked because paper is stuck inside the printer.",
        "Documents cannot be printed due to a jammed paper feed.",
        "Printer rollers unable to move trapped paper.",
        "Printing service interrupted by a physical paper obstruction.",
    ],
    "application_memory_leak": [
        "Application process consuming increasing memory due to a memory leak.",
        "Production service crashing after exhausting available RAM.",
        "Payment API returning 504 errors due to uncontrolled application memory growth.",
        "Application heap usage continuously increasing without releasing memory.",
        "Backend service becoming unresponsive because of unreleased memory allocations.",
    ],
}


# ============================================================
# Candidate Thresholds
# ============================================================


THRESHOLDS = [
    0.40,
    0.45,
    0.50,
    0.55,
    0.60,
    0.65,
    0.70,
    0.75,
    0.80,
    0.85,
    0.90,
]


# ============================================================
# Dataset Preparation
# ============================================================


def build_dataset() -> list[dict]:

    incidents = []

    for group, descriptions in INCIDENT_GROUPS.items():

        for description in descriptions:

            incidents.append(
                {
                    "group": group,
                    "description": description,
                }
            )

    return incidents


# ============================================================
# Pairwise Similarity Calculation
# ============================================================


def calculate_pairwise_scores(
    incidents: list[dict],
    embeddings: list[list[float]],
) -> list[dict]:

    if len(incidents) != len(embeddings):
        raise ValueError("Incident count and embedding count must match.")

    pairs = []

    for i, j in combinations(range(len(incidents)), 2):

        incident_a = incidents[i]
        incident_b = incidents[j]

        similarity = cosine_similarity(
            embeddings[i],
            embeddings[j],
        )

        pairs.append(
            {
                "incident_a": incident_a["description"],
                "incident_b": incident_b["description"],
                "group_a": incident_a["group"],
                "group_b": incident_b["group"],
                "similarity": similarity,
                "related": (incident_a["group"] == incident_b["group"]),
            }
        )

    return pairs


# ============================================================
# Threshold Evaluation
# ============================================================


def evaluate_threshold(
    pairs: list[dict],
    threshold: float,
) -> dict:

    tp = 0
    tn = 0
    fp = 0
    fn = 0

    for pair in pairs:

        predicted_related = pair["similarity"] >= threshold

        actually_related = pair["related"]

        if predicted_related and actually_related:
            tp += 1

        elif predicted_related and not actually_related:
            fp += 1

        elif not predicted_related and actually_related:
            fn += 1

        else:
            tn += 1

    precision = tp / (tp + fp) if tp + fp > 0 else 0.0

    recall = tp / (tp + fn) if tp + fn > 0 else 0.0

    f1_score = (
        2 * precision * recall / (precision + recall) if precision + recall > 0 else 0.0
    )

    accuracy = (tp + tn) / len(pairs) if pairs else 0.0

    return {
        "threshold": threshold,
        "tp": tp,
        "tn": tn,
        "fp": fp,
        "fn": fn,
        "precision": precision,
        "recall": recall,
        "f1_score": f1_score,
        "accuracy": accuracy,
    }


# ============================================================
# Similarity Distribution
# ============================================================


def print_similarity_distribution(
    pairs: list[dict],
) -> None:

    related_scores = [pair["similarity"] for pair in pairs if pair["related"]]

    unrelated_scores = [pair["similarity"] for pair in pairs if not pair["related"]]

    print("\n" + "=" * 70)
    print("SIMILARITY DISTRIBUTION")
    print("=" * 70)

    print("\nRelated incident pairs:")
    print(f"Count:   {len(related_scores)}")
    print(f"Minimum: {min(related_scores):.4f}")
    print(f"Maximum: {max(related_scores):.4f}")
    print(f"Average: {mean(related_scores):.4f}")

    print("\nUnrelated incident pairs:")
    print(f"Count:   {len(unrelated_scores)}")
    print(f"Minimum: {min(unrelated_scores):.4f}")
    print(f"Maximum: {max(unrelated_scores):.4f}")
    print(f"Average: {mean(unrelated_scores):.4f}")


# ============================================================
# Threshold Results
# ============================================================


def print_threshold_results(
    pairs: list[dict],
) -> dict:

    results = [evaluate_threshold(pairs, threshold) for threshold in THRESHOLDS]

    print("\n" + "=" * 95)
    print("THRESHOLD CALIBRATION RESULTS")
    print("=" * 95)

    print(
        f"{'Threshold':<12}"
        f"{'TP':<6}"
        f"{'TN':<6}"
        f"{'FP':<6}"
        f"{'FN':<6}"
        f"{'Precision':<12}"
        f"{'Recall':<12}"
        f"{'F1':<12}"
        f"{'Accuracy':<12}"
    )

    print("-" * 95)

    for result in results:

        print(
            f"{result['threshold']:<12.2f}"
            f"{result['tp']:<6}"
            f"{result['tn']:<6}"
            f"{result['fp']:<6}"
            f"{result['fn']:<6}"
            f"{result['precision']:<12.4f}"
            f"{result['recall']:<12.4f}"
            f"{result['f1_score']:<12.4f}"
            f"{result['accuracy']:<12.4f}"
        )

    # Prefer higher precision when F1 scores are equal.
    best_result = max(
        results,
        key=lambda result: (
            result["f1_score"],
            result["precision"],
            result["threshold"],
        ),
    )

    print("\n" + "=" * 70)
    print("BEST INITIAL THRESHOLD BY F1 SCORE")
    print("=" * 70)

    print(f"Threshold: {best_result['threshold']:.2f}")
    print(f"Precision: {best_result['precision']:.4f}")
    print(f"Recall:    {best_result['recall']:.4f}")
    print(f"F1 Score:  {best_result['f1_score']:.4f}")
    print(f"Accuracy:  {best_result['accuracy']:.4f}")
    print(f"False positives: {best_result['fp']}")
    print(f"False negatives: {best_result['fn']}")

    return best_result


# ============================================================
# Difficult Incident Comparisons
# ============================================================


def print_difficult_pairs(
    pairs: list[dict],
) -> None:

    unrelated_pairs = sorted(
        [pair for pair in pairs if not pair["related"]],
        key=lambda pair: pair["similarity"],
        reverse=True,
    )

    related_pairs = sorted(
        [pair for pair in pairs if pair["related"]],
        key=lambda pair: pair["similarity"],
    )

    print("\n" + "=" * 70)
    print("TOP 5 MOST SIMILAR UNRELATED PAIRS")
    print("=" * 70)

    for pair in unrelated_pairs[:5]:

        print(f"\nSimilarity: {pair['similarity']:.4f}")
        print(f"A: {pair['incident_a']}")
        print(f"B: {pair['incident_b']}")

    print("\n" + "=" * 70)
    print("TOP 5 LEAST SIMILAR RELATED PAIRS")
    print("=" * 70)

    for pair in related_pairs[:5]:

        print(f"\nSimilarity: {pair['similarity']:.4f}")
        print(f"A: {pair['incident_a']}")
        print(f"B: {pair['incident_b']}")


# ============================================================
# Main Calibration Workflow
# ============================================================


def main() -> None:

    incidents = build_dataset()

    texts = [incident["description"] for incident in incidents]

    providers = get_embedding_providers()

    if not providers:
        raise RuntimeError("No embedding providers are configured.")

    print("\n" + "=" * 70)
    print("SEMANTIC SIMILARITY CALIBRATION")
    print("=" * 70)

    print(f"Total incidents: {len(incidents)}")
    print(f"Incident groups: {len(INCIDENT_GROUPS)}")

    # Calibrate each provider independently.
    # Do not allow automatic cross-model fallback.
    for provider in providers:

        orchestrator = EmbeddingOrchestrator(
            providers=[provider],
            batch_size=16,
        )

        result = orchestrator.embed(texts)

        print("\n" + "=" * 70)
        print("PROVIDER INFORMATION")
        print("=" * 70)

        print(f"Provider:   {result.provider_name}")
        print(f"Model:      {result.model_name}")
        print(f"Embeddings: {result.count}")
        print(f"Dimensions: {result.dimensions}")

        pairs = calculate_pairwise_scores(
            incidents=incidents,
            embeddings=result.embeddings,
        )

        print(f"Total incident pairs: {len(pairs)}")

        print_similarity_distribution(pairs)

        print_threshold_results(pairs)

        print_difficult_pairs(pairs)

    print("\n" + "=" * 70)
    print("CALIBRATION COMPLETED")
    print("=" * 70)


if __name__ == "__main__":
    main()
