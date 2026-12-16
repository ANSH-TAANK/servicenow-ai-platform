"""
Unit tests for IncidentConflictDetector.

Coverage:
- Configuration validation.
- Metadata conflict detection.
- ServiceNow reference normalization.
- Missing metadata handling.
- Resolution conflict detection.
- Minimum resolution token requirements.
- Conflict score calculation.
- Blocking conflict threshold boundaries.
- Custom conflict configuration.
- Result consistency and immutability.

No external AI or ServiceNow API calls are required.
"""

from dataclasses import FrozenInstanceError

import pytest

from app.application.problem.incident_conflict_detector import (
    ConflictEvidence,
    IncidentConflictDetector,
    IncidentConflictResult,
)

# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def detector() -> IncidentConflictDetector:
    return IncidentConflictDetector()


@pytest.fixture
def complete_incident() -> dict:
    return {
        "sys_id": "00000000000000000000000000000001",
        "short_description": "Database connection timeout",
        "description": ("Reporting queries exhausted database connections."),
        "close_notes": ("Optimized reporting queries restored database connections"),
        "category": "database",
        "subcategory": "sql server",
        "cmdb_ci": "production_database",
        "business_service": "payment_service",
        "assignment_group": "database_support",
    }


# ============================================================
# Configuration Validation
# ============================================================


@pytest.mark.parametrize(
    "threshold",
    [-0.1, 0.0, 1.1, float("nan"), float("inf")],
)
def test_invalid_conflict_threshold(threshold):
    with pytest.raises(
        ValueError,
        match="Conflict threshold must be between 0 and 1",
    ):
        IncidentConflictDetector(
            conflict_threshold=threshold,
        )


@pytest.mark.parametrize(
    "threshold",
    [-0.1, 0.0, 1.1, float("nan"), float("inf")],
)
def test_invalid_resolution_similarity_threshold(threshold):
    with pytest.raises(
        ValueError,
        match="Minimum resolution similarity must be between 0 and 1",
    ):
        IncidentConflictDetector(
            minimum_resolution_similarity=threshold,
        )


@pytest.mark.parametrize(
    "minimum_tokens",
    [0, -1, 1.5, True, False, None, "4"],
)
def test_invalid_minimum_resolution_tokens(minimum_tokens):
    with pytest.raises(
        ValueError,
        match="Minimum resolution tokens must be a positive integer",
    ):
        IncidentConflictDetector(
            minimum_resolution_tokens=minimum_tokens,
        )


def test_maximum_conflict_threshold_is_allowed():
    detector = IncidentConflictDetector(
        conflict_threshold=1.0,
    )

    assert detector.detect({}, {}).has_blocking_conflict is False


def test_maximum_resolution_similarity_is_allowed():
    detector = IncidentConflictDetector(
        minimum_resolution_similarity=1.0,
    )

    incident = {
        "close_notes": "Optimized reporting database queries",
    }

    result = detector.detect(incident, incident.copy())

    assert result.resolution_similarity == pytest.approx(1.0)
    assert result.conflicts == ()


def test_minimum_one_resolution_token_is_allowed():
    detector = IncidentConflictDetector(
        minimum_resolution_tokens=1,
    )

    result = detector.detect(
        {"close_notes": "database"},
        {"close_notes": "printer"},
    )

    assert result.resolution_compared is True
    assert result.resolution_similarity == 0.0
    assert result.conflict_score == pytest.approx(0.25)


# ============================================================
# Identical and Missing Evidence
# ============================================================


def test_identical_complete_incidents(
    detector,
    complete_incident,
):
    result = detector.detect(
        complete_incident,
        complete_incident.copy(),
    )

    assert isinstance(result, IncidentConflictResult)
    assert result.conflict_score == 0.0
    assert result.conflicts == ()
    assert result.metadata_fields_compared == 5
    assert result.resolution_compared is True
    assert result.resolution_similarity == pytest.approx(1.0)
    assert result.has_blocking_conflict is False


def test_empty_incidents_have_no_conflicts(detector):
    result = detector.detect({}, {})

    assert result.conflict_score == 0.0
    assert result.conflicts == ()
    assert result.metadata_fields_compared == 0
    assert result.resolution_compared is False
    assert result.resolution_similarity is None
    assert result.has_blocking_conflict is False


def test_one_sided_complete_evidence_is_not_conflicting(
    detector,
    complete_incident,
):
    result = detector.detect(
        complete_incident,
        {},
    )

    assert result.conflict_score == 0.0
    assert result.conflicts == ()
    assert result.metadata_fields_compared == 0
    assert result.resolution_compared is False
    assert result.has_blocking_conflict is False


# ============================================================
# Individual Metadata Conflicts
# ============================================================


@pytest.mark.parametrize(
    "field, first_value, second_value, expected_weight",
    [
        ("category", "database", "hardware", 0.25),
        ("subcategory", "sql server", "oracle", 0.15),
        ("cmdb_ci", "database01", "database02", 0.15),
        ("business_service", "payment", "reporting", 0.15),
        ("assignment_group", "database_support", "network_support", 0.05),
    ],
)
def test_individual_metadata_conflicts(
    detector,
    field,
    first_value,
    second_value,
    expected_weight,
):
    result = detector.detect(
        {field: first_value},
        {field: second_value},
    )

    assert result.conflict_score == pytest.approx(expected_weight)

    assert result.metadata_fields_compared == 1
    assert len(result.conflicts) == 1

    conflict = result.conflicts[0]

    assert isinstance(conflict, ConflictEvidence)
    assert conflict.field == field
    assert conflict.weight == pytest.approx(expected_weight)
    assert field in conflict.reason

    assert result.has_blocking_conflict is False


def test_matching_metadata_does_not_create_conflict(detector):
    result = detector.detect(
        {"category": "database"},
        {"category": "database"},
    )

    assert result.metadata_fields_compared == 1
    assert result.conflict_score == 0.0
    assert result.conflicts == ()


def test_multiple_metadata_conflicts(detector):
    first = {
        "category": "database",
        "subcategory": "sql server",
        "assignment_group": "database_support",
    }

    second = {
        "category": "hardware",
        "subcategory": "printer",
        "assignment_group": "desktop_support",
    }

    result = detector.detect(first, second)

    assert result.conflict_score == pytest.approx(0.45)
    assert result.metadata_fields_compared == 3
    assert len(result.conflicts) == 3
    assert result.has_blocking_conflict is False


def test_all_metadata_fields_conflict(
    detector,
    complete_incident,
):
    second = {
        "category": "hardware",
        "subcategory": "printer",
        "cmdb_ci": "office_printer",
        "business_service": "office_printing",
        "assignment_group": "desktop_support",
    }

    result = detector.detect(
        complete_incident,
        second,
    )

    assert result.conflict_score == pytest.approx(0.75)
    assert result.metadata_fields_compared == 5
    assert len(result.conflicts) == 5
    assert result.has_blocking_conflict is True


def test_matching_and_conflicting_metadata(detector):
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

    result = detector.detect(first, second)

    assert result.metadata_fields_compared == 3
    assert len(result.conflicts) == 1
    assert result.conflicts[0].field == "subcategory"
    assert result.conflict_score == pytest.approx(0.15)


# ============================================================
# Missing Metadata Handling
# ============================================================


@pytest.mark.parametrize(
    "missing_value",
    [None, "", "   ", {}, {"link": "https://example.com/ci"}],
)
def test_missing_metadata_is_not_conflicting(
    detector,
    missing_value,
):
    result = detector.detect(
        {"cmdb_ci": missing_value},
        {"cmdb_ci": "database01"},
    )

    assert result.metadata_fields_compared == 0
    assert result.conflict_score == 0.0
    assert result.conflicts == ()


def test_both_missing_metadata_values_are_not_compared(
    detector,
):
    result = detector.detect(
        {"category": None},
        {"category": None},
    )

    assert result.metadata_fields_compared == 0
    assert result.conflicts == ()


def test_missing_metadata_does_not_increase_conflict_score(
    detector,
):
    first = {
        "category": "database",
        "subcategory": "sql server",
    }

    second = {
        "category": "hardware",
    }

    result = detector.detect(first, second)

    assert result.metadata_fields_compared == 1
    assert result.conflict_score == pytest.approx(0.25)
    assert len(result.conflicts) == 1


def test_unrelated_metadata_fields_are_ignored(detector):
    first = {
        "sys_id": "incident01",
        "number": "INC0010001",
        "priority": "1",
        "state": "6",
        "caller_id": "user01",
    }

    second = {
        "sys_id": "incident02",
        "number": "INC0010002",
        "priority": "3",
        "state": "7",
        "caller_id": "user02",
    }

    result = detector.detect(first, second)

    assert result.metadata_fields_compared == 0
    assert result.conflict_score == 0.0
    assert result.conflicts == ()


# ============================================================
# ServiceNow Reference Normalization
# ============================================================


def test_reference_dictionary_matches_string(detector):
    first = {
        "cmdb_ci": {
            "link": "https://example.com/ci/database01",
            "value": "database01",
        },
    }

    second = {
        "cmdb_ci": "database01",
    }

    result = detector.detect(first, second)

    assert result.metadata_fields_compared == 1
    assert result.conflict_score == 0.0


def test_reference_dictionaries_with_same_value_match(
    detector,
):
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

    result = detector.detect(first, second)

    assert result.metadata_fields_compared == 1
    assert result.conflicts == ()


def test_different_reference_values_create_conflict(
    detector,
):
    first = {
        "cmdb_ci": {
            "value": "database01",
        },
    }

    second = {
        "cmdb_ci": {
            "value": "database02",
        },
    }

    result = detector.detect(first, second)

    assert result.metadata_fields_compared == 1
    assert result.conflict_score == pytest.approx(0.15)
    assert result.conflicts[0].field == "cmdb_ci"


def test_reference_comparison_normalizes_case(detector):
    result = detector.detect(
        {"category": "DATABASE"},
        {"category": "database"},
    )

    assert result.metadata_fields_compared == 1
    assert result.conflict_score == 0.0


def test_reference_comparison_normalizes_whitespace(
    detector,
):
    result = detector.detect(
        {"assignment_group": "  database_support  "},
        {"assignment_group": "database_support"},
    )

    assert result.metadata_fields_compared == 1
    assert result.conflict_score == 0.0


# ============================================================
# Resolution Conflict Detection
# ============================================================


def test_identical_resolution_notes(detector):
    incident = {
        "close_notes": ("Optimized reporting queries restored database connections"),
    }

    result = detector.detect(
        incident,
        incident.copy(),
    )

    assert result.resolution_compared is True
    assert result.resolution_similarity == pytest.approx(1.0)
    assert result.conflict_score == 0.0
    assert result.conflicts == ()


def test_unrelated_resolution_notes(detector):
    first = {
        "close_notes": ("Optimized reporting queries restored database connections"),
    }

    second = {
        "close_notes": ("Replaced damaged printer rollers cleared paper jams"),
    }

    result = detector.detect(first, second)

    assert result.resolution_compared is True
    assert result.resolution_similarity == 0.0
    assert result.conflict_score == pytest.approx(0.25)
    assert len(result.conflicts) == 1
    assert result.conflicts[0].field == "close_notes"
    assert result.has_blocking_conflict is False


def test_partially_matching_resolution_notes(detector):
    first = {
        "close_notes": "restart database connection service",
    }

    second = {
        "close_notes": "restart database connection server",
    }

    result = detector.detect(first, second)

    # Three common tokens and five unique tokens.
    # Jaccard similarity = 3 / 5 = 0.60.

    assert result.resolution_compared is True
    assert result.resolution_similarity == pytest.approx(0.60)
    assert result.conflict_score == 0.0


def test_resolution_notes_normalize_case_and_punctuation(
    detector,
):
    first = {
        "close_notes": "RESTART database-connection service!",
    }

    second = {
        "close_notes": "restart database connection service",
    }

    result = detector.detect(first, second)

    assert result.resolution_compared is True
    assert result.resolution_similarity == pytest.approx(1.0)
    assert result.conflict_score == 0.0


def test_resolution_conflict_contains_explanation(detector):
    result = detector.detect(
        {
            "close_notes": ("Optimized reporting database queries"),
        },
        {
            "close_notes": ("Replaced damaged printer rollers"),
        },
    )

    assert len(result.conflicts) == 1

    conflict = result.conflicts[0]

    assert conflict.field == "close_notes"
    assert conflict.weight == pytest.approx(0.25)
    assert "low lexical similarity" in conflict.reason
    assert "different fixes" in conflict.reason


# ============================================================
# Missing and Insufficient Resolution Evidence
# ============================================================


@pytest.mark.parametrize(
    "invalid_notes",
    [None, "", "   ", 123, True, [], {}],
)
def test_invalid_resolution_notes_are_ignored(
    detector,
    invalid_notes,
):
    result = detector.detect(
        {"close_notes": invalid_notes},
        {
            "close_notes": ("Optimized reporting database queries"),
        },
    )

    assert result.resolution_compared is False
    assert result.resolution_similarity is None
    assert result.conflict_score == 0.0


def test_missing_resolution_notes_are_not_conflicting(
    detector,
):
    result = detector.detect({}, {})

    assert result.resolution_compared is False
    assert result.resolution_similarity is None
    assert result.conflicts == ()


def test_one_sided_resolution_notes_are_not_conflicting(
    detector,
):
    result = detector.detect(
        {
            "close_notes": ("Optimized reporting database queries"),
        },
        {},
    )

    assert result.resolution_compared is False
    assert result.resolution_similarity is None
    assert result.conflict_score == 0.0


def test_short_first_resolution_is_not_compared(detector):
    result = detector.detect(
        {"close_notes": "Restarted database"},
        {
            "close_notes": ("Replaced damaged printer rollers"),
        },
    )

    assert result.resolution_compared is False
    assert result.conflict_score == 0.0


def test_short_second_resolution_is_not_compared(detector):
    result = detector.detect(
        {
            "close_notes": ("Optimized reporting database queries"),
        },
        {"close_notes": "Replaced printer"},
    )

    assert result.resolution_compared is False
    assert result.conflict_score == 0.0


def test_exact_minimum_resolution_tokens_are_compared(
    detector,
):
    result = detector.detect(
        {"close_notes": "restart database connection service"},
        {"close_notes": "replace damaged printer rollers"},
    )

    assert result.resolution_compared is True
    assert result.resolution_similarity == 0.0
    assert result.conflict_score == pytest.approx(0.25)


def test_repeated_tokens_do_not_increase_unique_token_count(
    detector,
):
    result = detector.detect(
        {
            "close_notes": ("database database database database"),
        },
        {
            "close_notes": ("replace damaged printer rollers"),
        },
    )

    assert result.resolution_compared is False
    assert result.resolution_similarity is None
    assert result.conflict_score == 0.0


def test_punctuation_only_resolution_is_ignored(detector):
    result = detector.detect(
        {"close_notes": "!!! ??? ..."},
        {
            "close_notes": ("replace damaged printer rollers"),
        },
    )

    assert result.resolution_compared is False
    assert result.conflict_score == 0.0


def test_work_notes_and_comments_are_not_resolution_evidence(
    detector,
):
    first = {
        "work_notes": "Optimized reporting database queries",
        "comments": "Database restored",
    }

    second = {
        "work_notes": "Replaced damaged printer rollers",
        "comments": "Printer restored",
    }

    result = detector.detect(first, second)

    assert result.resolution_compared is False
    assert result.resolution_similarity is None
    assert result.conflicts == ()


# ============================================================
# Combined Conflict Scoring
# ============================================================


def test_category_and_resolution_conflict_reaches_threshold(
    detector,
):
    first = {
        "category": "database",
        "close_notes": "Optimized reporting database queries",
    }

    second = {
        "category": "hardware",
        "close_notes": "Replaced damaged printer rollers",
    }

    result = detector.detect(first, second)

    assert result.conflict_score == pytest.approx(0.50)
    assert len(result.conflicts) == 2
    assert result.has_blocking_conflict is True


def test_category_subcategory_and_resolution_conflict(
    detector,
):
    first = {
        "category": "database",
        "subcategory": "sql server",
        "close_notes": "Optimized reporting database queries",
    }

    second = {
        "category": "hardware",
        "subcategory": "printer",
        "close_notes": "Replaced damaged printer rollers",
    }

    result = detector.detect(first, second)

    assert result.conflict_score == pytest.approx(0.65)
    assert len(result.conflicts) == 3
    assert result.has_blocking_conflict is True


def test_maximum_combined_conflict_score(
    detector,
    complete_incident,
):
    second = {
        "category": "hardware",
        "subcategory": "printer",
        "cmdb_ci": "office_printer",
        "business_service": "office_printing",
        "assignment_group": "desktop_support",
        "close_notes": "Replaced damaged printer rollers",
    }

    result = detector.detect(
        complete_incident,
        second,
    )

    assert result.conflict_score == pytest.approx(1.0)
    assert len(result.conflicts) == 6
    assert result.metadata_fields_compared == 5
    assert result.resolution_compared is True
    assert result.has_blocking_conflict is True


def test_assignment_group_difference_is_not_blocking(
    detector,
    complete_incident,
):
    second = complete_incident.copy()
    second["assignment_group"] = "application_support"

    result = detector.detect(
        complete_incident,
        second,
    )

    assert result.conflict_score == pytest.approx(0.05)
    assert result.has_blocking_conflict is False


def test_resolution_conflict_alone_is_not_blocking(
    detector,
    complete_incident,
):
    second = complete_incident.copy()
    second["close_notes"] = "Replaced damaged printer rollers"

    result = detector.detect(
        complete_incident,
        second,
    )

    assert result.conflict_score == pytest.approx(0.25)
    assert result.has_blocking_conflict is False


def test_similar_symptoms_with_conflicting_evidence(
    detector,
):
    first = {
        "short_description": "Application timeout",
        "description": "Payment application unavailable",
        "category": "database",
        "subcategory": "sql server",
        "close_notes": "Optimized reporting database queries",
    }

    second = {
        "short_description": "Application timeout",
        "description": "Payment application unavailable",
        "category": "network",
        "subcategory": "firewall",
        "close_notes": "Updated firewall access control rules",
    }

    result = detector.detect(first, second)

    assert result.conflict_score == pytest.approx(0.65)
    assert result.has_blocking_conflict is True


def test_different_descriptions_alone_do_not_create_conflict(
    detector,
):
    first = {
        "short_description": "Database timeout",
        "description": "Database connection failure",
    }

    second = {
        "short_description": "Printer jam",
        "description": "Printer rollers damaged",
    }

    result = detector.detect(first, second)

    # Description similarity belongs to the hybrid engine,
    # not the conflict detector.

    assert result.conflict_score == 0.0
    assert result.conflicts == ()


def test_conflict_score_matches_evidence_weights(
    detector,
):
    result = detector.detect(
        {
            "category": "database",
            "subcategory": "sql server",
            "close_notes": "Optimized reporting database queries",
        },
        {
            "category": "hardware",
            "subcategory": "printer",
            "close_notes": "Replaced damaged printer rollers",
        },
    )

    total = sum(conflict.weight for conflict in result.conflicts)

    assert result.conflict_score == pytest.approx(total)


# ============================================================
# Custom Thresholds and Boundary Conditions
# ============================================================


def test_custom_lower_conflict_threshold():
    detector = IncidentConflictDetector(
        conflict_threshold=0.25,
    )

    result = detector.detect(
        {"category": "database"},
        {"category": "hardware"},
    )

    assert result.conflict_score == pytest.approx(0.25)
    assert result.has_blocking_conflict is True


def test_custom_higher_conflict_threshold():
    detector = IncidentConflictDetector(
        conflict_threshold=0.75,
    )

    result = detector.detect(
        {
            "category": "database",
            "close_notes": "Optimized reporting database queries",
        },
        {
            "category": "hardware",
            "close_notes": "Replaced damaged printer rollers",
        },
    )

    assert result.conflict_score == pytest.approx(0.50)
    assert result.has_blocking_conflict is False


@pytest.mark.parametrize(
    "threshold, expected_blocking",
    [
        (0.49, True),
        (0.50, True),
        (0.51, False),
    ],
)
def test_blocking_conflict_threshold_boundary(
    threshold,
    expected_blocking,
):
    detector = IncidentConflictDetector(
        conflict_threshold=threshold,
    )

    result = detector.detect(
        {
            "category": "database",
            "close_notes": "Optimized reporting database queries",
        },
        {
            "category": "hardware",
            "close_notes": "Replaced damaged printer rollers",
        },
    )

    assert result.conflict_score == pytest.approx(0.50)
    assert result.has_blocking_conflict is expected_blocking


@pytest.mark.parametrize(
    "threshold, expected_conflict",
    [
        (0.59, False),
        (0.60, False),
        (0.61, True),
    ],
)
def test_resolution_similarity_threshold_boundary(
    threshold,
    expected_conflict,
):
    detector = IncidentConflictDetector(
        minimum_resolution_similarity=threshold,
    )

    result = detector.detect(
        {"close_notes": "restart database connection service"},
        {"close_notes": "restart database connection server"},
    )

    assert result.resolution_similarity == pytest.approx(0.60)

    expected_score = 0.25 if expected_conflict else 0.0

    assert result.conflict_score == pytest.approx(expected_score)


def test_custom_higher_minimum_resolution_tokens():
    detector = IncidentConflictDetector(
        minimum_resolution_tokens=5,
    )

    result = detector.detect(
        {"close_notes": "restart database connection service"},
        {"close_notes": "replace damaged printer rollers"},
    )

    assert result.resolution_compared is False
    assert result.resolution_similarity is None
    assert result.conflict_score == 0.0


def test_custom_lower_minimum_resolution_tokens():
    detector = IncidentConflictDetector(
        minimum_resolution_tokens=2,
    )

    result = detector.detect(
        {"close_notes": "restart database"},
        {"close_notes": "replace printer"},
    )

    assert result.resolution_compared is True
    assert result.resolution_similarity == 0.0
    assert result.conflict_score == pytest.approx(0.25)


# ============================================================
# Result Consistency and Immutability
# ============================================================


def test_conflict_evidence_is_immutable():
    evidence = ConflictEvidence(
        field="category",
        reason="Different categories",
        weight=0.25,
    )

    with pytest.raises(FrozenInstanceError):
        setattr(evidence, "weight", 1.0)


def test_conflict_result_is_immutable(detector):
    result = detector.detect(
        {"category": "database"},
        {"category": "hardware"},
    )

    with pytest.raises(FrozenInstanceError):
        setattr(result, "conflict_score", 1.0)


def test_conflicts_are_returned_as_tuple(detector):
    result = detector.detect(
        {"category": "database"},
        {"category": "hardware"},
    )

    assert isinstance(result.conflicts, tuple)


def test_conflict_detection_is_symmetric(
    detector,
    complete_incident,
):
    second = complete_incident.copy()

    second["category"] = "hardware"
    second["close_notes"] = "Replaced damaged printer rollers"

    forward = detector.detect(
        complete_incident,
        second,
    )

    reverse = detector.detect(
        second,
        complete_incident,
    )

    assert forward == reverse


def test_conflict_detection_is_repeatable(
    detector,
    complete_incident,
):
    second = complete_incident.copy()
    second["subcategory"] = "oracle"

    first_result = detector.detect(
        complete_incident,
        second,
    )

    second_result = detector.detect(
        complete_incident,
        second,
    )

    assert first_result == second_result


def test_conflict_detection_does_not_modify_incidents(
    detector,
    complete_incident,
):
    first = complete_incident.copy()
    second = complete_incident.copy()

    second["category"] = "hardware"

    original_first = first.copy()
    original_second = second.copy()

    detector.detect(first, second)

    assert first == original_first
    assert second == original_second


def test_conflict_evidence_order_is_consistent(detector):
    result = detector.detect(
        {
            "subcategory": "sql server",
            "category": "database",
            "close_notes": "Optimized reporting database queries",
        },
        {
            "subcategory": "printer",
            "category": "hardware",
            "close_notes": "Replaced damaged printer rollers",
        },
    )

    fields = [conflict.field for conflict in result.conflicts]

    assert fields == [
        "category",
        "subcategory",
        "close_notes",
    ]


def test_conflict_weights_sum_to_one():
    total = (
        sum(IncidentConflictDetector.METADATA_CONFLICT_WEIGHTS.values())
        + IncidentConflictDetector.RESOLUTION_CONFLICT_WEIGHT
    )

    assert total == pytest.approx(1.0)


def test_conflict_score_remains_in_valid_range(
    detector,
    complete_incident,
):
    second = {
        "category": "hardware",
        "subcategory": "printer",
        "cmdb_ci": "office_printer",
        "business_service": "office_printing",
        "assignment_group": "desktop_support",
        "close_notes": "Replaced damaged printer rollers",
    }

    result = detector.detect(
        complete_incident,
        second,
    )

    assert 0.0 <= result.conflict_score <= 1.0
    assert 0 <= result.metadata_fields_compared <= 5

    assert result.resolution_similarity is not None
    assert 0.0 <= result.resolution_similarity <= 1.0
