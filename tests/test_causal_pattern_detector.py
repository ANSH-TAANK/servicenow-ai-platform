"""
Unit tests for causal incident pattern detection.

All external AI providers are mocked.
"""

import json
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

from app.application.problem.causal_pattern_detector import (
    CausalEvidenceProvider,
    CausalGroupingProvider,
    CausalIncidentPatternDetector,
)

# ============================================================
# Test Helpers
# ============================================================


def make_context(
    count=12,
    insufficient=(),
):
    incidents = [
        {
            "sys_id": f"{index:032x}",
            "short_description": f"Incident {index}",
        }
        for index in range(1, count + 1)
    ]

    ids = [incident["sys_id"] for incident in incidents]

    evidence = tuple(
        SimpleNamespace(
            incident_sys_id=incident["sys_id"],
            has_explicit_cause=index not in insufficient,
        )
        for index, incident in enumerate(incidents, 1)
    )

    evidence_provider = Mock(spec=CausalEvidenceProvider)

    evidence_provider.extract.return_value = evidence

    grouping_provider = Mock(spec=CausalGroupingProvider)

    detector = CausalIncidentPatternDetector(
        evidence_provider=evidence_provider,
        grouping_provider=grouping_provider,
    )

    return SimpleNamespace(
        incidents=incidents,
        ids=ids,
        evidence=evidence,
        evidence_provider=evidence_provider,
        grouping_provider=grouping_provider,
        detector=detector,
    )


def grouping_response(ids, groups):

    assigned = {incident_id for group in groups for incident_id in group}

    return json.dumps(
        {
            "groups": [
                {
                    "cause_signature": f"Cause {index}",
                    "incident_sys_ids": group,
                }
                for index, group in enumerate(groups, 1)
            ],
            "unassigned_incident_sys_ids": [
                incident_id for incident_id in ids if incident_id not in assigned
            ],
        }
    )


# ============================================================
# Threshold and Input Validation
# ============================================================


@pytest.mark.parametrize(
    "threshold",
    [True, False, None, 0, -1, 1, 4, 5.0, "5"],
)
def test_invalid_minimum_threshold(threshold):

    context = make_context()

    with pytest.raises(ValueError):

        context.detector.detect_patterns(
            context.incidents,
            minimum_incidents=threshold,
        )

    context.evidence_provider.extract.assert_not_called()

    context.grouping_provider.group.assert_not_called()


@pytest.mark.parametrize("count", [0, 1, 4])
def test_insufficient_incidents_skip_extraction(count):

    context = make_context(count=count)

    assert context.detector.detect_patterns(context.incidents) == []

    context.evidence_provider.extract.assert_not_called()

    context.grouping_provider.group.assert_not_called()


def test_duplicate_incidents_cannot_satisfy_threshold():

    context = make_context(count=4)

    incidents = context.incidents + [context.incidents[0]]

    assert context.detector.detect_patterns(incidents) == []

    context.evidence_provider.extract.assert_not_called()


def test_invalid_incident_records_are_excluded():

    context = make_context(count=4)

    incidents = context.incidents + [
        {"sys_id": "invalid"},
        {
            "sys_id": "a" * 32,
            "short_description": "",
        },
        {
            "sys_id": "b" * 32,
            "short_description": "   ",
        },
    ]

    assert context.detector.detect_patterns(incidents) == []

    context.evidence_provider.extract.assert_not_called()


def test_incident_limit_is_enforced():

    context = make_context(count=65)

    with pytest.raises(
        ValueError,
        match="incident limit exceeded",
    ):

        context.detector.detect_patterns(context.incidents)

    context.evidence_provider.extract.assert_not_called()


# ============================================================
# Evidence Identity Validation
# ============================================================


@pytest.mark.parametrize(
    "invalid_type",
    ["missing", "duplicate", "unknown"],
)
def test_invalid_extracted_evidence_identity(
    invalid_type,
):

    context = make_context(count=5)

    evidence = list(context.evidence)

    if invalid_type == "missing":

        evidence.pop()

    elif invalid_type == "duplicate":

        evidence[-1] = evidence[0]

    else:

        evidence[-1] = SimpleNamespace(
            incident_sys_id="f" * 32,
            has_explicit_cause=True,
        )

    context.evidence_provider.extract.return_value = tuple(evidence)

    with pytest.raises(ValueError):

        context.detector.detect_patterns(context.incidents)

    context.grouping_provider.group.assert_not_called()


def test_insufficient_explicit_evidence_skips_grouping():

    context = make_context(
        count=5,
        insufficient=(5,),
    )

    assert context.detector.detect_patterns(context.incidents) == []

    context.evidence_provider.extract.assert_called_once()

    context.grouping_provider.group.assert_not_called()


def test_only_explicit_evidence_is_grouped():

    context = make_context(
        count=6,
        insufficient=(6,),
    )

    eligible_ids = context.ids[:5]

    context.grouping_provider.group.return_value = grouping_response(
        eligible_ids,
        [eligible_ids],
    )

    patterns = context.detector.detect_patterns(context.incidents)

    assert len(patterns) == 1

    assert len(patterns[0]) == 5

    kwargs = context.grouping_provider.group.call_args.kwargs

    assert {item["sys_id"] for item in kwargs["incidents"]} == set(eligible_ids)

    assert {item.incident_sys_id for item in kwargs["evidence"]} == set(eligible_ids)


# ============================================================
# Primary Grouping
# ============================================================


def test_valid_primary_group():

    context = make_context(count=5)

    context.grouping_provider.group.return_value = grouping_response(
        context.ids,
        [context.ids],
    )

    patterns = context.detector.detect_patterns(context.incidents)

    assert patterns == [context.incidents]

    context.evidence_provider.extract.assert_called_once()

    context.grouping_provider.group.assert_called_once()


def test_multiple_primary_groups():

    context = make_context(count=10)

    context.grouping_provider.group.return_value = grouping_response(
        context.ids,
        [
            context.ids[:5],
            context.ids[5:],
        ],
    )

    patterns = context.detector.detect_patterns(context.incidents)

    assert patterns == [
        context.incidents[:5],
        context.incidents[5:],
    ]

    context.grouping_provider.group.assert_called_once()


def test_no_recovery_when_remaining_below_threshold():

    context = make_context(count=9)

    context.grouping_provider.group.return_value = grouping_response(
        context.ids,
        [context.ids[:5]],
    )

    patterns = context.detector.detect_patterns(context.incidents)

    assert len(patterns) == 1

    context.grouping_provider.group.assert_called_once()


def test_custom_minimum_threshold():

    context = make_context(count=6)

    context.grouping_provider.group.return_value = grouping_response(
        context.ids,
        [context.ids],
    )

    patterns = context.detector.detect_patterns(
        context.incidents,
        minimum_incidents=6,
    )

    assert len(patterns) == 1

    assert len(patterns[0]) == 6


# ============================================================
# Bounded Recovery Grouping
# ============================================================


def test_recovery_reconsiders_smaller_groups():

    context = make_context(count=12)

    ids = context.ids

    context.grouping_provider.group.side_effect = [
        grouping_response(
            ids,
            [
                ids[:5],
                ids[5:7],
            ],
        ),
        grouping_response(
            ids[5:],
            [ids[5:10]],
        ),
    ]

    patterns = context.detector.detect_patterns(context.incidents)

    assert patterns == [
        context.incidents[:5],
        context.incidents[5:10],
    ]

    context.evidence_provider.extract.assert_called_once()

    assert context.grouping_provider.group.call_count == 2

    recovery_kwargs = context.grouping_provider.group.call_args_list[1].kwargs

    assert {incident["sys_id"] for incident in recovery_kwargs["incidents"]} == set(
        ids[5:]
    )

    assert {item.incident_sys_id for item in recovery_kwargs["evidence"]} == set(
        ids[5:]
    )

    for item in recovery_kwargs["evidence"]:

        assert any(item is original for original in context.evidence)


def test_recovery_after_empty_primary_result():

    context = make_context(count=5)

    context.grouping_provider.group.side_effect = [
        grouping_response(
            context.ids,
            [],
        ),
        grouping_response(
            context.ids,
            [context.ids],
        ),
    ]

    patterns = context.detector.detect_patterns(context.incidents)

    assert patterns == [context.incidents]

    assert context.grouping_provider.group.call_count == 2

    context.evidence_provider.extract.assert_called_once()


def test_second_recovery_attempt_can_succeed():

    context = make_context(count=5)

    context.grouping_provider.group.side_effect = [
        grouping_response(context.ids, []),
        grouping_response(context.ids, []),
        grouping_response(
            context.ids,
            [context.ids],
        ),
    ]

    patterns = context.detector.detect_patterns(context.incidents)

    assert patterns == [context.incidents]

    assert context.grouping_provider.group.call_count == 3


def test_recovery_attempts_are_bounded():

    context = make_context(count=5)

    context.grouping_provider.group.return_value = grouping_response(
        context.ids,
        [],
    )

    assert context.detector.detect_patterns(context.incidents) == []

    assert context.grouping_provider.group.call_count == 3

    context.evidence_provider.extract.assert_called_once()


def test_small_groups_never_satisfy_minimum():

    context = make_context(count=5)

    context.grouping_provider.group.return_value = grouping_response(
        context.ids,
        [context.ids[:4]],
    )

    assert context.detector.detect_patterns(context.incidents) == []

    assert context.grouping_provider.group.call_count == 3


def test_recovery_cannot_reuse_accepted_incident():

    context = make_context(count=10)

    context.grouping_provider.group.side_effect = [
        grouping_response(
            context.ids,
            [context.ids[:5]],
        ),
        grouping_response(
            context.ids[5:],
            [context.ids[:5]],
        ),
    ]

    with pytest.raises(
        ValueError,
        match="Unknown or ineligible",
    ):

        context.detector.detect_patterns(context.incidents)


# ============================================================
# Grouping Response Validation
# ============================================================


@pytest.mark.parametrize(
    "response",
    [
        "invalid json",
        "null",
        "[]",
        "{}",
        '{"groups": [], "groups": [], ' '"unassigned_incident_sys_ids": []}',
        '{"groups": null, ' '"unassigned_incident_sys_ids": []}',
    ],
)
def test_invalid_grouping_response(response):

    context = make_context(count=5)

    context.grouping_provider.group.return_value = response

    with pytest.raises(ValueError):

        context.detector.detect_patterns(context.incidents)


def test_grouping_cannot_omit_incidents():

    context = make_context(count=5)

    context.grouping_provider.group.return_value = grouping_response(
        context.ids[:-1],
        [],
    )

    with pytest.raises(
        ValueError,
        match="omitted eligible incidents",
    ):

        context.detector.detect_patterns(context.incidents)


def test_grouping_cannot_fabricate_incident_ids():

    context = make_context(count=5)

    context.grouping_provider.group.return_value = grouping_response(
        context.ids,
        [context.ids[:4] + ["f" * 32]],
    )

    with pytest.raises(
        ValueError,
        match="Unknown or ineligible",
    ):

        context.detector.detect_patterns(context.incidents)


def test_overlapping_groups_are_rejected():

    context = make_context(count=9)

    context.grouping_provider.group.return_value = grouping_response(
        context.ids,
        [
            context.ids[:5],
            context.ids[4:],
        ],
    )

    with pytest.raises(
        ValueError,
        match="Incident appears more than once",
    ):

        context.detector.detect_patterns(context.incidents)


def test_single_incident_group_is_invalid():

    context = make_context(count=5)

    context.grouping_provider.group.return_value = grouping_response(
        context.ids,
        [context.ids[:1]],
    )

    with pytest.raises(
        ValueError,
        match="at least two incidents",
    ):

        context.detector.detect_patterns(context.incidents)


@pytest.mark.parametrize(
    "signature",
    ["", "   ", None, 123, "a" * 201],
)
def test_invalid_group_cause_signature(signature):

    context = make_context(count=5)

    context.grouping_provider.group.return_value = json.dumps(
        {
            "groups": [
                {
                    "cause_signature": signature,
                    "incident_sys_ids": context.ids,
                }
            ],
            "unassigned_incident_sys_ids": [],
        }
    )

    with pytest.raises(
        ValueError,
        match="Invalid group cause signature",
    ):

        context.detector.detect_patterns(context.incidents)


# ============================================================
# Provider Failure Handling
# ============================================================


def test_extraction_failure_propagates():

    context = make_context(count=5)

    context.evidence_provider.extract.side_effect = RuntimeError("Extraction failed")

    with pytest.raises(
        RuntimeError,
        match="Extraction failed",
    ):

        context.detector.detect_patterns(context.incidents)

    context.grouping_provider.group.assert_not_called()


def test_grouping_failure_propagates():

    context = make_context(count=5)

    context.grouping_provider.group.side_effect = RuntimeError("Grouping failed")

    with pytest.raises(
        RuntimeError,
        match="Grouping failed",
    ):

        context.detector.detect_patterns(context.incidents)


def test_invalid_recovery_does_not_return_partial_result():

    context = make_context(count=10)

    context.grouping_provider.group.side_effect = [
        grouping_response(
            context.ids,
            [context.ids[:5]],
        ),
        "invalid json",
    ]

    with pytest.raises(ValueError):

        context.detector.detect_patterns(context.incidents)


# ============================================================
# Deterministic Output Ordering
# ============================================================


def test_output_membership_is_sorted():

    context = make_context(count=10)

    context.grouping_provider.group.return_value = grouping_response(
        context.ids,
        [
            list(reversed(context.ids[5:])),
            list(reversed(context.ids[:5])),
        ],
    )

    patterns = context.detector.detect_patterns(list(reversed(context.incidents)))

    assert patterns == [
        context.incidents[:5],
        context.incidents[5:],
    ]
