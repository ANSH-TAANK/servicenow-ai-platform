"""
Problem candidate incident-linking workflow tests.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.application.problem.candidate_approval_service import (
    ProblemCandidateConflictError,
)
from app.application.problem.creation_contract import ProblemCreationContract
from app.application.problem.execution_service import ProblemCandidateExecutionService
from app.domain.problem.enums import ProblemExecutionStatus, ProblemReviewStatus
from app.infrastructure.servicenow.incident_link_service import (
    IncidentLinkVerificationError,
    ServiceNowIncidentLinkService,
)
from app.infrastructure.servicenow.problem_service import ServiceNowProblemService
from app.infrastructure.servicenow.problem_write_service import (
    ServiceNowProblemReference,
    ServiceNowProblemWriteService,
)

# ============================================================
# Test Configuration
# ============================================================

REVIEWER_ID = uuid4()
CANDIDATE_ID = uuid4()

DIGEST = "a" * 64
PROBLEM_ID = "b" * 32

INCIDENT_IDS = tuple(f"{index:032x}" for index in range(1, 6))


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def setup():

    incidents = [
        {
            "sys_id": incident_id,
            "number": f"INC{index:07d}",
            "description": "Stale DNS cache",
            "state": "6",
            "problem_id": "",
            "u_created_from": "fastapi_ai_platform",
            "sys_mod_count": "1",
            "sys_updated_on": "2026-12-18 19:00:08",
        }
        for index, incident_id in enumerate(INCIDENT_IDS, 1)
    ]

    original_evidence = [
        {key: value for key, value in incident.items() if key != "sys_mod_count"}
        for incident in incidents
    ]

    snapshot = SimpleNamespace(
        supporting_incident_sys_ids=INCIDENT_IDS,
        evidence_fingerprint=(
            ProblemCreationContract.build_evidence_fingerprint(
                original_evidence,
            )
        ),
    )

    candidate = SimpleNamespace(
        id=CANDIDATE_ID,
        submitted_by_id=uuid4(),
        idempotency_key=uuid4(),
        snapshot_digest=DIGEST,
        review_status=ProblemReviewStatus.APPROVED,
        execution_status=ProblemExecutionStatus.CREATED,
        servicenow_sys_id=PROBLEM_ID,
        servicenow_number="PRB0010001",
        linked_incident_sys_ids=[],
        incident_link_errors={},
        incident_link_checkpoints={},
        execution_error=None,
        execution_completed_at=None,
    )

    db = AsyncMock(spec=AsyncSession)

    reader = Mock(spec=ServiceNowProblemService)

    reader.get_supporting_incidents.return_value = incidents

    writer = Mock(spec=ServiceNowProblemWriteService)

    writer.reconcile_problem.return_value = ServiceNowProblemReference(
        sys_id=PROBLEM_ID,
        number="PRB0010001",
        correlation_id=str(
            candidate.idempotency_key,
        ),
    )

    linker = Mock(spec=ServiceNowIncidentLinkService)

    linker.build_checkpoint.side_effect = ServiceNowIncidentLinkService.build_checkpoint

    linker.get_problem_reference.side_effect = (
        ServiceNowIncidentLinkService.get_problem_reference
    )

    service = ProblemCandidateExecutionService(
        db=db,
        servicenow_service=reader,
        write_service=writer,
        incident_link_service=linker,
    )

    with (
        patch.object(
            service,
            "_lock_candidate",
            new_callable=AsyncMock,
            return_value=(
                "https://example.service-now.com",
                candidate,
            ),
        ),
        patch.object(
            service,
            "_validate_approved_candidate",
            return_value=snapshot,
        ),
        patch.object(
            service._access_policy,
            "require_review_decision",
            new_callable=AsyncMock,
        ),
    ):

        yield SimpleNamespace(
            service=service,
            candidate=candidate,
            linker=linker,
            reader=reader,
            writer=writer,
            incidents=incidents,
            db=db,
        )


async def run_linking(setup):

    return await setup.service.link_candidate(
        reviewer_id=REVIEWER_ID,
        candidate_id=CANDIDATE_ID,
        expected_snapshot_digest=DIGEST,
    )


# ============================================================
# Successful Linking and Checkpoint Persistence
# ============================================================


@pytest.mark.asyncio
async def test_complete_linking(setup):

    def verify_checkpoint(**kwargs):

        assert setup.db.commit.await_count >= 1

        assert setup.candidate.execution_status is ProblemExecutionStatus.LINKING

        assert len(setup.candidate.incident_link_checkpoints) == 5

    setup.linker.link_incident.side_effect = verify_checkpoint

    result = await run_linking(setup)

    assert result.execution_status is ProblemExecutionStatus.COMPLETED

    assert result.linked_incidents_count == 5

    assert setup.candidate.incident_link_errors == {}

    assert setup.linker.link_incident.call_count == 5

    assert setup.db.commit.await_count == 2


# ============================================================
# Partial Failure and Recovery
# ============================================================


@pytest.mark.asyncio
async def test_partial_failure_and_resume(setup):

    setup.linker.link_incident.side_effect = [
        None,
        IncidentLinkVerificationError("Network failure"),
        None,
        None,
        None,
    ]

    result = await run_linking(setup)

    assert result.execution_status is ProblemExecutionStatus.PARTIAL_FAILURE

    assert result.linked_incidents_count == 4

    assert INCIDENT_IDS[1] in (setup.candidate.incident_link_errors)

    original_checkpoints = dict(setup.candidate.incident_link_checkpoints)

    setup.linker.link_incident.side_effect = None

    result = await run_linking(setup)

    assert result.execution_status is ProblemExecutionStatus.COMPLETED

    assert result.linked_incidents_count == 5

    assert setup.candidate.incident_link_errors == {}

    assert setup.candidate.incident_link_checkpoints == original_checkpoints

    setup.reader.get_supporting_incidents.assert_called_once()


# ============================================================
# Evidence Protection
# ============================================================


@pytest.mark.asyncio
async def test_changed_initial_evidence_blocks_linking(setup):

    setup.incidents[0]["description"] = "Different cause"

    with pytest.raises(ProblemCandidateConflictError):

        await run_linking(setup)

    setup.linker.link_incident.assert_not_called()


# ============================================================
# Checkpoint Persistence Failure
# ============================================================


@pytest.mark.asyncio
async def test_checkpoint_commit_failure_blocks_linking(setup):

    setup.db.commit.side_effect = RuntimeError("Database commit failed")

    with pytest.raises(RuntimeError):

        await run_linking(setup)

    setup.linker.link_incident.assert_not_called()


# ============================================================
# Completed Candidate Idempotency
# ============================================================


@pytest.mark.asyncio
async def test_completed_candidate_is_not_linked_again(setup):

    setup.candidate.execution_status = ProblemExecutionStatus.COMPLETED

    setup.candidate.linked_incident_sys_ids = list(
        INCIDENT_IDS,
    )

    result = await run_linking(setup)

    assert result.execution_status is ProblemExecutionStatus.COMPLETED

    assert result.linked_incidents_count == 5

    setup.linker.link_incident.assert_not_called()


# ============================================================
# Automatic Combined Execution
# ============================================================


@pytest.mark.asyncio
async def test_execute_automatically_links_incidents(setup):

    with patch.object(
        setup.service,
        "_execute_creation",
        new_callable=AsyncMock,
        return_value=SimpleNamespace(
            execution_status=ProblemExecutionStatus.CREATED,
        ),
    ) as creation:

        result = await setup.service.execute_candidate(
            reviewer_id=REVIEWER_ID,
            candidate_id=CANDIDATE_ID,
            expected_snapshot_digest=DIGEST,
        )

    creation.assert_awaited_once()

    assert result.execution_status is ProblemExecutionStatus.COMPLETED

    assert result.linked_incidents_count == 5
