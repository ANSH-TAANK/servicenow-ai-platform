"""
Problem Management Access Policy Tests.

Purpose:
- Verify Problem Management permissions.
- Verify platform user eligibility.
- Verify centralized ServiceNow instance authorization.
- Verify separation of submission and approval.
- Verify deny-by-default behavior.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4

import pytest

from app.application.problem import access_policy as module
from app.application.problem.access_policy import (
    ProblemAccessDeniedError,
    ProblemAccessPolicy,
    normalize_instance_url,
)
from app.core.config import parse_uuid_allowlist

INSTANCE_URL = "https://example.service-now.com"

OTHER_INSTANCE_URL = "https://different.service-now.com"


# ============================================================
# Fixtures
# ============================================================


@pytest.fixture
def context(monkeypatch):
    submitter_id = uuid4()
    reviewer_id = uuid4()

    user = SimpleNamespace(
        is_active=True,
        deleted_at=None,
        is_verified=True,
        is_servicenow_user=True,
        servicenow_sys_id="a" * 32,
    )

    users = SimpleNamespace(
        get_by_id=AsyncMock(return_value=user),
    )

    approvals = SimpleNamespace(
        can_user_login=AsyncMock(return_value=True),
    )

    settings = SimpleNamespace(
        servicenow=SimpleNamespace(
            url=INSTANCE_URL,
        ),
        security=SimpleNamespace(
            problem_authorized_instance_url=INSTANCE_URL,
            problem_submitter_user_ids=frozenset(
                [submitter_id],
            ),
            problem_reviewer_user_ids=frozenset(
                [reviewer_id],
            ),
        ),
    )

    monkeypatch.setattr(
        module,
        "settings",
        settings,
    )

    monkeypatch.setattr(
        module,
        "UserRepository",
        lambda db: users,
    )

    monkeypatch.setattr(
        module,
        "ApprovalService",
        lambda db: approvals,
    )

    policy = ProblemAccessPolicy(
        AsyncMock(),
    )

    return SimpleNamespace(
        policy=policy,
        user=user,
        users=users,
        approvals=approvals,
        settings=settings,
        submitter_id=submitter_id,
        reviewer_id=reviewer_id,
    )


# ============================================================
# Configuration Tests
# ============================================================


def test_empty_allowlist():
    assert parse_uuid_allowlist("") == frozenset()


def test_uuid_allowlist_parsing():
    first = uuid4()

    second = uuid4()

    result = parse_uuid_allowlist(
        f"{first}, {second}, {first}",
    )

    assert result == frozenset(
        [first, second],
    )


def test_invalid_uuid_allowlist():
    with pytest.raises(ValueError):
        parse_uuid_allowlist(
            "invalid-uuid",
        )


# ============================================================
# Instance URL Normalization
# ============================================================


@pytest.mark.parametrize(
    "value",
    [
        "https://example.service-now.com",
        "https://example.service-now.com/",
        "HTTPS://EXAMPLE.SERVICE-NOW.COM/",
        "https://example.service-now.com:443/",
    ],
)
def test_normalized_instance_url(value):
    assert normalize_instance_url(value) == INSTANCE_URL


@pytest.mark.parametrize(
    "value",
    [
        "",
        "example.service-now.com",
        "http://example.service-now.com",
        "https://user:password@example.service-now.com",
        "https://example.service-now.com/api",
        "https://example.service-now.com?test=1",
        "https://example.service-now.com#fragment",
        "https://example.service-now.com:99999",
    ],
)
def test_invalid_instance_url(value):
    with pytest.raises(ValueError):
        normalize_instance_url(value)


# ============================================================
# Instance Authorization
# ============================================================


def test_configured_instance_property(context):
    assert context.policy.instance_url == INSTANCE_URL


@pytest.mark.asyncio
async def test_matching_authorized_instance(context):
    await context.policy.require_submitter(
        context.submitter_id,
    )


@pytest.mark.asyncio
async def test_normalized_authorized_instance(context):
    context.settings.security.problem_authorized_instance_url = (
        "HTTPS://EXAMPLE.SERVICE-NOW.COM:443/"
    )

    policy = ProblemAccessPolicy(
        AsyncMock(),
    )

    await policy.require_submitter(
        context.submitter_id,
    )


@pytest.mark.parametrize(
    "authorized_url",
    [
        "",
        "   ",
        "invalid-url",
        "http://example.service-now.com",
        OTHER_INSTANCE_URL,
    ],
)
@pytest.mark.asyncio
async def test_invalid_or_mismatched_instance_rejected(
    context,
    authorized_url,
):
    context.settings.security.problem_authorized_instance_url = authorized_url

    policy = ProblemAccessPolicy(
        AsyncMock(),
    )

    with pytest.raises(ProblemAccessDeniedError):
        await policy.require_submitter(
            context.submitter_id,
        )

    context.users.get_by_id.assert_not_awaited()


@pytest.mark.asyncio
async def test_changed_integration_instance_rejected(context):
    """
    Existing authorization must not automatically follow
    a change to the configured ServiceNow instance.
    """

    context.settings.servicenow.url = OTHER_INSTANCE_URL

    policy = ProblemAccessPolicy(
        AsyncMock(),
    )

    with pytest.raises(ProblemAccessDeniedError):
        await policy.require_submitter(
            context.submitter_id,
        )

    context.users.get_by_id.assert_not_awaited()


@pytest.mark.asyncio
async def test_reviewer_requires_authorized_instance(context):
    context.settings.security.problem_authorized_instance_url = ""

    policy = ProblemAccessPolicy(
        AsyncMock(),
    )

    with pytest.raises(ProblemAccessDeniedError):
        await policy.require_reviewer(
            context.reviewer_id,
        )


@pytest.mark.asyncio
async def test_reader_requires_authorized_instance(context):
    context.settings.security.problem_authorized_instance_url = OTHER_INSTANCE_URL

    policy = ProblemAccessPolicy(
        AsyncMock(),
    )

    with pytest.raises(ProblemAccessDeniedError):
        await policy.require_reader(
            context.submitter_id,
        )


# ============================================================
# Permission Tests
# ============================================================


@pytest.mark.asyncio
async def test_authorized_submitter(context):
    await context.policy.require_submitter(
        context.submitter_id,
    )

    context.users.get_by_id.assert_awaited_once_with(
        context.submitter_id,
    )


@pytest.mark.asyncio
async def test_authorized_reviewer(context):
    await context.policy.require_reviewer(
        context.reviewer_id,
    )


@pytest.mark.asyncio
async def test_unknown_user_cannot_submit(context):
    with pytest.raises(ProblemAccessDeniedError):
        await context.policy.require_submitter(
            uuid4(),
        )

    context.users.get_by_id.assert_not_awaited()


@pytest.mark.asyncio
async def test_submitter_cannot_review(context):
    with pytest.raises(ProblemAccessDeniedError):
        await context.policy.require_reviewer(
            context.submitter_id,
        )


@pytest.mark.asyncio
async def test_reviewer_cannot_submit(context):
    with pytest.raises(ProblemAccessDeniedError):
        await context.policy.require_submitter(
            context.reviewer_id,
        )


@pytest.mark.asyncio
async def test_missing_user(context):
    context.users.get_by_id.return_value = None

    with pytest.raises(ProblemAccessDeniedError):
        await context.policy.require_submitter(
            context.submitter_id,
        )


# ============================================================
# Platform User Eligibility
# ============================================================


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("is_active", False),
        ("deleted_at", object()),
        ("is_verified", False),
        ("is_servicenow_user", False),
        ("servicenow_sys_id", None),
        ("servicenow_sys_id", ""),
    ],
)
@pytest.mark.asyncio
async def test_ineligible_user(
    context,
    field,
    value,
):
    setattr(
        context.user,
        field,
        value,
    )

    with pytest.raises(ProblemAccessDeniedError):
        await context.policy.require_submitter(
            context.submitter_id,
        )


@pytest.mark.asyncio
async def test_platform_approval_required(context):
    context.approvals.can_user_login.return_value = False

    with pytest.raises(ProblemAccessDeniedError):
        await context.policy.require_submitter(
            context.submitter_id,
        )


# ============================================================
# Candidate Reader Authorization
# ============================================================


@pytest.mark.asyncio
async def test_submitter_reader_permissions(context):
    result = await context.policy.require_reader(
        context.submitter_id,
    )

    assert result is False


@pytest.mark.asyncio
async def test_reviewer_reader_permissions(context):
    result = await context.policy.require_reader(
        context.reviewer_id,
    )

    assert result is True


@pytest.mark.asyncio
async def test_unauthorized_reader(context):
    with pytest.raises(ProblemAccessDeniedError):
        await context.policy.require_reader(
            uuid4(),
        )


# ============================================================
# Separation of Duties
# ============================================================


@pytest.mark.asyncio
async def test_independent_reviewer_allowed(context):
    await context.policy.require_review_decision(
        reviewer_id=context.reviewer_id,
        submitted_by_id=context.submitter_id,
    )


@pytest.mark.asyncio
async def test_self_review_rejected(context):
    with pytest.raises(
        ProblemAccessDeniedError,
        match="Self-review",
    ):
        await context.policy.require_review_decision(
            reviewer_id=context.reviewer_id,
            submitted_by_id=context.reviewer_id,
        )


# ============================================================
# Deny-by-default Authorization
# ============================================================


@pytest.mark.asyncio
async def test_empty_permissions_deny_access(context):
    context.settings.security.problem_submitter_user_ids = frozenset()

    context.settings.security.problem_reviewer_user_ids = frozenset()

    policy = ProblemAccessPolicy(
        AsyncMock(),
    )

    with pytest.raises(ProblemAccessDeniedError):
        await policy.require_submitter(
            context.submitter_id,
        )

    with pytest.raises(ProblemAccessDeniedError):
        await policy.require_reviewer(
            context.reviewer_id,
        )

    with pytest.raises(ProblemAccessDeniedError):
        await policy.require_reader(
            context.submitter_id,
        )

    context.users.get_by_id.assert_not_awaited()


@pytest.mark.asyncio
async def test_matching_instance_does_not_grant_permissions(context):
    assert context.policy.instance_url == INSTANCE_URL

    with pytest.raises(ProblemAccessDeniedError):
        await context.policy.require_submitter(
            uuid4(),
        )

    with pytest.raises(ProblemAccessDeniedError):
        await context.policy.require_reviewer(
            uuid4(),
        )
