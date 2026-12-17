"""
Manual semantic review-threshold calibration for Problem duplicate detection.

Run from the repository root:
    python -m tests.calibrate_problem_duplicate_similarity

Uses synthetic Problem descriptions only and the configured LOCAL Ollama
embedding provider. No Gemini calls, ServiceNow requests, or record mutations.

This is a small exploratory benchmark, not an automated pytest test and not
a justification for autonomous duplicate decisions or Problem creation.
"""

from dataclasses import dataclass
from time import perf_counter

from app.application.problem.duplicate_detector import (
    DuplicateDecision,
    ProblemDuplicateDetector,
)
from app.application.problem.embedding_orchestrator import EmbeddingOrchestrator
from app.application.problem.semantic_similarity import cosine_similarity
from app.domain.problem.entities import Problem, RCAAnalysis
from app.domain.problem.enums import AnalysisOutcome, ProblemState, RCAStatus
from app.infrastructure.ai.providers.ollama_embedding import OllamaEmbeddingProvider


@dataclass(frozen=True)
class ComparisonCase:
    case_id: str
    group: str
    partition: str
    symptom: str
    cause: str
    existing_symptom: str
    existing_cause: str
    category: str
    existing_category: str
    same_ci: bool | None
    needs_review: bool


@dataclass(frozen=True)
class ScoredCase:
    case: ComparisonCase
    baseline: DuplicateDecision
    symptom_score: float
    causal_score: float


@dataclass(frozen=True)
class Metrics:
    tp: int = 0
    tn: int = 0
    fp: int = 0
    fn: int = 0

    @property
    def precision(self) -> float:
        return self.tp / (self.tp + self.fp) if self.tp + self.fp else 0.0

    @property
    def recall(self) -> float:
        return self.tp / (self.tp + self.fn) if self.tp + self.fn else 0.0

    @property
    def f1(self) -> float:
        denominator = 2 * self.tp + self.fp + self.fn
        return (2 * self.tp / denominator) if denominator else 0.0


# Each independent group has two review-worthy and three distinct comparisons:
# a paraphrase with missing CI evidence, a competing explanation, a lexical
# within-domain negative, a differently worded within-domain negative, and an
# unrelated negative. The split is fixed by failure family, not by pair.
# Review-worthy means a human should compare the two records, NOT that a
# shared root cause has been proved. Related competing causes require review.
#
# Tuple format:
# group, category, candidate symptom, candidate cause,
# [(existing symptom, existing cause, category, same_ci, needs_review), ...]
_GROUPS: list[
    tuple[str, str, str, str, list[tuple[str, str, str, bool | None, bool]]]
] = [
    (
        "database-auth",
        "database",
        "Database connection rejected",
        "Expired service account credentials",
        [
            (
                "SQL login denied",
                "Application password validity lapsed",
                "database",
                None,
                True,
            ),
            (
                "Database connection rejected",
                "Database account locked by login policy",
                "database",
                True,
                True,
            ),
            (
                "Database reporting query stalls",
                "Missing index on reporting table",
                "database",
                False,
                False,
            ),
            (
                "SQL reporting query stalls",
                "Missing index on transaction table",
                "database",
                False,
                False,
            ),
            (
                "Monitor display flickering",
                "Loose video cable",
                "hardware",
                False,
                False,
            ),
        ],
    ),
    (
        "portal-health",
        "software",
        "Customer portal returns gateway errors",
        "Incorrect load balancer health probe",
        [
            (
                "Web storefront unavailable",
                "Backend marked unhealthy by misconfigured checks",
                "software",
                None,
                True,
            ),
            (
                "Customer portal returns gateway errors",
                "Application workers stopped unexpectedly",
                "software",
                True,
                True,
            ),
            (
                "Portal search results missing products",
                "Stale search index after import",
                "software",
                False,
                False,
            ),
            (
                "Storefront product search incomplete",
                "Stale catalog index after import",
                "software",
                False,
                False,
            ),
            (
                "Printer feeds multiple sheets",
                "Worn paper separator pad",
                "hardware",
                False,
                False,
            ),
        ],
    ),
    (
        "queue-consumer",
        "software",
        "Notification backlog increases",
        "Message queue consumer stopped",
        [
            (
                "Outbound alerts arrive late",
                "Event processing worker not running",
                "software",
                None,
                True,
            ),
            (
                "Notification backlog increases",
                "Broker throughput limited by rate policy",
                "software",
                True,
                True,
            ),
            (
                "Notification preference form fails",
                "Invalid client validation expression",
                "software",
                False,
                False,
            ),
            (
                "Alert preference form fails",
                "Invalid client validation expression",
                "software",
                False,
                False,
            ),
            (
                "Laptop keyboard keys stick",
                "Liquid residue beneath keycaps",
                "hardware",
                False,
                False,
            ),
        ],
    ),
    (
        "dns-resolution",
        "network",
        "Corporate hostname lookup fails",
        "Incorrect recursive DNS forwarding configuration",
        [
            (
                "Internal domains cannot resolve",
                "Resolver forwards requests to wrong upstream nameserver",
                "network",
                None,
                True,
            ),
            (
                "Corporate hostname lookup fails",
                "Authoritative zone records deleted",
                "network",
                True,
                True,
            ),
            (
                "Network upload speed reduced",
                "Duplex mismatch on ethernet uplink",
                "network",
                False,
                False,
            ),
            (
                "Uplink bandwidth degraded",
                "Duplex mismatch on ethernet switch",
                "network",
                False,
                False,
            ),
            (
                "Invoice PDF layout incorrect",
                "Report template font substitution",
                "software",
                False,
                False,
            ),
        ],
    ),
    (
        "certificate",
        "network",
        "Secure API requests rejected",
        "Expired TLS server certificate",
        [
            (
                "HTTPS handshake unsuccessful",
                "Endpoint presented a lapsed digital credential",
                "network",
                None,
                True,
            ),
            (
                "Secure API requests rejected",
                "Client does not trust issuing certificate authority",
                "network",
                True,
                True,
            ),
            (
                "API response pagination incorrect",
                "Off-by-one error in list endpoint",
                "software",
                False,
                False,
            ),
            (
                "Endpoint list pagination inaccurate",
                "Off-by-one error in result slicing",
                "software",
                False,
                False,
            ),
            (
                "Desktop audio crackles",
                "Defective speaker connector",
                "hardware",
                False,
                False,
            ),
        ],
    ),
    (
        "disk-capacity",
        "hardware",
        "Application cannot write files",
        "Filesystem capacity exhausted by retained logs",
        [
            (
                "File saves fail on server",
                "Volume filled with accumulated journal data",
                "hardware",
                None,
                True,
            ),
            (
                "Application cannot write files",
                "Storage mount switched to read-only",
                "hardware",
                True,
                True,
            ),
            (
                "Application exports wrong filename",
                "Incorrect filename formatting expression",
                "software",
                False,
                False,
            ),
            (
                "Document export names malformed",
                "Incorrect filename formatting expression",
                "software",
                False,
                False,
            ),
            (
                "Conference microphone muted",
                "Incorrect meeting input device selected",
                "hardware",
                False,
                False,
            ),
        ],
    ),
    # Holdout: entirely different failure families.
    (
        "clock-skew",
        "software",
        "Authentication tokens rejected as invalid",
        "Server clock drift exceeds validation tolerance",
        [
            (
                "Users cannot establish sessions",
                "Host time desynchronization invalidates signed assertions",
                "software",
                None,
                True,
            ),
            (
                "Authentication tokens rejected as invalid",
                "Incorrect signing key deployed",
                "software",
                True,
                True,
            ),
            (
                "Authentication page spacing incorrect",
                "Broken stylesheet rule",
                "software",
                False,
                False,
            ),
            (
                "Login interface spacing incorrect",
                "Broken stylesheet rule",
                "software",
                False,
                False,
            ),
            (
                "Scanner produces blurred images",
                "Dirty optical sensor glass",
                "hardware",
                False,
                False,
            ),
        ],
    ),
    (
        "firewall-policy",
        "network",
        "Application traffic to backend blocked",
        "Firewall access rule denies destination port",
        [
            (
                "Service cannot reach upstream host",
                "Network security policy drops required TCP connections",
                "network",
                None,
                True,
            ),
            (
                "Application traffic to backend blocked",
                "Backend host route absent",
                "network",
                True,
                True,
            ),
            (
                "Network interface reports packet errors",
                "Damaged ethernet connector",
                "network",
                False,
                False,
            ),
            (
                "Ethernet interface reports packet errors",
                "Damaged cable connector",
                "network",
                False,
                False,
            ),
            (
                "Spreadsheet import misreads dates",
                "Regional date format not supported",
                "software",
                False,
                False,
            ),
        ],
    ),
    (
        "authorization",
        "software",
        "Employee dashboard access forbidden",
        "Required application role removed during provisioning",
        [
            (
                "Staff unable to open reporting workspace",
                "Entitlement omitted by identity synchronization",
                "software",
                None,
                True,
            ),
            (
                "Employee dashboard access forbidden",
                "Tenant authorization mapping incorrect",
                "software",
                True,
                True,
            ),
            (
                "Employee dashboard chart colors wrong",
                "Incorrect visualization palette",
                "software",
                False,
                False,
            ),
            (
                "Reporting workspace chart colors wrong",
                "Incorrect visualization palette",
                "software",
                False,
                False,
            ),
            (
                "Wireless mouse randomly disconnects",
                "Depleted peripheral battery",
                "hardware",
                False,
                False,
            ),
        ],
    ),
    (
        "memory-leak",
        "software",
        "Background application repeatedly crashes",
        "Memory leak exhausts process heap",
        [
            (
                "Worker exits after prolonged operation",
                "Unreleased allocated objects consume runtime capacity",
                "software",
                None,
                True,
            ),
            (
                "Background application repeatedly crashes",
                "Unhandled exception in scheduler callback",
                "software",
                True,
                True,
            ),
            (
                "Application exports duplicate rows",
                "Incorrect SQL join cardinality",
                "database",
                False,
                False,
            ),
            (
                "Scheduled task exports duplicate rows",
                "Incorrect SQL join cardinality",
                "database",
                False,
                False,
            ),
            (
                "Desktop screen shows vertical lines",
                "Damaged display panel",
                "hardware",
                False,
                False,
            ),
        ],
    ),
]


def build_cases() -> list[ComparisonCase]:
    cases = []
    for index, (group, category, symptom, cause, alternatives) in enumerate(_GROUPS):
        partition = "calibration" if index < 6 else "holdout"
        for number, (
            other_symptom,
            other_cause,
            other_category,
            same_ci,
            review,
        ) in enumerate(alternatives, start=1):
            cases.append(
                ComparisonCase(
                    case_id=f"{group}-{number}",
                    group=group,
                    partition=partition,
                    symptom=symptom,
                    cause=cause,
                    existing_symptom=other_symptom,
                    existing_cause=other_cause,
                    category=category,
                    existing_category=other_category,
                    same_ci=same_ci,
                    needs_review=review,
                )
            )
    return cases


def deterministic_decision(
    detector: ProblemDuplicateDetector, case: ComparisonCase
) -> DuplicateDecision:
    candidate = Problem(
        short_description=case.symptom,
        description="Synthetic recurring incident pattern.",
        category=case.category,
        configuration_item="a" * 32,
    )
    analysis = RCAAnalysis(
        status=RCAStatus.COMPLETED,
        outcome=AnalysisOutcome.ROOT_CAUSE_IDENTIFIED,
        root_cause=case.cause,
        cause_notes="Synthetic evidence for calibration only.",
        confidence=0.95,
    )
    existing_problem = {
        "sys_id": "b" * 32,
        "short_description": case.existing_symptom,
        "cause_notes": case.existing_cause,
        "category": case.existing_category,
        "cmdb_ci": (
            None if case.same_ci is None else ("a" if case.same_ci else "c") * 32
        ),
        "state": ProblemState.ROOT_CAUSE_ANALYSIS.value,
    }

    return detector.detect_duplicate(
        candidate=candidate,
        analysis=analysis,
        supporting_incidents=[],
        existing_problems=[existing_problem],
    ).decision


def cleaned_texts(case: ComparisonCase) -> tuple[str, str, str, str]:
    """Use exactly the duplicate detector's semantic input preparation."""

    detector = ProblemDuplicateDetector
    return (
        detector._semantic_symptom_text(case.symptom),
        detector._semantic_causal_text(case.cause),
        detector._semantic_symptom_text(case.existing_symptom),
        detector._semantic_causal_text(case.existing_cause),
    )


def evaluate(
    records: list[ScoredCase],
    thresholds: tuple[float, float] | None,
) -> Metrics:
    """Evaluate non-DISTINCT screening, not automatic duplicate confirmation."""

    tp = tn = fp = fn = 0
    for record in records:
        flagged = record.baseline != DuplicateDecision.DISTINCT

        if not flagged and thresholds is not None:
            symptom_threshold, causal_threshold = thresholds
            flagged = (
                record.symptom_score >= symptom_threshold
                or record.causal_score >= causal_threshold
            )

        if record.case.needs_review:
            if flagged:
                tp += 1
            else:
                fn += 1
        elif flagged:
            fp += 1
        else:
            tn += 1

    return Metrics(tp=tp, tn=tn, fp=fp, fn=fn)


def choose_thresholds(
    records: list[ScoredCase],
    current: tuple[float, float],
) -> tuple[float, float] | None:
    """Tune ONLY on deterministic DISTINCT calibration cases.

    Review-screening policy: first minimize missed review-worthy pairs;
    among ties minimize unnecessary reviews, then prefer values close to
    the current configuration. The holdout is never used for selection.
    """

    eligible = [r for r in records if r.baseline == DuplicateDecision.DISTINCT]
    if not eligible or len({r.case.needs_review for r in eligible}) != 2:
        return None

    grid = sorted({*(i / 100 for i in range(40, 100, 5)), *current})

    def rank(thresholds: tuple[float, float]) -> tuple[int, int, float, float, float]:
        metrics = evaluate(eligible, thresholds)
        distance = abs(thresholds[0] - current[0]) + abs(thresholds[1] - current[1])
        return (
            metrics.fn,
            metrics.fp,
            distance,
            -thresholds[0],
            -thresholds[1],
        )

    threshold_pairs: list[tuple[float, float]] = [
        (symptom, causal) for symptom in grid for causal in grid
    ]

    return min(threshold_pairs, key=rank)


def print_metrics(label: str, metrics: Metrics) -> None:
    print(
        f"{label:<27} "
        f"TP={metrics.tp:2d} TN={metrics.tn:2d} "
        f"FP={metrics.fp:2d} FN={metrics.fn:2d} "
        f"precision={metrics.precision:.3f} "
        f"recall={metrics.recall:.3f} F1={metrics.f1:.3f}"
    )


def print_partition_summary(
    name: str,
    records: list[ScoredCase],
    current: tuple[float, float],
    proposed: tuple[float, float] | None,
) -> None:
    eligible = [r for r in records if r.baseline == DuplicateDecision.DISTINCT]
    print(f"\n{name.upper()} — {len(records)} pairs")
    print("All pairs (deterministic safeguards + optional semantic review)")
    print_metrics("Deterministic only", evaluate(records, None))
    print_metrics("Current thresholds", evaluate(records, current))
    if proposed is not None:
        print_metrics("Proposed thresholds", evaluate(records, proposed))

    print(
        f"\nIncremental semantic subset: {len(eligible)} deterministic DISTINCT pairs "
        f"({sum(r.case.needs_review for r in eligible)} review-worthy, "
        f"{sum(not r.case.needs_review for r in eligible)} distinct)"
    )
    if not eligible:
        print("No eligible pairs; incremental calibration is not meaningful.")
        return

    print_metrics("Current thresholds", evaluate(eligible, current))
    if proposed is not None:
        print_metrics("Proposed thresholds", evaluate(eligible, proposed))

    if len({r.case.needs_review for r in eligible}) != 2:
        print("Warning: only one label in incremental subset; metrics are limited.")


def main() -> None:
    print("=" * 78)
    print("PROBLEM DUPLICATE SEMANTIC REVIEW CALIBRATION (LOCAL OLLAMA)")
    print("=" * 78)

    cases = build_cases()
    detector = ProblemDuplicateDetector()
    case_texts = {case.case_id: cleaned_texts(case) for case in cases}
    texts = list(dict.fromkeys(text for group in case_texts.values() for text in group))

    if not texts or any(not text for text in texts):
        raise ValueError(
            "Synthetic calibration texts must be meaningful and non-empty."
        )

    print(f"Synthetic pairs: {len(cases)} | Unique texts: {len(texts)}")
    print("Generating embeddings using only the configured Ollama provider.")

    # Direct provider construction intentionally prevents cloud fallback and
    # isolates the specific embedding model being calibrated.
    orchestrator = EmbeddingOrchestrator(
        providers=[OllamaEmbeddingProvider()],
        batch_size=32,
    )
    started = perf_counter()
    result = orchestrator.embed(texts)
    elapsed = perf_counter() - started

    if len(result.embeddings) != len(texts):
        raise ValueError("Embedding count does not match calibration inputs.")

    key = (
        result.provider_name.strip().casefold(),
        result.model_name.strip().casefold(),
    )
    current = detector._SEMANTIC_REVIEW_THRESHOLDS.get(key)
    if current is None:
        print(f"Unsupported model for duplicate thresholds: {key}")
        print("No threshold recommendation generated.")
        return

    vectors = dict(zip(texts, result.embeddings))
    print(f"Provider: {result.provider_name}")
    print(f"Model: {result.model_name}")
    print(f"Embedding count: {len(result.embeddings)}")
    print(f"Time: {elapsed:.2f}s")
    print(f"Current symptom threshold: {current[0]:.2f}")
    print(f"Current causal threshold: {current[1]:.2f}")

    records: list[ScoredCase] = []
    for case in cases:
        symptom, cause, other_symptom, other_cause = case_texts[case.case_id]
        records.append(
            ScoredCase(
                case=case,
                baseline=deterministic_decision(detector, case),
                symptom_score=cosine_similarity(
                    vectors[symptom], vectors[other_symptom]
                ),
                causal_score=cosine_similarity(vectors[cause], vectors[other_cause]),
            )
        )

    calibration = [
        record for record in records if record.case.partition == "calibration"
    ]
    holdout = [record for record in records if record.case.partition == "holdout"]
    assert not ({r.case.group for r in calibration} & {r.case.group for r in holdout})

    proposed = choose_thresholds(calibration, current)

    print("\nPAIR SCORES")
    print(
        f"{'Case':<26} {'Split':<12} {'Expected':<9} {'Baseline':<15} {'Symptom':>8} {'Cause':>8}"
    )
    for record in records:
        print(
            f"{record.case.case_id:<26} "
            f"{record.case.partition:<12} "
            f"{'review' if record.case.needs_review else 'distinct':<9} "
            f"{record.baseline.value:<15} "
            f"{record.symptom_score:8.4f} {record.causal_score:8.4f}"
        )

    if proposed is None:
        print("\nInsufficient calibration evidence for threshold selection.")
    else:
        print(
            f"\nExploratory proposal: symptom={proposed[0]:.2f}, cause={proposed[1]:.2f}"
        )
        print(
            "Selected on calibration pairs only; not applied to application settings."
        )

    print_partition_summary("calibration", calibration, current, proposed)
    print_partition_summary("holdout", holdout, current, proposed)

    print("\nHOLDOUT MISCLASSIFICATIONS (CURRENT THRESHOLDS)")
    for record in holdout:
        metrics = evaluate([record], current)
        if metrics.fp or metrics.fn:
            print(
                f"{'UNNECESSARY REVIEW' if metrics.fp else 'MISSED REVIEW':<20} "
                f"{record.case.case_id}: {record.case.symptom} | {record.case.existing_symptom}"
            )

    if proposed is not None:
        before = evaluate(holdout, current)
        after = evaluate(holdout, proposed)
        print("\nHOLDOUT COMPARISON")
        print(f"Missed review-worthy pairs: {before.fn} -> {after.fn}")
        print(f"Unnecessary reviews: {before.fp} -> {after.fp}")
        if after.fn:
            print("Proposal misses holdout positives; do not adopt automatically.")
        elif after.fp > before.fp:
            print("Proposal increases unnecessary reviews; inspect trade-off manually.")
        else:
            print("Exploratory result only; inspect cases before adopting thresholds.")

    print("\nIMPORTANT")
    print("Synthetic labels measure review screening, not verified common root causes.")
    print("Baseline false positives cannot be removed by semantic thresholds.")
    print("The dataset is small; these scores cannot certify production accuracy.")
    print("No settings, ServiceNow records, or incident associations were modified.")


if __name__ == "__main__":
    main()
