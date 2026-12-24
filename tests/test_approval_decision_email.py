"""Manual approval callback notification tests (no live email calls)."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock
from uuid import uuid4

import pytest

from app.application.approval.exceptions import ApprovalAlreadyProcessedError
from app.application.approval.requests import ApprovalCallbackRequest
from app.application.approval.service import ApprovalService
from app.domain.enums.approval import ApprovalStatus
from app.infrastructure.email.models import EmailSendResult
from app.infrastructure.email.renderer import EmailTemplateRenderer


@pytest.fixture
def scenario():
    user_id = uuid4()
    user = SimpleNamespace(
        id=user_id,
        full_name="Example <User>",
        email="example@example.com",
        is_servicenow_user=False,
        servicenow_sys_id=None,
        last_synced_at=None,
    )
    approval = SimpleNamespace(
        user_id=user_id,
        servicenow_number="APR-DEMO",
        status=ApprovalStatus.PENDING,
    )
    db = AsyncMock()
    email = Mock()
    email.send_email = AsyncMock(
        return_value=EmailSendResult(success=True, provider="mock"),
    )
    factory = Mock(return_value=email)
    service = ApprovalService(db, email_service_factory=factory)
    service._users = SimpleNamespace(
        get_by_id=AsyncMock(return_value=user),
        update=AsyncMock(return_value=user),
    )
    service._approvals = SimpleNamespace(
        get_by_user_and_servicenow_number=AsyncMock(return_value=approval),
        update=AsyncMock(return_value=approval),
    )
    return SimpleNamespace(
        service=service, db=db, user=user, approval=approval,
        factory=factory, email=email,
    )


def callback(scenario, action="approved", reason=None):
    return ApprovalCallbackRequest(
        fastapi_user_id=scenario.user.id,
        action=action,
        approval_request_number="APR-DEMO",
        servicenow_user_sys_id="a" * 32 if action == "approved" else None,
        reason=reason,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "action, status, template",
    [
        ("approved", ApprovalStatus.APPROVED, "access_approved.html"),
        ("rejected", ApprovalStatus.REJECTED, "access_rejected.html"),
    ],
)
async def test_email_sent_after_commit(scenario, action, status, template):
    observations = []

    async def send(message):
        observations.append((
            scenario.db.commit.await_count,
            scenario.approval.status,
            scenario.user.servicenow_sys_id,
        ))
        return EmailSendResult(success=True, provider="mock")

    scenario.email.send_email.side_effect = send
    await scenario.service.process_callback(
        callback(scenario, action, "Not eligible."),
    )
    scenario.email.send_email.assert_awaited_once()
    assert observations == [(1, status, "a" * 32 if action == "approved" else None)]
    message = scenario.email.send_email.await_args.args[0]
    assert message.template == template
    assert message.to_email == scenario.user.email
    assert message.context["approval_number"] == "APR-DEMO"
    # The renderer now owns escaping for every email template.
    assert message.context["full_name"] == "Example <User>"
    rendered = EmailTemplateRenderer().render(
        template=message.template, title=message.subject, context=message.context,
    )
    assert "Example &lt;User&gt;" in rendered
    assert "Example &amp;lt;User&amp;gt;" not in rendered
    if action == "rejected":
        assert message.context["rejection_reason"] == "Not eligible."
    scenario.service._approvals.get_by_user_and_servicenow_number.assert_awaited_once_with(
        user_id=scenario.user.id,
        approval_number="APR-DEMO",
        for_update=True,
    )
    scenario.db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_duplicate_callback_does_not_send_again(scenario):
    request = callback(scenario)
    await scenario.service.process_callback(request)
    with pytest.raises(ApprovalAlreadyProcessedError):
        await scenario.service.process_callback(request)
    scenario.email.send_email.assert_awaited_once()
    scenario.db.commit.assert_awaited_once()
    scenario.db.rollback.assert_awaited_once()


@pytest.mark.asyncio
async def test_commit_failure_prevents_email(scenario):
    scenario.db.commit.side_effect = RuntimeError("commit failed")
    with pytest.raises(RuntimeError, match="commit failed"):
        await scenario.service.process_callback(callback(scenario))
    scenario.db.rollback.assert_awaited_once()
    scenario.factory.assert_not_called()
    scenario.email.send_email.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize("failure", ["provider", "result", "factory", "recipient"])
async def test_email_failure_preserves_decision(scenario, failure):
    if failure == "provider":
        scenario.email.send_email.side_effect = RuntimeError("transport failed")
    elif failure == "result":
        scenario.email.send_email.return_value = EmailSendResult(
            success=False, provider="mock", error="rejected",
        )
    elif failure == "factory":
        scenario.factory.side_effect = ValueError("provider not configured")
    else:
        scenario.service._users.get_by_id.side_effect = RuntimeError("read failed")

    # The rejection path does not need a user lookup before commit.
    result = await scenario.service.process_callback(
        callback(scenario, "rejected", "Not eligible."),
    )
    assert result.status == ApprovalStatus.REJECTED
    scenario.db.commit.assert_awaited_once()
    scenario.db.rollback.assert_not_awaited()


@pytest.mark.asyncio
async def test_missing_reason_uses_neutral_text(scenario):
    await scenario.service.process_callback(callback(scenario, "rejected"))
    message = scenario.email.send_email.await_args.args[0]
    assert message.context["rejection_reason"] == "No reason was provided."


@pytest.mark.asyncio
async def test_untrusted_reason_is_escaped_in_rendered_email(scenario):
    await scenario.service.process_callback(
        callback(scenario, "rejected", "<script>bad</script> {{ year }}"),
    )
    message = scenario.email.send_email.await_args.args[0]
    rendered = EmailTemplateRenderer().render(
        template=message.template, title=message.subject, context=message.context,
    )
    assert "<script>bad</script>" not in rendered
    assert "&lt;script&gt;bad&lt;/script&gt;" in rendered
    assert "&#123;&#123; year &#125;&#125;" in rendered
    assert "{{ rejection_reason }}" not in rendered


@pytest.mark.asyncio
async def test_missing_email_recipient_skips_notification(scenario):
    scenario.user.email = ""
    await scenario.service.process_callback(callback(scenario, "rejected"))
    scenario.db.commit.assert_awaited_once()
    scenario.factory.assert_not_called()


@pytest.mark.asyncio
async def test_direct_service_without_email_factory_still_works(scenario):
    scenario.service._email_service_factory = None
    await scenario.service.process_callback(callback(scenario, "rejected"))
    scenario.db.commit.assert_awaited_once()
    scenario.factory.assert_not_called()
