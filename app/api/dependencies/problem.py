"""
Problem Management Dependencies

Purpose:
- Provide ProblemManagementService instances.
- Configure the RCA provider pipeline.
"""

from app.api.dependencies.servicenow import get_servicenow_client
from app.application.problem.rca_orchestrator import RCAOrchestrator
from app.application.problem.service import ProblemManagementService
from app.infrastructure.ai.rca_factory import get_rca_providers
from app.infrastructure.servicenow.problem_service import ServiceNowProblemService


def get_problem_management_service() -> ProblemManagementService:
    """
    Return a ProblemManagementService with
    ServiceNow access and the RCA provider pipeline.
    """

    servicenow_client = get_servicenow_client()

    servicenow_service = ServiceNowProblemService(
        client=servicenow_client,
    )

    rca_orchestrator = RCAOrchestrator(
        providers=get_rca_providers(),
    )

    return ProblemManagementService(
        servicenow_service=servicenow_service,
        rca_provider=rca_orchestrator,
    )
