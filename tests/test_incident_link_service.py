"""
Tests for automatic ServiceNow incident linking.
"""

from unittest.mock import Mock

import pytest

from app.infrastructure.servicenow.client import ServiceNowClient
from app.infrastructure.servicenow.endpoints import INCIDENT
from app.infrastructure.servicenow.incident_link_service import (
    IncidentLinkConflictError,
    IncidentLinkVerificationError,
    ServiceNowIncidentLinkService,
)

INCIDENT_ID = "a" * 32
PROBLEM_ID = "b" * 32
OTHER_PROBLEM_ID = "c" * 32


def incident_record(
    problem_id="",
    version="1",
):

    return {
        "sys_id": INCIDENT_ID,
        "number": "INC0010071",
        "description": "Stale DNS cache",
        "state": "6",
        "problem_id": problem_id,
        "u_created_from": "fastapi_ai_platform",
        "sys_mod_count": version,
        "sys_updated_on": "2026-12-18 19:00:08",
    }


def response(record):

    result = Mock()

    result.json.return_value = {
        "result": [record],
    }

    return result


@pytest.fixture
def setup():

    client = Mock(spec=ServiceNowClient)

    service = ServiceNowIncidentLinkService(client)

    checkpoint = service.build_checkpoint(
        incident_record(),
    )

    return client, service, checkpoint


# ============================================================
# Successful Linking
# ============================================================


def test_successful_linking(setup):

    client, service, checkpoint = setup

    client.get.side_effect = [
        response(incident_record()),
        response(incident_record(PROBLEM_ID, "2")),
    ]

    service.link_incident(
        incident_sys_id=INCIDENT_ID,
        problem_sys_id=PROBLEM_ID,
        expected_checkpoint=checkpoint,
    )

    client.patch.assert_called_once_with(
        endpoint=f"{INCIDENT}/{INCIDENT_ID}",
        json={"problem_id": PROBLEM_ID},
    )

    assert client.get.call_count == 2


# ============================================================
# Idempotent Linking
# ============================================================


def test_already_linked_incident_is_not_updated(setup):

    client, service, checkpoint = setup

    client.get.return_value = response(
        incident_record(PROBLEM_ID),
    )

    service.link_incident(
        incident_sys_id=INCIDENT_ID,
        problem_sys_id=PROBLEM_ID,
        expected_checkpoint=checkpoint,
    )

    client.patch.assert_not_called()


# ============================================================
# Conflict Protection
# ============================================================


def test_existing_association_is_not_overwritten(setup):

    client, service, checkpoint = setup

    client.get.return_value = response(
        incident_record(OTHER_PROBLEM_ID),
    )

    with pytest.raises(IncidentLinkConflictError):

        service.link_incident(
            incident_sys_id=INCIDENT_ID,
            problem_sys_id=PROBLEM_ID,
            expected_checkpoint=checkpoint,
        )

    client.patch.assert_not_called()


def test_changed_record_version_blocks_linking(setup):

    client, service, checkpoint = setup

    client.get.return_value = response(
        incident_record(version="2"),
    )

    with pytest.raises(IncidentLinkConflictError):

        service.link_incident(
            incident_sys_id=INCIDENT_ID,
            problem_sys_id=PROBLEM_ID,
            expected_checkpoint=checkpoint,
        )

    client.patch.assert_not_called()


def test_changed_evidence_blocks_linking(setup):

    client, service, checkpoint = setup

    record = incident_record()

    record["description"] = "Different incident cause"

    client.get.return_value = response(record)

    with pytest.raises(IncidentLinkConflictError):

        service.link_incident(
            incident_sys_id=INCIDENT_ID,
            problem_sys_id=PROBLEM_ID,
            expected_checkpoint=checkpoint,
        )

    client.patch.assert_not_called()


# ============================================================
# Uncertain Remote Updates
# ============================================================


def test_uncertain_patch_recovered_by_readback(setup):

    client, service, checkpoint = setup

    client.patch.side_effect = TimeoutError("Response timed out")

    client.get.side_effect = [
        response(incident_record()),
        response(incident_record(PROBLEM_ID, "2")),
    ]

    service.link_incident(
        incident_sys_id=INCIDENT_ID,
        problem_sys_id=PROBLEM_ID,
        expected_checkpoint=checkpoint,
    )

    client.patch.assert_called_once()


def test_unverified_association_is_rejected(setup):

    client, service, checkpoint = setup

    client.get.side_effect = [
        response(incident_record()),
        response(incident_record()),
    ]

    with pytest.raises(IncidentLinkVerificationError):

        service.link_incident(
            incident_sys_id=INCIDENT_ID,
            problem_sys_id=PROBLEM_ID,
            expected_checkpoint=checkpoint,
        )

    client.patch.assert_called_once()


def test_read_failure_prevents_patch(setup):

    client, service, checkpoint = setup

    client.get.side_effect = RuntimeError("ServiceNow unavailable")

    with pytest.raises(RuntimeError):

        service.link_incident(
            incident_sys_id=INCIDENT_ID,
            problem_sys_id=PROBLEM_ID,
            expected_checkpoint=checkpoint,
        )

    client.patch.assert_not_called()
