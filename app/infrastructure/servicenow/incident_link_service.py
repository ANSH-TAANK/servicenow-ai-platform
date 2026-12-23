"""
ServiceNow Incident Link Service.

Associate supporting incidents with an existing Problem.
Verify incident evidence before updating and confirm
the association through a read-back operation.
"""

import re

from app.application.problem.creation_contract import ProblemCreationContract
from app.core.logging import get_logger
from app.infrastructure.servicenow.client import ServiceNowClient
from app.infrastructure.servicenow.endpoints import INCIDENT
from app.infrastructure.servicenow.problem_service import ServiceNowProblemService

logger = get_logger(__name__)


class IncidentLinkConflictError(RuntimeError):
    """The incident is no longer eligible for linking."""


class IncidentLinkVerificationError(RuntimeError):
    """The incident association could not be verified."""


class ServiceNowIncidentLinkService:

    def __init__(
        self,
        client: ServiceNowClient,
    ) -> None:

        self._client = client

        self._reader = ServiceNowProblemService(
            client=client,
        )

    # ========================================================
    # Identifier Validation
    # ========================================================

    @staticmethod
    def _validate_sys_id(value: str) -> None:

        if not isinstance(value, str) or re.fullmatch(r"[0-9a-f]{32}", value) is None:
            raise ValueError("Invalid ServiceNow identifier.")

    # ========================================================
    # Problem Reference Normalization
    # ========================================================

    @classmethod
    def get_problem_reference(
        cls,
        incident: dict,
    ) -> str | None:

        if "problem_id" not in incident:
            raise IncidentLinkVerificationError(
                "Incident Problem reference is unavailable."
            )

        reference = incident["problem_id"]

        if isinstance(reference, dict):

            if "value" not in reference:
                raise IncidentLinkVerificationError("Invalid Problem reference.")

            reference = reference["value"]

        if reference is None or reference == "":
            return None

        cls._validate_sys_id(reference)

        return reference

    # ========================================================
    # Incident Evidence Checkpoint
    # ========================================================

    @staticmethod
    def build_checkpoint(
        incident: dict,
    ) -> dict[str, str]:

        version = str(incident.get("sys_mod_count"))

        updated_on = incident.get("sys_updated_on")

        if re.fullmatch(r"[0-9]+", version) is None:
            raise ValueError("Incident record version is missing.")

        if not isinstance(updated_on, str) or not updated_on.strip():
            raise ValueError("Incident update timestamp is missing.")

        evidence = {
            key: value for key, value in incident.items() if key != "sys_mod_count"
        }

        return {
            "evidence_fingerprint": (
                ProblemCreationContract.build_evidence_fingerprint(
                    [evidence],
                )
            ),
            "sys_mod_count": version,
            "sys_updated_on": updated_on,
        }

    # ========================================================
    # Retrieve Exact Incident
    # ========================================================

    def _get_incident(
        self,
        incident_sys_id: str,
    ) -> dict:

        records = self._reader.get_supporting_incidents(
            [incident_sys_id],
            include_record_version=True,
        )

        if len(records) != 1 or records[0].get("sys_id") != incident_sys_id:
            raise IncidentLinkVerificationError(
                "Incident identity could not be verified."
            )

        return records[0]

    # ========================================================
    # Link Incident to Existing Problem
    # ========================================================

    def link_incident(
        self,
        *,
        incident_sys_id: str,
        problem_sys_id: str,
        expected_checkpoint: dict[str, str],
    ) -> None:
        """
        Verify evidence, link an eligible incident,
        and confirm the resulting Problem association.

        Uses the native Table API. Read-before-write checks
        do not constitute an atomic remote conditional update.
        """

        self._validate_sys_id(incident_sys_id)
        self._validate_sys_id(problem_sys_id)

        incident = self._get_incident(
            incident_sys_id,
        )

        current_problem = self.get_problem_reference(
            incident,
        )

        # Already linked to the correct Problem.
        # Do not send another PATCH.
        if current_problem == problem_sys_id:
            return

        # Never intentionally overwrite an observed
        # association with another Problem.
        if current_problem is not None:
            raise IncidentLinkConflictError(
                "Incident already belongs to another Problem."
            )

        if (
            str(incident.get("state")) not in {"6", "7"}
            or incident.get("u_created_from") != "fastapi_ai_platform"
        ):
            raise IncidentLinkConflictError(
                "Incident is no longer eligible for linking."
            )

        current_checkpoint = self.build_checkpoint(
            incident,
        )

        if current_checkpoint != expected_checkpoint:
            raise IncidentLinkConflictError("Incident evidence changed before linking.")

        # Perform one remote update.
        try:

            self._client.patch(
                endpoint=f"{INCIDENT}/{incident_sys_id}",
                json={
                    "problem_id": problem_sys_id,
                },
            )

        except Exception as exc:

            # The update might have succeeded remotely.
            # Verify the actual association instead of retrying blindly.
            logger.warning(
                "Incident link response uncertain. " "Incident: %s. Error: %s.",
                incident_sys_id,
                type(exc).__name__,
            )

        # Verify the actual remote association.
        try:

            updated_incident = self._get_incident(
                incident_sys_id,
            )

            verified_problem = self.get_problem_reference(
                updated_incident,
            )

        except Exception as exc:

            raise IncidentLinkVerificationError(
                "Incident linking outcome could not be verified."
            ) from exc

        if verified_problem != problem_sys_id:
            raise IncidentLinkVerificationError(
                "Expected Problem association was not confirmed."
            )

        logger.info(
            "Incident successfully linked. " "Incident: %s, Problem: %s.",
            incident_sys_id,
            problem_sys_id,
        )
