"""
Problem Management Access Policy

Purpose:
- Authorize Problem candidate submission and review.
- Bind permissions to the configured ServiceNow instance.
- Enforce verified platform identity.
- Prevent self-review.

Architecture:
- Uses a centrally configured ServiceNow integration client.
- Does not require individual ServiceNow connection records.
"""

from urllib.parse import urlsplit
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.approval.service import ApprovalService
from app.core.config import settings
from app.infrastructure.database.repositories.user import UserRepository

# ============================================================
# Authorization Exception
# ============================================================


class ProblemAccessDeniedError(PermissionError):
    """Problem Management access is not authorized."""


# ============================================================
# ServiceNow Instance Normalization
# ============================================================


def normalize_instance_url(value: str) -> str:
    """Normalize a ServiceNow HTTPS instance URL."""

    parsed = urlsplit(value.strip())

    if (
        parsed.scheme.lower() != "https"
        or not parsed.hostname
        or parsed.username is not None
        or parsed.password is not None
        or parsed.path not in ("", "/")
        or parsed.query
        or parsed.fragment
    ):
        raise ValueError("Invalid ServiceNow instance URL.")

    hostname = parsed.hostname.lower()

    if parsed.port not in (None, 443):
        return f"https://{hostname}:{parsed.port}"

    return f"https://{hostname}"


# ============================================================
# Problem Management Access Policy
# ============================================================


class ProblemAccessPolicy:
    """
    Enforce Problem Management permissions independently
    from general platform access.

    Permissions are scoped to the configured ServiceNow
    integration instance.
    """

    # ========================================================
    # Constructor
    # ========================================================

    def __init__(
        self,
        db: AsyncSession,
    ) -> None:

        self._users = UserRepository(db)

        self._approvals = ApprovalService(db)

        self._instance_url = normalize_instance_url(
            settings.servicenow.url,
        )

        self._submitters = settings.security.problem_submitter_user_ids

        self._reviewers = settings.security.problem_reviewer_user_ids

        self._authorized_instance_url: str | None = None

        authorized_url = settings.security.problem_authorized_instance_url.strip()

        if authorized_url:
            try:
                self._authorized_instance_url = normalize_instance_url(authorized_url)

            except ValueError:
                self._authorized_instance_url = None

    # ========================================================
    # Configured Instance
    # ========================================================

    @property
    def instance_url(self) -> str:
        """Return the configured ServiceNow integration instance."""

        return self._instance_url

    # ========================================================
    # Instance Authorization
    # ========================================================

    def _require_instance_access(self) -> None:
        """Require explicit authorization for the configured instance."""

        if self._authorized_instance_url is None:
            raise ProblemAccessDeniedError(
                "Problem Management instance access " "is not configured."
            )

        if self._authorized_instance_url != self._instance_url:
            raise ProblemAccessDeniedError("ServiceNow instance access denied.")

    # ========================================================
    # Platform User Validation
    # ========================================================

    async def _validate_user(
        self,
        user_id: UUID,
    ) -> None:
        """Validate platform identity and approval eligibility."""

        self._require_instance_access()

        user = await self._users.get_by_id(
            user_id,
        )

        if (
            user is None
            or not user.is_active
            or user.deleted_at is not None
            or not user.is_verified
            or not user.is_servicenow_user
            or not user.servicenow_sys_id
        ):
            raise ProblemAccessDeniedError("Problem Management access denied.")

        if not await self._approvals.can_user_login(
            user_id,
        ):
            raise ProblemAccessDeniedError("Problem Management access denied.")

    # ========================================================
    # Submitter Authorization
    # ========================================================

    async def require_submitter(
        self,
        user_id: UUID,
    ) -> None:
        """Require Problem candidate submission permission."""

        if user_id not in self._submitters:
            raise ProblemAccessDeniedError("Problem submission permission is required.")

        await self._validate_user(
            user_id,
        )

    # ========================================================
    # Reviewer Authorization
    # ========================================================

    async def require_reviewer(
        self,
        user_id: UUID,
    ) -> None:
        """Require Problem candidate review permission."""

        if user_id not in self._reviewers:
            raise ProblemAccessDeniedError("Problem review permission is required.")

        await self._validate_user(
            user_id,
        )

    # ========================================================
    # Candidate Reader Authorization
    # ========================================================

    async def require_reader(
        self,
        user_id: UUID,
    ) -> bool:
        """
        Authorize candidate reading.

        Returns True if the user has reviewer permission.
        Ownership checks are handled by the application service.
        """

        is_reviewer = user_id in self._reviewers

        if not is_reviewer and user_id not in self._submitters:
            raise ProblemAccessDeniedError("Problem Management access denied.")

        await self._validate_user(
            user_id,
        )

        return is_reviewer

    # ========================================================
    # Review Decision Authorization
    # ========================================================

    async def require_review_decision(
        self,
        *,
        reviewer_id: UUID,
        submitted_by_id: UUID,
    ) -> None:
        """Prevent users from reviewing their own candidates."""

        await self.require_reviewer(
            reviewer_id,
        )

        if reviewer_id == submitted_by_id:
            raise ProblemAccessDeniedError("Self-review is not permitted.")
