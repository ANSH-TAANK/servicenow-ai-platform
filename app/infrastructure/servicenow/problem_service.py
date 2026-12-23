"""
ServiceNow Problem Service

Purpose:
- Retrieve historical resolved and closed incidents.
- Retrieve existing ServiceNow Problems.
- Handle ServiceNow Table API pagination.
- Deduplicate incidents returned by multiple queries.

This service does not create or update ServiceNow records.
"""

import re
from datetime import datetime, timedelta, timezone

from app.core.logging import get_logger
from app.exceptions.servicenow import ServiceNowAPIError
from app.infrastructure.servicenow.client import ServiceNowClient
from app.infrastructure.servicenow.endpoints import INCIDENT, PROBLEM

logger = get_logger(__name__)


class ServiceNowProblemService:
    """Read-only ServiceNow operations for Problem Management."""

    def __init__(self, client: ServiceNowClient) -> None:
        self._client = client

    # ------------------------------------------------------------------
    # Historical Incident Retrieval
    # ------------------------------------------------------------------

    def _fetch_incidents(
        self,
        *,
        query: str,
        batch_size: int,
        max_records: int,
        include_record_version: bool = False,
    ) -> list[dict]:
        """Fetch incidents using paginated Table API requests."""

        fields = (
            "sys_id,number,short_description,description,"
            "category,subcategory,cmdb_ci,business_service,"
            "assignment_group,priority,close_code,close_notes,"
            "resolved_at,closed_at,sys_updated_on,"
            "work_notes,comments,incident_state,state,problem_id,"
            "u_created_from"
        )

        if include_record_version:
            fields += ",sys_mod_count"

        incidents: list[dict] = []
        offset = 0

        while offset < max_records:
            limit = min(batch_size, max_records - offset)

            response = self._client.get(
                endpoint=INCIDENT,
                params={
                    "sysparm_query": query,
                    "sysparm_fields": fields,
                    "sysparm_limit": str(limit),
                    "sysparm_offset": str(offset),
                    "sysparm_display_value": "false",
                },
            )

            result = response.json().get("result")

            if not isinstance(result, list):
                raise ServiceNowAPIError("Invalid historical incident response.")

            incidents.extend(result)

            if len(result) < limit:
                break

            offset += len(result)

        return incidents

    def get_historical_incidents(
        self,
        *,
        lookback_days: int = 90,
        batch_size: int = 100,
        max_records: int = 1000,
    ) -> list[dict]:
        """
        Retrieve recently resolved or closed incidents.

        Results from both queries are deduplicated by sys_id.
        """

        if lookback_days <= 0:
            raise ValueError("Lookback days must be greater than zero.")

        if batch_size <= 0 or max_records <= 0:
            raise ValueError("Record limits must be greater than zero.")

        start_date = (
            datetime.now(timezone.utc) - timedelta(days=lookback_days)
        ).strftime("%Y-%m-%d %H:%M:%S")

        resolved_query = (
            "u_created_from=fastapi_ai_platform"
            "^stateIN6,7"
            f"^resolved_at>={start_date}"
            "^resolved_atISNOTEMPTY"
            "^ORDERBYDESCresolved_at"
        )

        closed_query = (
            "u_created_from=fastapi_ai_platform"
            "^stateIN6,7"
            f"^closed_at>={start_date}"
            "^closed_atISNOTEMPTY"
            "^ORDERBYDESCclosed_at"
        )

        resolved_incidents = self._fetch_incidents(
            query=resolved_query,
            batch_size=batch_size,
            max_records=max_records,
        )

        closed_incidents = self._fetch_incidents(
            query=closed_query,
            batch_size=batch_size,
            max_records=max_records,
        )

        # Merge both result sets and remove duplicate incidents.
        unique_incidents: dict[str, dict] = {}

        for incident in resolved_incidents + closed_incidents:
            sys_id = incident.get("sys_id")

            if sys_id:
                unique_incidents[sys_id] = incident

        incidents = list(unique_incidents.values())

        # Keep the most recently updated records first.
        incidents.sort(
            key=lambda incident: incident.get("sys_updated_on") or "",
            reverse=True,
        )

        logger.info(
            "Retrieved %s unique historical incidents.",
            len(incidents),
        )

        return incidents[:max_records]

    # ------------------------------------------------------------------
    # Existing Problem Retrieval
    # ------------------------------------------------------------------

    def get_existing_problems(
        self,
        *,
        batch_size: int = 100,
        max_records: int = 1000,
    ) -> list[dict]:
        """Retrieve existing Problems from ServiceNow."""

        if batch_size <= 0 or max_records <= 0:
            raise ValueError("Record limits must be greater than zero.")

        fields = (
            "sys_id,number,short_description,description,"
            "category,subcategory,cmdb_ci,business_service,"
            "assignment_group,assigned_to,state,"
            "known_error,cause_notes,workaround,fix_notes"
        )

        problems: list[dict] = []
        offset = 0

        while offset < max_records:
            limit = min(batch_size, max_records - offset)

            response = self._client.get(
                endpoint=PROBLEM,
                params={
                    "sysparm_fields": fields,
                    "sysparm_limit": str(limit),
                    "sysparm_offset": str(offset),
                    "sysparm_display_value": "false",
                },
            )

            result = response.json().get("result")

            if not isinstance(result, list):
                raise ServiceNowAPIError("Invalid existing Problem response.")

            problems.extend(result)

            if len(result) < limit:
                break

            offset += len(result)

        logger.info(
            "Retrieved %s existing ServiceNow Problems.",
            len(problems),
        )

        return problems

    # ------------------------------------------------------------------
    # Exact evidence retrieval for approved-candidate execution
    # ------------------------------------------------------------------

    def get_supporting_incidents(
        self,
        incident_sys_ids: tuple[str, ...] | list[str],
        *,
        include_record_version: bool = False,
    ) -> list[dict]:
        """Fetch precisely the snapshot's incident IDs using the same fields.

        Do not silently discard missing, duplicate or unexpected records.
        The execution service will validate eligibility and evidence content.
        """

        if (
            not isinstance(incident_sys_ids, (tuple, list))
            or not 1 <= len(incident_sys_ids) <= 1000
            or any(
                not isinstance(value, str)
                or re.fullmatch(r"[0-9a-f]{32}", value) is None
                for value in incident_sys_ids
            )
            or len(set(incident_sys_ids)) != len(incident_sys_ids)
        ):
            raise ValueError("Invalid supporting incident identifiers.")

        records_by_id: dict[str, dict] = {}
        for start in range(0, len(incident_sys_ids), 100):
            batch = incident_sys_ids[start : start + 100]
            records = self._fetch_incidents(
                query="sys_idIN" + ",".join(batch),
                batch_size=100,
                max_records=len(batch) + 1,
                include_record_version=include_record_version,
            )
            for record in records:
                if not isinstance(record, dict):
                    raise ServiceNowAPIError("Invalid supporting incident record.")
                sys_id = record.get("sys_id")
                if (
                    not isinstance(sys_id, str)
                    or sys_id not in batch
                    or sys_id in records_by_id
                ):
                    raise ServiceNowAPIError(
                        "Unexpected or duplicate supporting incident."
                    )
                records_by_id[sys_id] = record

        if set(records_by_id) != set(incident_sys_ids):
            raise ServiceNowAPIError(
                "One or more supporting incidents are unavailable."
            )

        return [records_by_id[sys_id] for sys_id in sorted(records_by_id)]

    def get_existing_problems_for_execution(self) -> list[dict]:
        """Refuse to execute against a visibly truncated Problem inventory.

        Read one record beyond the analysis limit to distinguish a complete
        inventory from a truncated one. This does not bypass ServiceNow ACLs.
        """

        records = self.get_existing_problems(
            batch_size=100,
            max_records=1001,
        )
        if len(records) > 1000:
            raise ServiceNowAPIError("Problem inventory exceeds the execution limit.")

        seen: set[str] = set()
        for record in records:
            if not isinstance(record, dict):
                raise ServiceNowAPIError("Invalid existing Problem record.")
            sys_id = record.get("sys_id")
            if (
                not isinstance(sys_id, str)
                or re.fullmatch(r"[0-9a-f]{32}", sys_id) is None
                or sys_id in seen
            ):
                raise ServiceNowAPIError(
                    "Invalid or duplicate existing Problem identifier."
                )
            seen.add(sys_id)

        return sorted(records, key=lambda record: record["sys_id"])
