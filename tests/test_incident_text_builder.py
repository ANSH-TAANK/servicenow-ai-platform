"""
Unit tests for IncidentTextBuilder.

Coverage:
- Incident text construction.
- Field ordering.
- Whitespace normalization.
- Missing and invalid field handling.
- Technical text preservation.
- Exclusion of unrelated fields.
- Batch ordering and validation.

No external AI or ServiceNow API calls are required.
"""

import pytest

from app.application.problem.incident_text_builder import IncidentTextBuilder

# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def builder() -> IncidentTextBuilder:
    return IncidentTextBuilder()


@pytest.fixture
def complete_incident() -> dict:
    return {
        "sys_id": "00000000000000000000000000000001",
        "number": "INC0010001",
        "short_description": ("Database connection pool exhausted"),
        "description": ("Reporting queries exhausted database connections."),
        "close_notes": ("Optimized reporting queries and restored connections."),
        "category": "database",
        "subcategory": "sql server",
        "assignment_group": "database_support",
        "cmdb_ci": "database01",
        "business_service": "payment",
        "work_notes": "Internal troubleshooting notes",
        "comments": "User communication",
    }


# ============================================================
# Incident Text Construction
# ============================================================


def test_build_complete_incident(
    builder,
    complete_incident,
):
    result = builder.build(complete_incident)

    expected = (
        "Short description: Database connection pool exhausted"
        "\n\n"
        "Description: Reporting queries exhausted "
        "database connections."
        "\n\n"
        "Resolution notes: Optimized reporting queries "
        "and restored connections."
    )

    assert result == expected


def test_build_short_description_only(builder):
    incident = {
        "short_description": "Database timeout",
    }

    assert builder.build(incident) == ("Short description: Database timeout")


def test_build_description_only(builder):
    incident = {
        "description": "Database connection failure",
    }

    assert builder.build(incident) == ("Description: Database connection failure")


def test_build_resolution_notes_only(builder):
    incident = {
        "close_notes": "Restarted database connection pool",
    }

    assert builder.build(incident) == (
        "Resolution notes: Restarted database connection pool"
    )


def test_build_without_description(builder):
    incident = {
        "short_description": "Database timeout",
        "close_notes": "Optimized reporting queries",
    }

    expected = (
        "Short description: Database timeout"
        "\n\n"
        "Resolution notes: Optimized reporting queries"
    )

    assert builder.build(incident) == expected


def test_field_order_is_consistent(builder):
    incident = {
        "close_notes": "Restored database connections",
        "description": "Database connection exhaustion",
        "short_description": "Payment API timeout",
    }

    expected = (
        "Short description: Payment API timeout"
        "\n\n"
        "Description: Database connection exhaustion"
        "\n\n"
        "Resolution notes: Restored database connections"
    )

    assert builder.build(incident) == expected


# ============================================================
# Whitespace Normalization
# ============================================================


def test_removes_leading_and_trailing_whitespace(builder):
    incident = {
        "short_description": "   Database timeout   ",
    }

    assert builder.build(incident) == ("Short description: Database timeout")


def test_collapses_repeated_spaces(builder):
    incident = {
        "short_description": ("Database     connection    timeout"),
    }

    assert builder.build(incident) == ("Short description: Database connection timeout")


def test_normalizes_tabs_and_newlines(builder):
    incident = {
        "description": ("Database\tconnection\npool\r\nexhausted"),
    }

    assert builder.build(incident) == (
        "Description: Database connection pool exhausted"
    )


def test_preserves_technical_punctuation(builder):
    incident = {
        "short_description": ("Payment API returned HTTP 504 (Gateway Timeout)."),
    }

    assert builder.build(incident) == (
        "Short description: Payment API returned " "HTTP 504 (Gateway Timeout)."
    )


def test_preserves_original_case(builder):
    incident = {
        "description": ("PostgreSQL API returned SQLSTATE 08006."),
    }

    assert builder.build(incident) == (
        "Description: PostgreSQL API returned SQLSTATE 08006."
    )


# ============================================================
# Missing and Invalid Evidence
# ============================================================


def test_empty_incident_returns_empty_text(builder):
    assert builder.build({}) == ""


def test_none_fields_are_ignored(builder):
    incident = {
        "short_description": None,
        "description": None,
        "close_notes": None,
    }

    assert builder.build(incident) == ""


def test_empty_string_fields_are_ignored(builder):
    incident = {
        "short_description": "",
        "description": "",
        "close_notes": "",
    }

    assert builder.build(incident) == ""


def test_whitespace_only_fields_are_ignored(builder):
    incident = {
        "short_description": "   ",
        "description": "\n\t",
        "close_notes": "\r\n",
    }

    assert builder.build(incident) == ""


@pytest.mark.parametrize(
    "invalid_value",
    [
        123,
        1.5,
        True,
        [],
        {},
        ["Database timeout"],
        {"value": "Database timeout"},
    ],
)
def test_non_string_fields_are_ignored(
    builder,
    invalid_value,
):
    incident = {
        "short_description": invalid_value,
        "description": invalid_value,
        "close_notes": invalid_value,
    }

    assert builder.build(incident) == ""


def test_valid_text_preserved_with_invalid_fields(builder):
    incident = {
        "short_description": "Database timeout",
        "description": 123,
        "close_notes": None,
    }

    assert builder.build(incident) == ("Short description: Database timeout")


# ============================================================
# Unrelated Field Exclusion
# ============================================================


def test_metadata_is_excluded(
    builder,
    complete_incident,
):
    result = builder.build(complete_incident)

    assert complete_incident["sys_id"] not in result
    assert complete_incident["number"] not in result
    assert complete_incident["assignment_group"] not in result
    assert complete_incident["cmdb_ci"] not in result
    assert complete_incident["subcategory"] not in result


def test_work_notes_and_comments_are_excluded(
    builder,
    complete_incident,
):
    result = builder.build(complete_incident)

    assert complete_incident["work_notes"] not in result
    assert complete_incident["comments"] not in result


def test_metadata_only_incident_returns_empty_text(builder):
    incident = {
        "sys_id": "incident01",
        "category": "database",
        "assignment_group": "database_support",
        "business_service": "payment",
    }

    assert builder.build(incident) == ""


def test_build_does_not_modify_original_incident(
    builder,
    complete_incident,
):
    original = complete_incident.copy()

    builder.build(complete_incident)

    assert complete_incident == original


# ============================================================
# Batch Text Construction
# ============================================================


def test_build_batch_preserves_incident_order(builder):
    incidents = [
        {"short_description": "Database timeout"},
        {"short_description": "Printer paper jam"},
        {"short_description": "DNS resolution failure"},
    ]

    result = builder.build_batch(incidents)

    assert result == [
        "Short description: Database timeout",
        "Short description: Printer paper jam",
        "Short description: DNS resolution failure",
    ]


def test_build_batch_preserves_incident_count(builder):
    incidents = [{"short_description": f"Incident {index}"} for index in range(5)]

    result = builder.build_batch(incidents)

    assert len(result) == len(incidents)


def test_build_batch_empty_input(builder):
    assert builder.build_batch([]) == []


def test_build_batch_single_incident(builder):
    incident = {
        "short_description": "Database timeout",
    }

    assert builder.build_batch([incident]) == [builder.build(incident)]


def test_build_batch_preserves_duplicate_text(builder):
    incidents = [
        {"short_description": "Database timeout"},
        {"short_description": "Database timeout"},
    ]

    result = builder.build_batch(incidents)

    assert result == [
        "Short description: Database timeout",
        "Short description: Database timeout",
    ]


def test_build_batch_rejects_empty_incident(builder):
    with pytest.raises(
        ValueError,
        match="Incident at index 0 contains no usable text",
    ):
        builder.build_batch([{}])


def test_build_batch_reports_correct_invalid_index(builder):
    incidents = [
        {"short_description": "Database timeout"},
        {"description": "Printer paper jam"},
        {"short_description": "   "},
    ]

    with pytest.raises(
        ValueError,
        match="Incident at index 2 contains no usable text",
    ):
        builder.build_batch(incidents)


def test_build_batch_rejects_metadata_only_incident(builder):
    incidents = [
        {"short_description": "Database timeout"},
        {"category": "database"},
    ]

    with pytest.raises(
        ValueError,
        match="Incident at index 1 contains no usable text",
    ):
        builder.build_batch(incidents)


def test_build_batch_does_not_modify_original_incidents(
    builder,
):
    incidents = [
        {"short_description": "  Database timeout  "},
        {"description": "Printer\tpaper\njam"},
    ]

    original = [incident.copy() for incident in incidents]

    builder.build_batch(incidents)

    assert incidents == original
