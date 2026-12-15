"""
Unit Tests for Incident Pattern Detector

Purpose:
- Validate textual similarity.
- Validate recurring incident clustering.
- Prevent false-positive patterns.
- Verify minimum incident thresholds.
- Verify ServiceNow reference handling.

These tests do not call ServiceNow or external AI providers.
"""

import pytest

from app.application.problem.pattern_detector import IncidentPatternDetector

# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def detector() -> IncidentPatternDetector:
    return IncidentPatternDetector()


# ============================================================
# Test Data Factory
# ============================================================


def make_incident(
    incident_id: int,
    short_description: str = "Database connection pool exhausted",
    description: str = (
        "Production database connection pool exhausted "
        "because of unoptimized reporting queries."
    ),
    close_notes: str = (
        "Optimized reporting queries and restored " "database connection pool."
    ),
    category: str = "database",
    subcategory: str = "sql server",
    assignment_group: str = "database_support",
    cmdb_ci: str = "production_database",
    business_service: str = "payment_service",
) -> dict:

    return {
        "sys_id": f"{incident_id:032x}",
        "number": f"INC{incident_id:07d}",
        "short_description": short_description,
        "description": description,
        "close_notes": close_notes,
        "category": category,
        "subcategory": subcategory,
        "assignment_group": assignment_group,
        "cmdb_ci": cmdb_ci,
        "business_service": business_service,
    }


# ============================================================
# Text Similarity Tests
# ============================================================


def test_identical_text_similarity(detector):

    score = detector._text_similarity(
        "Database connection failure",
        "DATABASE CONNECTION FAILURE",
    )

    assert score == pytest.approx(1.0)


def test_partial_text_similarity(detector):

    score = detector._text_similarity(
        "Database connection failure",
        "Database connection timeout",
    )

    assert score == pytest.approx(0.5)


def test_unrelated_text_similarity(detector):

    score = detector._text_similarity(
        "Database connection failure",
        "Printer paper jam",
    )

    assert score == pytest.approx(0.0)


# ============================================================
# Recurring Pattern Tests
# ============================================================


def test_five_related_incidents(detector):

    incidents = [make_incident(i) for i in range(1, 6)]

    patterns = detector.detect_patterns(incidents)

    assert len(patterns) == 1
    assert len(patterns[0]) == 5


def test_four_related_incidents(detector):

    incidents = [make_incident(i) for i in range(1, 5)]

    patterns = detector.detect_patterns(incidents)

    assert patterns == []


def test_five_unrelated_incidents(detector):

    descriptions = [
        "Database connection failure",
        "Printer paper jam",
        "VPN authentication rejected",
        "Laptop battery damaged",
        "Mailbox storage exceeded",
    ]

    incidents = [
        make_incident(
            incident_id=i,
            short_description=text,
            description=text,
            close_notes="",
            category="",
            subcategory="",
            assignment_group="",
            cmdb_ci="",
            business_service="",
        )
        for i, text in enumerate(descriptions, start=1)
    ]

    patterns = detector.detect_patterns(incidents)

    assert patterns == []


# ============================================================
# False Positive Prevention
# ============================================================


def test_same_metadata_unrelated_text(detector):

    descriptions = [
        "Database connection failure",
        "Printer paper jam",
        "VPN authentication rejected",
        "Laptop battery damaged",
        "Mailbox storage exceeded",
    ]

    incidents = [
        make_incident(
            incident_id=i,
            short_description=text,
            description=text,
            close_notes="",
        )
        for i, text in enumerate(descriptions, start=1)
    ]

    patterns = detector.detect_patterns(incidents)

    assert patterns == []


def test_duplicate_incident_ids(detector):

    incident = make_incident(1)

    incidents = [incident.copy() for _ in range(5)]

    patterns = detector.detect_patterns(incidents)

    assert patterns == []


def test_missing_metadata(detector):

    assert detector._metadata_similarity("", "") == 0.0
    assert detector._metadata_similarity(None, None) == 0.0

    first = make_incident(
        1,
        category="",
        subcategory="",
        assignment_group="",
        cmdb_ci="",
        business_service="",
    )

    second = make_incident(
        2,
        category="",
        subcategory="",
        assignment_group="",
        cmdb_ci="",
        business_service="",
    )

    score = detector._calculate_similarity(
        first,
        second,
    )

    assert score == pytest.approx(1.0)


# ============================================================
# Validation Tests
# ============================================================


def test_invalid_minimum_threshold(detector):

    with pytest.raises(ValueError):
        detector.detect_patterns(
            incidents=[],
            minimum_incidents=4,
        )


# ============================================================
# ServiceNow Reference Tests
# ============================================================


def test_servicenow_reference_formats(detector):

    reference_id = "abc123"

    reference_object = {
        "link": "https://example.com/api/now/table/abc123",
        "value": reference_id,
    }

    assert (
        detector._metadata_similarity(
            reference_id,
            reference_object,
        )
        == 1.0
    )


# ============================================================
# Clustering Safeguard Tests
# ============================================================


def test_prevent_similarity_chaining(
    detector,
    monkeypatch,
):

    incidents = [make_incident(i) for i in range(1, 6)]

    def mock_similarity(first, second):

        first_id = int(first["sys_id"], 16)
        second_id = int(second["sys_id"], 16)

        if abs(first_id - second_id) == 1:
            return 0.85

        return 0.30

    monkeypatch.setattr(
        detector,
        "_calculate_similarity",
        mock_similarity,
    )

    patterns = detector.detect_patterns(incidents)

    assert patterns == []


# ============================================================
# Multiple Pattern Tests
# ============================================================


def test_two_independent_patterns(detector):

    database_incidents = [make_incident(i) for i in range(1, 6)]

    network_incidents = [
        make_incident(
            incident_id=i,
            short_description="Corporate VPN authentication failure",
            description=(
                "VPN users cannot authenticate because "
                "the authentication certificate expired."
            ),
            close_notes=("Renewed VPN authentication certificate."),
            category="network",
            subcategory="vpn",
            assignment_group="network_support",
            cmdb_ci="vpn_gateway",
            business_service="remote_access",
        )
        for i in range(6, 11)
    ]

    incidents = database_incidents + network_incidents

    patterns = detector.detect_patterns(incidents)

    assert len(patterns) == 2

    assert sorted(len(pattern) for pattern in patterns) == [5, 5]


def test_related_incidents_with_varied_descriptions(detector):

    descriptions = [
        "Production database connection pool exhausted",
        "Database connection timeout during peak hours",
        "Payment API timeout due to database connections",
        "Reporting queries exhausting database connections",
        "Database connection failures during reporting",
    ]

    incidents = [
        make_incident(
            incident_id=i,
            short_description=text,
        )
        for i, text in enumerate(descriptions, start=1)
    ]

    patterns = detector.detect_patterns(incidents)

    assert len(patterns) == 1
    assert len(patterns[0]) == 5


def test_related_pattern_with_unrelated_incidents(detector):

    related_incidents = [make_incident(i) for i in range(1, 6)]

    unrelated_incidents = [
        make_incident(
            incident_id=6,
            short_description="Printer paper jam",
            description="Paper stuck inside office printer",
            close_notes="Removed jammed paper",
        ),
        make_incident(
            incident_id=7,
            short_description="Laptop battery failure",
            description="Laptop battery does not charge",
            close_notes="Replaced faulty battery",
        ),
    ]

    patterns = detector.detect_patterns(related_incidents + unrelated_incidents)

    assert len(patterns) == 1
    assert len(patterns[0]) == 5

    expected_ids = {incident["sys_id"] for incident in related_incidents}

    actual_ids = {incident["sys_id"] for incident in patterns[0]}

    assert actual_ids == expected_ids


def test_similar_symptoms_different_causes(detector):

    first = make_incident(
        incident_id=1,
        short_description="Application timeout",
        description=(
            "Database connection pool exhausted " "due to unoptimized reporting queries"
        ),
        close_notes=("Optimized SQL queries and restored " "database connections"),
    )

    second = make_incident(
        incident_id=2,
        short_description="Application timeout",
        description=("Network firewall blocking outbound " "application traffic"),
        close_notes=("Updated firewall rules and restored " "network connectivity"),
    )

    score = detector._calculate_similarity(
        first,
        second,
    )

    assert score < 0.65
