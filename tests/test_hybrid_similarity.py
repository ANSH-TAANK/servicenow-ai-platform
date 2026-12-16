"""
Unit tests for HybridSimilarityEngine.

Coverage:
- Semantic score validation.
- Lexical similarity calculations.
- Resolution similarity calculations.
- Metadata similarity calculations.
- Combined hybrid scoring.
- Model-specific semantic thresholds.
- Missing evidence handling.
- Qualification rules.
- Custom similarity configuration.
- Result immutability.

No external AI or ServiceNow API calls are required.
"""

from dataclasses import FrozenInstanceError

import pytest

from app.application.problem.hybrid_similarity import (
    HybridSimilarityEngine,
    HybridSimilarityResult,
)
from app.application.problem.hybrid_similarity_config import (
    HybridSimilarityConfig,
    get_semantic_similarity_config,
)

# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def engine() -> HybridSimilarityEngine:
    return HybridSimilarityEngine(
        semantic_config=get_semantic_similarity_config(
            "ollama",
            "nomic-embed-text",
        ),
    )


@pytest.fixture
def gemini_engine() -> HybridSimilarityEngine:
    return HybridSimilarityEngine(
        semantic_config=get_semantic_similarity_config(
            "gemini",
            "gemini-embedding-001",
        ),
    )


@pytest.fixture
def complete_incident() -> dict:
    return {
        "sys_id": "00000000000000000000000000000001",
        "short_description": ("Database connection pool exhausted"),
        "description": ("Reporting queries exhausted database connections"),
        "close_notes": ("Optimized reporting queries restored database connections"),
        "category": "database",
        "subcategory": "sql server",
        "cmdb_ci": "production_database",
        "business_service": "payment_service",
        "assignment_group": "database_support",
    }


# ============================================================
# Semantic Score Validation
# ============================================================


@pytest.mark.parametrize(
    "semantic_score",
    [-1.0, -0.5, 0.0, 0.60, 0.75, 1.0],
)
def test_valid_semantic_scores(
    engine,
    semantic_score,
):
    result = engine.calculate(
        {},
        {},
        semantic_score,
    )

    assert result.semantic_score == pytest.approx(semantic_score)


@pytest.mark.parametrize(
    "semantic_score",
    [True, False, None, "0.85", [], {}],
)
def test_non_numeric_semantic_scores(
    engine,
    semantic_score,
):
    with pytest.raises(
        ValueError,
        match="Semantic similarity must be numeric",
    ):
        engine.calculate(
            {},
            {},
            semantic_score,
        )


@pytest.mark.parametrize(
    "semantic_score",
    [
        float("nan"),
        float("inf"),
        float("-inf"),
    ],
)
def test_non_finite_semantic_scores(
    engine,
    semantic_score,
):
    with pytest.raises(
        ValueError,
        match="Semantic similarity must be finite",
    ):
        engine.calculate(
            {},
            {},
            semantic_score,
        )


@pytest.mark.parametrize(
    "semantic_score",
    [-1.01, 1.01, -2.0, 2.0],
)
def test_out_of_range_semantic_scores(
    engine,
    semantic_score,
):
    with pytest.raises(
        ValueError,
        match="Semantic similarity must be between -1 and 1",
    ):
        engine.calculate(
            {},
            {},
            semantic_score,
        )


def test_integer_semantic_score_is_accepted(engine):
    result = engine.calculate(
        {},
        {},
        1,
    )

    assert result.semantic_score == 1.0
    assert isinstance(result.semantic_score, float)


# ============================================================
# Lexical Similarity
# ============================================================


def test_identical_lexical_evidence(
    engine,
    complete_incident,
):
    result = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        0.85,
    )

    assert result.lexical_score == pytest.approx(1.0)
    assert result.lexical_available is True


def test_identical_short_description_only(engine):
    incident = {
        "short_description": "Database connection timeout",
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        0.85,
    )

    assert result.lexical_score == pytest.approx(0.45)
    assert result.lexical_available is True


def test_identical_description_only(engine):
    incident = {
        "description": "Database connection timeout",
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        0.85,
    )

    assert result.lexical_score == pytest.approx(0.55)
    assert result.lexical_available is True


def test_partial_short_description_similarity(engine):
    first = {
        "short_description": "database connection timeout",
    }

    second = {
        "short_description": "database connection failure",
    }

    result = engine.calculate(
        first,
        second,
        0.85,
    )

    # Jaccard similarity = 2 / 4 = 0.50.
    # Short description contribution = 0.50 * 0.45.

    assert result.lexical_score == pytest.approx(0.225)
    assert result.lexical_available is True


def test_partial_description_similarity(engine):
    first = {
        "description": "database connection timeout",
    }

    second = {
        "description": "database connection failure",
    }

    result = engine.calculate(
        first,
        second,
        0.85,
    )

    assert result.lexical_score == pytest.approx(0.275)
    assert result.lexical_available is True


def test_combined_lexical_similarity(engine):
    first = {
        "short_description": "database connection timeout",
        "description": "database connection timeout",
    }

    second = {
        "short_description": "database connection timeout",
        "description": "database connection failure",
    }

    result = engine.calculate(
        first,
        second,
        0.85,
    )

    expected = 1.0 * 0.45 + 0.50 * 0.55

    assert result.lexical_score == pytest.approx(expected)


def test_unrelated_lexical_evidence(engine):
    first = {
        "short_description": "database connection timeout",
        "description": "database connection failure",
    }

    second = {
        "short_description": "printer paper jam",
        "description": "damaged printer rollers",
    }

    result = engine.calculate(
        first,
        second,
        0.85,
    )

    assert result.lexical_score == 0.0

    # Evidence exists, but it does not match.

    assert result.lexical_available is True


def test_missing_lexical_evidence(engine):
    result = engine.calculate(
        {},
        {},
        0.85,
    )

    assert result.lexical_score == 0.0
    assert result.lexical_available is False


def test_one_sided_lexical_evidence(engine):
    result = engine.calculate(
        {"short_description": "Database timeout"},
        {},
        0.85,
    )

    assert result.lexical_score == 0.0
    assert result.lexical_available is False


def test_lexical_comparison_ignores_case(engine):
    result = engine.calculate(
        {"short_description": "DATABASE CONNECTION TIMEOUT"},
        {"short_description": "database connection timeout"},
        0.85,
    )

    assert result.lexical_score == pytest.approx(0.45)


def test_lexical_comparison_normalizes_punctuation(engine):
    result = engine.calculate(
        {"short_description": "Database-connection timeout!"},
        {"short_description": "Database connection timeout"},
        0.85,
    )

    assert result.lexical_score == pytest.approx(0.45)


@pytest.mark.parametrize(
    "invalid_text",
    [None, "", "   ", 123, True, [], {}],
)
def test_invalid_lexical_text_is_ignored(
    engine,
    invalid_text,
):
    incident = {
        "short_description": invalid_text,
        "description": invalid_text,
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        0.85,
    )

    assert result.lexical_score == 0.0
    assert result.lexical_available is False


def test_punctuation_only_text_is_unavailable(engine):
    result = engine.calculate(
        {"short_description": "!!!"},
        {"short_description": "???"},
        0.85,
    )

    assert result.lexical_score == 0.0
    assert result.lexical_available is False


def test_missing_lexical_weight_is_not_redistributed(engine):
    incident = {
        "short_description": "Database timeout",
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        1.0,
    )

    assert result.lexical_score == pytest.approx(0.45)
    assert result.lexical_score < 1.0


# ============================================================
# Resolution Similarity
# ============================================================


def test_identical_resolution_notes(engine):
    incident = {
        "close_notes": ("Optimized reporting queries restored connections"),
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        0.85,
    )

    assert result.resolution_score == pytest.approx(1.0)
    assert result.resolution_available is True


def test_partial_resolution_similarity(engine):
    first = {
        "close_notes": "restart database service",
    }

    second = {
        "close_notes": "restart database server",
    }

    result = engine.calculate(
        first,
        second,
        0.85,
    )

    assert result.resolution_score == pytest.approx(0.50)
    assert result.resolution_available is True


def test_unrelated_resolution_notes(engine):
    result = engine.calculate(
        {"close_notes": "Optimized database queries"},
        {"close_notes": "Replaced printer rollers"},
        0.85,
    )

    assert result.resolution_score == 0.0
    assert result.resolution_available is True


def test_missing_resolution_notes(engine):
    result = engine.calculate(
        {},
        {},
        0.85,
    )

    assert result.resolution_score == 0.0
    assert result.resolution_available is False


def test_one_sided_resolution_notes(engine):
    result = engine.calculate(
        {"close_notes": "Restarted database service"},
        {},
        0.85,
    )

    assert result.resolution_score == 0.0
    assert result.resolution_available is False


@pytest.mark.parametrize(
    "invalid_notes",
    [None, "", "   ", 123, True, [], {}],
)
def test_invalid_resolution_notes_are_ignored(
    engine,
    invalid_notes,
):
    result = engine.calculate(
        {"close_notes": invalid_notes},
        {"close_notes": invalid_notes},
        0.85,
    )

    assert result.resolution_score == 0.0
    assert result.resolution_available is False


def test_resolution_comparison_normalizes_text(engine):
    result = engine.calculate(
        {"close_notes": "RESTARTED database-service!"},
        {"close_notes": "restarted database service"},
        0.85,
    )

    assert result.resolution_score == pytest.approx(1.0)


def test_work_notes_are_not_used_as_resolution(engine):
    incident = {
        "work_notes": "Restarted database service",
        "comments": "Database restored",
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        0.85,
    )

    assert result.resolution_score == 0.0
    assert result.resolution_available is False


# ============================================================
# Metadata Similarity
# ============================================================


def test_all_metadata_fields_match(
    engine,
    complete_incident,
):
    result = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        0.85,
    )

    assert result.metadata_score == pytest.approx(1.0)
    assert result.metadata_fields_compared == 5
    assert result.metadata_fields_matched == 5


def test_no_metadata_fields_available(engine):
    result = engine.calculate(
        {},
        {},
        0.85,
    )

    assert result.metadata_score == 0.0
    assert result.metadata_fields_compared == 0
    assert result.metadata_fields_matched == 0


def test_single_matching_metadata_field(engine):
    result = engine.calculate(
        {"category": "database"},
        {"category": "database"},
        0.85,
    )

    assert result.metadata_score == pytest.approx(0.20)
    assert result.metadata_fields_compared == 1
    assert result.metadata_fields_matched == 1


def test_two_matching_metadata_fields(engine):
    incident = {
        "category": "database",
        "subcategory": "sql server",
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        0.85,
    )

    assert result.metadata_score == pytest.approx(0.40)
    assert result.metadata_fields_compared == 2
    assert result.metadata_fields_matched == 2


def test_metadata_matches_and_mismatches(engine):
    first = {
        "category": "database",
        "subcategory": "sql server",
        "assignment_group": "database_support",
    }

    second = {
        "category": "database",
        "subcategory": "oracle",
        "assignment_group": "database_support",
    }

    result = engine.calculate(
        first,
        second,
        0.85,
    )

    assert result.metadata_score == pytest.approx(0.40)
    assert result.metadata_fields_compared == 3
    assert result.metadata_fields_matched == 2


def test_all_metadata_fields_differ(
    engine,
    complete_incident,
):
    second = {
        "category": "hardware",
        "subcategory": "printer",
        "cmdb_ci": "office_printer",
        "business_service": "office_printing",
        "assignment_group": "desktop_support",
    }

    result = engine.calculate(
        complete_incident,
        second,
        0.85,
    )

    assert result.metadata_score == 0.0
    assert result.metadata_fields_compared == 5
    assert result.metadata_fields_matched == 0


def test_one_sided_metadata_is_not_compared(engine):
    result = engine.calculate(
        {"category": "database"},
        {},
        0.85,
    )

    assert result.metadata_score == 0.0
    assert result.metadata_fields_compared == 0
    assert result.metadata_fields_matched == 0


def test_empty_metadata_is_not_compared(engine):
    incident = {
        "category": "",
        "subcategory": None,
        "cmdb_ci": "   ",
        "business_service": None,
        "assignment_group": "",
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        0.85,
    )

    assert result.metadata_score == 0.0
    assert result.metadata_fields_compared == 0
    assert result.metadata_fields_matched == 0


def test_metadata_reference_dictionary_matches_string(engine):
    first = {
        "cmdb_ci": {
            "link": "https://example.com/api/now/table/cmdb_ci/abc",
            "value": "abc",
        },
    }

    second = {
        "cmdb_ci": "abc",
    }

    result = engine.calculate(
        first,
        second,
        0.85,
    )

    assert result.metadata_score == pytest.approx(0.20)
    assert result.metadata_fields_compared == 1
    assert result.metadata_fields_matched == 1


def test_metadata_reference_dictionaries_match(engine):
    first = {
        "assignment_group": {
            "link": "https://example.com/first",
            "value": "database_support",
        },
    }

    second = {
        "assignment_group": {
            "link": "https://example.com/second",
            "value": "database_support",
        },
    }

    result = engine.calculate(
        first,
        second,
        0.85,
    )

    assert result.metadata_score == pytest.approx(0.20)
    assert result.metadata_fields_matched == 1


def test_metadata_reference_without_value_is_ignored(engine):
    result = engine.calculate(
        {"cmdb_ci": {"link": "https://example.com/ci"}},
        {"cmdb_ci": "abc"},
        0.85,
    )

    assert result.metadata_fields_compared == 0
    assert result.metadata_fields_matched == 0


def test_metadata_comparison_normalizes_case_and_spaces(engine):
    result = engine.calculate(
        {"category": "  DATABASE  "},
        {"category": "database"},
        0.85,
    )

    assert result.metadata_score == pytest.approx(0.20)
    assert result.metadata_fields_matched == 1


def test_unrelated_metadata_fields_are_ignored(engine):
    incident = {
        "sys_id": "abc",
        "number": "INC0010001",
        "priority": "1",
        "state": "6",
        "caller_id": "user01",
        "u_created_from": "fastapi_ai_platform",
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        0.85,
    )

    assert result.metadata_score == 0.0
    assert result.metadata_fields_compared == 0
    assert result.metadata_fields_matched == 0


# ============================================================
# Model-Specific Semantic Thresholds
# ============================================================


@pytest.mark.parametrize(
    "semantic_score, candidate, strong",
    [
        (0.59, False, False),
        (0.60, True, False),
        (0.74, True, False),
        (0.75, True, True),
        (0.90, True, True),
    ],
)
def test_ollama_semantic_thresholds(
    engine,
    semantic_score,
    candidate,
    strong,
):
    result = engine.calculate(
        {},
        {},
        semantic_score,
    )

    assert result.semantic_candidate is candidate
    assert result.strong_semantic_similarity is strong


@pytest.mark.parametrize(
    "semantic_score, candidate, strong",
    [
        (0.84, False, False),
        (0.85, True, False),
        (0.89, True, False),
        (0.90, True, True),
        (1.0, True, True),
    ],
)
def test_gemini_semantic_thresholds(
    gemini_engine,
    semantic_score,
    candidate,
    strong,
):
    result = gemini_engine.calculate(
        {},
        {},
        semantic_score,
    )

    assert result.semantic_candidate is candidate
    assert result.strong_semantic_similarity is strong


def test_same_score_has_different_provider_qualification(
    engine,
    gemini_engine,
    complete_incident,
):
    ollama_result = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        0.80,
    )

    gemini_result = gemini_engine.calculate(
        complete_incident,
        complete_incident.copy(),
        0.80,
    )

    assert ollama_result.semantic_candidate is True
    assert ollama_result.qualifies is True

    assert gemini_result.semantic_candidate is False
    assert gemini_result.qualifies is False

    assert ollama_result.hybrid_score == pytest.approx(gemini_result.hybrid_score)


# ============================================================
# Combined Hybrid Scoring
# ============================================================


def test_identical_complete_incidents(
    engine,
    complete_incident,
):
    result = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        1.0,
    )

    assert isinstance(result, HybridSimilarityResult)

    assert result.semantic_score == 1.0
    assert result.lexical_score == pytest.approx(1.0)
    assert result.resolution_score == pytest.approx(1.0)
    assert result.metadata_score == pytest.approx(1.0)
    assert result.hybrid_score == pytest.approx(1.0)
    assert result.qualifies is True


def test_weighted_hybrid_score(
    engine,
    complete_incident,
):
    result = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        0.85,
    )

    expected = 0.85 * 0.40 + 1.0 * 0.25 + 1.0 * 0.20 + 1.0 * 0.15

    assert result.hybrid_score == pytest.approx(expected)
    assert result.hybrid_score == pytest.approx(0.94)
    assert result.qualifies is True


def test_hybrid_score_with_sparse_evidence(engine):
    incident = {
        "short_description": "Database timeout",
        "category": "database",
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        0.85,
    )

    expected = 0.85 * 0.40 + 0.45 * 0.25 + 0.0 * 0.20 + 0.20 * 0.15

    assert result.hybrid_score == pytest.approx(expected)
    assert result.hybrid_score == pytest.approx(0.4825)
    assert result.qualifies is False


def test_semantic_similarity_only(engine):
    result = engine.calculate(
        {},
        {},
        1.0,
    )

    assert result.hybrid_score == pytest.approx(0.40)
    assert result.semantic_candidate is True
    assert result.qualifies is False


def test_negative_semantic_score_does_not_reduce_text_score(
    engine,
    complete_incident,
):
    result = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        -0.80,
    )

    assert result.semantic_score == pytest.approx(-0.80)
    assert result.hybrid_score == pytest.approx(0.60)
    assert result.semantic_candidate is False
    assert result.qualifies is False


def test_zero_evidence_produces_zero_score(engine):
    result = engine.calculate(
        {},
        {},
        0.0,
    )

    assert result.hybrid_score == 0.0
    assert result.qualifies is False


def test_high_semantic_similarity_with_unrelated_text(engine):
    result = engine.calculate(
        {"short_description": "Database connection timeout"},
        {"short_description": "Printer paper jam"},
        0.95,
    )

    assert result.semantic_candidate is True
    assert result.strong_semantic_similarity is True
    assert result.lexical_score == 0.0
    assert result.hybrid_score == pytest.approx(0.38)
    assert result.qualifies is False


def test_matching_metadata_cannot_replace_text_evidence(
    engine,
    complete_incident,
):
    metadata = {field: complete_incident[field] for field in engine.METADATA_FIELDS}

    result = engine.calculate(
        metadata,
        metadata.copy(),
        1.0,
    )

    assert result.metadata_score == pytest.approx(1.0)
    assert result.hybrid_score == pytest.approx(0.55)
    assert result.qualifies is False


def test_high_hybrid_score_cannot_bypass_semantic_threshold(
    engine,
    complete_incident,
):
    result = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        0.59,
    )

    assert result.hybrid_score > 0.65
    assert result.semantic_candidate is False
    assert result.qualifies is False


def test_strong_semantic_similarity_is_not_required(
    engine,
    complete_incident,
):
    result = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        0.65,
    )

    assert result.semantic_candidate is True
    assert result.strong_semantic_similarity is False
    assert result.qualifies is True


def test_lexical_evidence_can_qualify_without_resolution(
    engine,
    complete_incident,
):
    incident = complete_incident.copy()
    incident.pop("close_notes")

    result = engine.calculate(
        incident,
        incident.copy(),
        0.85,
    )

    assert result.lexical_available is True
    assert result.resolution_available is False
    assert result.hybrid_score == pytest.approx(0.74)
    assert result.qualifies is True


def test_resolution_evidence_can_qualify_without_lexical(
    engine,
    complete_incident,
):
    incident = complete_incident.copy()

    incident.pop("short_description")
    incident.pop("description")

    result = engine.calculate(
        incident,
        incident.copy(),
        0.85,
    )

    assert result.lexical_available is False
    assert result.resolution_available is True
    assert result.hybrid_score == pytest.approx(0.69)
    assert result.qualifies is True


def test_missing_metadata_does_not_prevent_qualification(
    engine,
    complete_incident,
):
    incident = {
        "short_description": complete_incident["short_description"],
        "description": complete_incident["description"],
        "close_notes": complete_incident["close_notes"],
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        0.85,
    )

    assert result.metadata_score == 0.0
    assert result.hybrid_score == pytest.approx(0.79)
    assert result.qualifies is True


# ============================================================
# Custom Hybrid Configuration
# ============================================================


def test_custom_hybrid_weights(complete_incident):
    engine = HybridSimilarityEngine(
        semantic_config=get_semantic_similarity_config(
            "ollama",
            "nomic-embed-text",
        ),
        hybrid_config=HybridSimilarityConfig(
            semantic_weight=0.50,
            lexical_weight=0.20,
            resolution_weight=0.20,
            metadata_weight=0.10,
        ),
    )

    result = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        0.80,
    )

    expected = 0.80 * 0.50 + 1.0 * 0.20 + 1.0 * 0.20 + 1.0 * 0.10

    assert result.hybrid_score == pytest.approx(expected)
    assert result.hybrid_score == pytest.approx(0.90)


def test_custom_higher_threshold_rejects_pair(
    complete_incident,
):
    engine = HybridSimilarityEngine(
        semantic_config=get_semantic_similarity_config(
            "ollama",
            "nomic-embed-text",
        ),
        hybrid_config=HybridSimilarityConfig(
            similarity_threshold=0.95,
        ),
    )

    result = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        0.85,
    )

    assert result.hybrid_score == pytest.approx(0.94)
    assert result.qualifies is False


def test_exact_hybrid_threshold_is_inclusive():
    incident = {
        "short_description": "Database timeout",
        "description": "Database connection failure",
    }

    engine = HybridSimilarityEngine(
        semantic_config=get_semantic_similarity_config(
            "ollama",
            "nomic-embed-text",
        ),
        hybrid_config=HybridSimilarityConfig(
            similarity_threshold=0.65,
        ),
    )

    result = engine.calculate(
        incident,
        incident.copy(),
        1.0,
    )

    assert result.hybrid_score == pytest.approx(0.65)
    assert result.qualifies is True


def test_supporting_text_required_with_lower_threshold():
    engine = HybridSimilarityEngine(
        semantic_config=get_semantic_similarity_config(
            "ollama",
            "nomic-embed-text",
        ),
        hybrid_config=HybridSimilarityConfig(
            similarity_threshold=0.30,
        ),
    )

    result = engine.calculate(
        {},
        {},
        1.0,
    )

    assert result.hybrid_score > 0.30
    assert result.semantic_candidate is True
    assert result.qualifies is False


def test_zero_weight_lexical_evidence_cannot_qualify():
    engine = HybridSimilarityEngine(
        semantic_config=get_semantic_similarity_config(
            "ollama",
            "nomic-embed-text",
        ),
        hybrid_config=HybridSimilarityConfig(
            semantic_weight=0.70,
            lexical_weight=0.0,
            resolution_weight=0.20,
            metadata_weight=0.10,
            similarity_threshold=0.60,
        ),
    )

    incident = {
        "short_description": "Database timeout",
        "description": "Database connection failure",
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        1.0,
    )

    assert result.lexical_available is True
    assert result.lexical_score == pytest.approx(1.0)
    assert result.hybrid_score == pytest.approx(0.70)
    assert result.qualifies is False


def test_zero_weight_resolution_evidence_cannot_qualify():
    engine = HybridSimilarityEngine(
        semantic_config=get_semantic_similarity_config(
            "ollama",
            "nomic-embed-text",
        ),
        hybrid_config=HybridSimilarityConfig(
            semantic_weight=0.70,
            lexical_weight=0.20,
            resolution_weight=0.0,
            metadata_weight=0.10,
            similarity_threshold=0.60,
        ),
    )

    incident = {
        "close_notes": "Restarted database connection pool",
    }

    result = engine.calculate(
        incident,
        incident.copy(),
        1.0,
    )

    assert result.resolution_available is True
    assert result.resolution_score == pytest.approx(1.0)
    assert result.hybrid_score == pytest.approx(0.70)
    assert result.qualifies is False


def test_available_but_unrelated_text_cannot_qualify():
    engine = HybridSimilarityEngine(
        semantic_config=get_semantic_similarity_config(
            "ollama",
            "nomic-embed-text",
        ),
        hybrid_config=HybridSimilarityConfig(
            similarity_threshold=0.30,
        ),
    )

    result = engine.calculate(
        {"short_description": "Database timeout"},
        {"short_description": "Printer jam"},
        1.0,
    )

    assert result.lexical_available is True
    assert result.lexical_score == 0.0
    assert result.hybrid_score > 0.30
    assert result.qualifies is False


# ============================================================
# Result Consistency and Immutability
# ============================================================


def test_similarity_result_is_immutable(
    engine,
    complete_incident,
):
    result = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        0.85,
    )

    with pytest.raises(FrozenInstanceError):
        setattr(result, "hybrid_score", 1.0)


def test_similarity_calculation_is_symmetric(
    engine,
    complete_incident,
):
    second = complete_incident.copy()

    second["short_description"] = "Database connection timeout"

    second["subcategory"] = "oracle"

    forward = engine.calculate(
        complete_incident,
        second,
        0.85,
    )

    reverse = engine.calculate(
        second,
        complete_incident,
        0.85,
    )

    assert forward == reverse


def test_similarity_calculation_is_repeatable(
    engine,
    complete_incident,
):
    first = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        0.85,
    )

    second = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        0.85,
    )

    assert first == second


def test_calculation_does_not_modify_incidents(
    engine,
    complete_incident,
):
    first = complete_incident.copy()
    second = complete_incident.copy()

    second["short_description"] = "Database timeout"

    original_first = first.copy()
    original_second = second.copy()

    engine.calculate(
        first,
        second,
        0.85,
    )

    assert first == original_first
    assert second == original_second


@pytest.mark.parametrize(
    "semantic_score",
    [-1.0, -0.5, 0.0, 0.5, 0.85, 1.0],
)
def test_hybrid_score_remains_in_valid_range(
    engine,
    complete_incident,
    semantic_score,
):
    result = engine.calculate(
        complete_incident,
        complete_incident.copy(),
        semantic_score,
    )

    assert 0.0 <= result.hybrid_score <= 1.0
    assert 0.0 <= result.lexical_score <= 1.0
    assert 0.0 <= result.resolution_score <= 1.0
    assert 0.0 <= result.metadata_score <= 1.0
