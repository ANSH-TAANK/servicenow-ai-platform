"""Verify atomic PostgreSQL throttling and HTTP enforcement."""

import asyncio
from datetime import timedelta
from unittest.mock import AsyncMock, Mock, patch
from uuid import uuid4

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from sqlalchemy import delete, func, update

from app.api.dependencies.auth import get_auth_service
from app.api.dependencies.rate_limit import (
    client_principal, get_rate_limit_service, limit_incident_user,
)
from app.api.v1.endpoints.auth import router
from app.application.auth.rate_limit import (
    INCIDENT_USER, LOGIN_IP, REGISTRATION_IP, RateLimitExceededError,
    RateLimitService, rate_limit_key,
)
from app.application.auth.responses import LoginResponse
from app.exceptions.handlers import register_exception_handlers
from app.infrastructure.database.models.rate_limit import RateLimitCounter
from app.infrastructure.database.repositories.rate_limit import (
    RateLimitDecision, RateLimitRepository,
)
from app.infrastructure.database.session import SessionFactory


@pytest.mark.asyncio
async def test_rate_limit_capacity_expiry_and_refund(db):
    repo = RateLimitRepository(db)
    key = "test:" + uuid4().hex
    first = await repo.reserve(key=key, limit=2, window_seconds=60)
    assert first.reservation is not None
    assert (await repo.reserve(key=key, limit=2, window_seconds=60)).reservation
    blocked = await repo.reserve(key=key, limit=2, window_seconds=60)
    assert blocked.reservation is None
    assert 1 <= blocked.retry_after <= 60

    await repo.refund(first.reservation)
    assert (await repo.reserve(key=key, limit=2, window_seconds=60)).reservation
    assert (await repo.reserve(key=key, limit=2, window_seconds=60)).reservation is None

    await db.execute(
        update(RateLimitCounter).where(RateLimitCounter.key == key)
        .values(expires_at=func.now() - timedelta(seconds=1))
    )
    # Use a different window duration because the rollback-isolated fixture
    # shares one PostgreSQL transaction timestamp.
    assert (await repo.reserve(key=key, limit=1, window_seconds=120)).reservation
    await repo.refund(first.reservation)  # stale reservation cannot refund a new window
    assert (await repo.reserve(key=key, limit=1, window_seconds=120)).reservation is None


@pytest.mark.asyncio
async def test_atomic_capacity_across_independent_sessions():
    key = "test-concurrent:" + uuid4().hex

    async def attempt():
        async with SessionFactory() as db:
            result = await RateLimitRepository(db).reserve(
                key=key, limit=5, window_seconds=60,
            )
            await db.commit()
            return result.reservation is not None

    try:
        results = await asyncio.gather(*(attempt() for _ in range(12)))
        assert sum(results) == 5
    finally:
        # Delete only the unique bucket created by this test.
        async with SessionFactory() as db:
            await db.execute(delete(RateLimitCounter).where(RateLimitCounter.key == key))
            await db.commit()


@pytest.mark.asyncio
async def test_denial_commits_independent_transaction_before_error():
    session = AsyncMock()
    factory = Mock()
    manager = factory.return_value
    manager.__aenter__ = AsyncMock(return_value=session)
    manager.__aexit__ = AsyncMock(return_value=False)
    repository = Mock(reserve=AsyncMock(return_value=RateLimitDecision(None, 18)))
    with patch("app.application.auth.rate_limit.randbelow", return_value=1), \
         patch("app.application.auth.rate_limit.RateLimitRepository", return_value=repository):
        with pytest.raises(RateLimitExceededError) as exc:
            await RateLimitService(factory).reserve(LOGIN_IP, "192.0.2.1")
    assert exc.value.retry_after == 18
    session.commit.assert_awaited_once()
    repository.reserve.assert_awaited_once()


def test_key_scope_and_identity_are_not_raw():
    ip = "192.0.2.10"
    assert ip not in rate_limit_key(LOGIN_IP, ip)
    assert rate_limit_key(LOGIN_IP, ip) != rate_limit_key(REGISTRATION_IP, ip)
    assert rate_limit_key(LOGIN_IP, ip) == rate_limit_key(LOGIN_IP, ip)


def test_proxy_header_cannot_select_a_different_bucket():
    request = Request({
        "type": "http",
        "client": ("192.0.2.10", 1234),
        "headers": [(b"x-forwarded-for", b"198.51.100.99")],
    })
    assert client_principal(request) == "192.0.2.10"


def test_http_login_and_oauth2_share_rate_limit_policy():
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(router)
    limiter = Mock(reserve=AsyncMock(side_effect=RateLimitExceededError(25)))
    app.dependency_overrides[get_rate_limit_service] = lambda: limiter
    auth = Mock(login=AsyncMock(return_value=LoginResponse(
        access_token="test", refresh_token="test", token_type="bearer",
    )))
    app.dependency_overrides[get_auth_service] = lambda: auth
    client = TestClient(app)
    login = client.post("/auth/login", json={
        "identifier": "user@example.com", "password": "TestPassword123!",
    })
    token = client.post("/auth/token", data={
        "username": "user@example.com", "password": "TestPassword123!",
    })
    assert login.status_code == token.status_code == 429
    assert login.headers["Retry-After"] == token.headers["Retry-After"] == "25"
    assert token.json()["error"]["code"] == "RATE_LIMIT_EXCEEDED"
    assert limiter.reserve.await_args_list[0].args == limiter.reserve.await_args_list[1].args
    assert limiter.reserve.await_args_list[0].args[0] == LOGIN_IP
    auth.login.assert_not_awaited()


@pytest.mark.asyncio
async def test_incident_limiter_uses_authenticated_user_id():
    user_id = uuid4()
    limiter = Mock(reserve=AsyncMock())
    await limit_incident_user(user_id=user_id, limiter=limiter)
    limiter.reserve.assert_awaited_once_with(INCIDENT_USER, str(user_id))


def test_registration_verify_and_resend_have_independent_ip_buckets():
    from app.application.auth.rate_limit import VERIFY_IP, RESEND_IP

    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(router)
    limiter = Mock(reserve=AsyncMock(side_effect=RateLimitExceededError(20)))
    app.dependency_overrides[get_rate_limit_service] = lambda: limiter
    auth = Mock(register=AsyncMock(), verify_email=AsyncMock(), resend_verification=AsyncMock())
    app.dependency_overrides[get_auth_service] = lambda: auth
    client = TestClient(app)
    email = "person@example.com"
    cases = [
        ("/auth/register", {"email": email, "username": "person", "full_name": "Person",
                            "password": "TestPassword123!"}, REGISTRATION_IP),
        ("/auth/verify-email", {"email": email, "verification_code": "123456"}, VERIFY_IP),
        ("/auth/resend-verification", {"email": email}, RESEND_IP),
    ]
    for endpoint, body, policy in cases:
        response = client.post(endpoint, json=body)
        assert response.status_code == 429
        assert limiter.reserve.await_args.args[0] == policy
    auth.register.assert_not_awaited()
    auth.verify_email.assert_not_awaited()
    auth.resend_verification.assert_not_awaited()
