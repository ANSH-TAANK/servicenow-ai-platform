"""OTP failure and resend lifecycle tests, plus login account throttling."""

from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest

from app.application.auth import service as auth_module
from app.application.auth.exceptions import (
    InvalidCredentialsError, VerificationAttemptsExceededError,
    VerificationCodeInvalidError, VerificationResendLimitExceededError,
    VerificationResendTooSoonError,
)
from app.application.auth.rate_limit import LOGIN_ACCOUNT, RateLimitExceededError
from app.application.auth.requests import LoginRequest, ResendVerificationRequest, VerifyEmailRequest
from app.core.constants import MAX_OTP_VERIFICATION_ATTEMPTS
from app.domain.verification.enums import VerificationStatus


@pytest.fixture
def scenario():
    service = auth_module.AuthenticationService.__new__(auth_module.AuthenticationService)
    user = SimpleNamespace(id=uuid4(), email="phase2@example.com",
                           full_name="Phase Two", is_verified=False,
                           password_hash="fake-hash", is_active=True, deleted_at=None)
    now = datetime.now(UTC)
    code = SimpleNamespace(
        status=VerificationStatus.PENDING, code_hash="old-hash",
        failed_attempts=0, resend_attempts=0, last_resend_at=None,
        created_at=now - timedelta(minutes=2),
        expires_at=now + timedelta(minutes=8), verified_at=None,
    )
    service._db = AsyncMock()
    service._users = Mock(update=AsyncMock())
    service._verification_codes = Mock(update=AsyncMock())
    service._email_service = Mock(send_email=AsyncMock(return_value=SimpleNamespace(success=True)))
    service._rate_limiter = Mock(
        reserve=AsyncMock(return_value="reservation"),
        refund_successful_login=AsyncMock(),
    )
    service._get_user_by_identifier = AsyncMock(return_value=user)
    service._get_latest_verification_code = AsyncMock(return_value=code)
    service._sessions = Mock(create=AsyncMock(return_value="tokens"))
    return SimpleNamespace(service=service, user=user, code=code)


def verify_request():
    return VerifyEmailRequest(email="phase2@example.com", verification_code="123456")


def resend_request():
    return ResendVerificationRequest(email="phase2@example.com")


@pytest.mark.asyncio
async def test_wrong_attempt_is_committed_before_exception(scenario):
    with patch.object(auth_module, "verify_verification_code", return_value=False):
        with pytest.raises(VerificationCodeInvalidError):
            await scenario.service.verify_email(verify_request())
    assert scenario.code.failed_attempts == 1
    scenario.service._verification_codes.update.assert_awaited_once_with(scenario.code)
    scenario.service._db.commit.assert_awaited_once()


@pytest.mark.asyncio
async def test_fifth_wrong_code_locks_the_issued_code(scenario):
    scenario.code.failed_attempts = MAX_OTP_VERIFICATION_ATTEMPTS - 1
    with patch.object(auth_module, "verify_verification_code", return_value=False):
        with pytest.raises(VerificationAttemptsExceededError):
            await scenario.service.verify_email(verify_request())
    assert scenario.code.failed_attempts == MAX_OTP_VERIFICATION_ATTEMPTS
    assert scenario.code.status == VerificationStatus.FAILED
    scenario.service._db.commit.assert_awaited_once()
    with patch.object(auth_module, "verify_verification_code", return_value=True) as verify:
        with pytest.raises(VerificationAttemptsExceededError):
            await scenario.service.verify_email(verify_request())
    verify.assert_not_called()


@pytest.mark.asyncio
async def test_locked_or_expired_code_can_be_rotated(scenario):
    code = scenario.code
    code.status = VerificationStatus.FAILED
    code.failed_attempts = MAX_OTP_VERIFICATION_ATTEMPTS
    code.expires_at = datetime.now(UTC) - timedelta(minutes=1)
    with patch.object(auth_module, "generate_verification_code", return_value="654321"), \
         patch.object(auth_module, "hash_verification_code", return_value="new-hash"):
        response = await scenario.service.resend_verification(resend_request())
    assert code.code_hash == "new-hash"
    assert code.failed_attempts == 0
    assert code.resend_attempts == 1
    assert code.status == VerificationStatus.PENDING
    assert code.expires_at > datetime.now(UTC)
    scenario.service._db.commit.assert_awaited_once()
    message = scenario.service._email_service.send_email.await_args.args[0]
    assert message.context["otp"] == "654321"
    assert "654321" not in response.message


@pytest.mark.asyncio
async def test_resend_cooldown_and_cap(scenario):
    scenario.code.last_resend_at = datetime.now(UTC)
    with pytest.raises(VerificationResendTooSoonError):
        await scenario.service.resend_verification(resend_request())
    scenario.code.last_resend_at = datetime.now(UTC) - timedelta(minutes=2)
    scenario.code.resend_attempts = 3
    with pytest.raises(VerificationResendLimitExceededError):
        await scenario.service.resend_verification(resend_request())
    scenario.service._db.commit.assert_not_awaited()
    scenario.service._email_service.send_email.assert_not_awaited()


@pytest.mark.asyncio
async def test_resend_batch_recovers_after_one_hour(scenario):
    scenario.code.resend_attempts = 3
    scenario.code.last_resend_at = datetime.now(UTC) - timedelta(minutes=61)
    with patch.object(auth_module, "generate_verification_code", return_value="654321"), \
         patch.object(auth_module, "hash_verification_code", return_value="new-hash"):
        await scenario.service.resend_verification(resend_request())
    assert scenario.code.resend_attempts == 1


@pytest.mark.asyncio
async def test_resend_verified_user_does_not_send(scenario):
    scenario.user.is_verified = True
    await scenario.service.resend_verification(resend_request())
    scenario.service._email_service.send_email.assert_not_awaited()


@pytest.mark.asyncio
async def test_login_aliases_use_canonical_account_and_only_success_refunded(scenario):
    scenario.user.is_verified = True
    first = LoginRequest(identifier="phase2@example.com", password="WrongPassword123!")
    second = LoginRequest(identifier="phase2", password="CorrectPassword123!")
    with patch.object(auth_module, "verify_password", return_value=False):
        with pytest.raises(InvalidCredentialsError):
            await scenario.service.login(first)
    scenario.service._rate_limiter.refund_successful_login.assert_not_awaited()
    with patch.object(auth_module, "verify_password", return_value=True):
        assert await scenario.service.login(second) == "tokens"
    calls = scenario.service._rate_limiter.reserve.await_args_list
    assert calls[0].args == calls[1].args == (LOGIN_ACCOUNT, str(scenario.user.id))
    scenario.service._rate_limiter.refund_successful_login.assert_awaited_once_with("reservation")


@pytest.mark.asyncio
async def test_rate_limited_login_never_hashes_password(scenario):
    scenario.service._rate_limiter.reserve.side_effect = RateLimitExceededError(60)
    request = LoginRequest(identifier="phase2", password="CorrectPassword123!")
    with patch.object(auth_module, "verify_password") as verify:
        with pytest.raises(RateLimitExceededError):
            await scenario.service.login(request)
    verify.assert_not_called()


@pytest.mark.asyncio
async def test_failed_otp_survives_request_transaction_rollback(db):
    """Use real PostgreSQL records; the fixture rolls back all test data."""
    from app.domain.verification.enums import VerificationPurpose
    from app.infrastructure.database.models.user import User
    from app.infrastructure.database.models.verification_code import VerificationCode
    from app.infrastructure.database.repositories.user import UserRepository
    from app.infrastructure.database.repositories.verification_code_repository import (
        VerificationCodeRepository,
    )

    identity = uuid4().hex[:16]
    user = await UserRepository(db).create(User(
        username="otp_" + identity,
        full_name="OTP regression test",
        email=identity + "@example.com",
        password_hash="unused-test-hash",
        is_active=True,
        is_verified=False,
        is_servicenow_user=False,
    ))
    code = await VerificationCodeRepository(db).create(VerificationCode(
        user_id=user.id,
        purpose=VerificationPurpose.EMAIL_VERIFICATION,
        status=VerificationStatus.PENDING,
        code_hash="test-hash",
        expires_at=datetime.now(UTC) + timedelta(minutes=10),
    ))
    code_id = code.id
    email = user.email
    await db.commit()
    service = auth_module.AuthenticationService(db, Mock())
    with patch.object(auth_module, "verify_verification_code", return_value=False):
        with pytest.raises(VerificationCodeInvalidError):
            await service.verify_email(VerifyEmailRequest(email=email, verification_code="123456"))
    # A request cleanup rollback must not erase the attempt already committed.
    await db.rollback()
    persisted = await VerificationCodeRepository(db).get_by_id(code_id)
    assert persisted.failed_attempts == 1
    assert persisted.status == VerificationStatus.PENDING
