"""Fail login uniformly and preserve correct-password verification guidance."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest

from app.application.auth import service as auth_module
from app.application.auth.exceptions import (
    InvalidCredentialsError, UserNotFoundError, UserNotVerifiedError,
    VerificationCodeInvalidError,
)
from app.application.auth.rate_limit import LOGIN_ACCOUNT, LOGIN_UNKNOWN
from app.application.auth.requests import LoginRequest, VerifyEmailRequest


def service_for(user):
    service = auth_module.AuthenticationService.__new__(auth_module.AuthenticationService)
    service._rate_limiter = Mock(reserve=AsyncMock(return_value="reservation"),
                                  refund_successful_login=AsyncMock())
    service._get_user_by_identifier = AsyncMock(return_value=user)
    return service


@pytest.mark.asyncio
async def test_unknown_disabled_and_wrong_password_logins_share_error():
    request = LoginRequest(identifier="person", password="WrongPassword123!")
    user = SimpleNamespace(id=uuid4(), is_active=False, deleted_at=None,
                           is_verified=True, password_hash="fake")
    unknown = service_for(None)
    unknown._get_user_by_identifier.side_effect = UserNotFoundError()
    disabled = service_for(user)
    messages = []
    with patch.object(auth_module, "verify_dummy_password") as dummy, \
         patch.object(auth_module, "verify_password", return_value=False) as verify:
        for service in (unknown, disabled):
            with pytest.raises(InvalidCredentialsError) as exc:
                await service.login(request)
            messages.append((exc.value.status_code, exc.value.error_code, exc.value.message))
        assert dummy.call_count == 2
        verify.assert_not_called()
        user.is_active = True
        wrong = service_for(user)
        with pytest.raises(InvalidCredentialsError) as exc:
            await wrong.login(request)
        messages.append((exc.value.status_code, exc.value.error_code, exc.value.message))
    assert messages[0] == messages[1] == messages[2]
    unknown._rate_limiter.reserve.assert_awaited_once_with(LOGIN_UNKNOWN, "person")
    disabled._rate_limiter.reserve.assert_awaited_once_with(LOGIN_ACCOUNT, str(user.id))


@pytest.mark.asyncio
async def test_correct_password_unverified_user_keeps_verification_guidance():
    user = SimpleNamespace(id=uuid4(), is_active=True, deleted_at=None,
                           is_verified=False, password_hash="fake")
    service = service_for(user)
    request = LoginRequest(identifier="person", password="CorrectPassword123!")
    with patch.object(auth_module, "verify_password", return_value=True):
        with pytest.raises(UserNotVerifiedError):
            await service.login(request)
    service._rate_limiter.refund_successful_login.assert_awaited_once()


@pytest.mark.asyncio
async def test_unknown_verification_account_has_generic_wrong_code_message():
    service = service_for(None)
    service._get_user_by_identifier.side_effect = UserNotFoundError()
    with pytest.raises(VerificationCodeInvalidError):
        await service.verify_email(VerifyEmailRequest(
            email="unknown@example.com", verification_code="123456",
        ))
