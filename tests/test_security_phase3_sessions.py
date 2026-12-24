"""Session issuance, refresh rotation, replay detection and logout."""

import asyncio
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, Mock
from uuid import UUID, uuid4

import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import delete

from app.api.dependencies.auth import get_auth_service, get_current_user_id
from app.api.v1.endpoints.auth import router
from app.application.auth.exceptions import InvalidCredentialsError
from app.application.auth.responses import MessageResponse
from app.application.auth.session_service import AuthSessionService
from app.core.constants import JWT_EXP, JWT_JTI, JWT_SESSION_ID, JWT_SUBJECT
from app.core.security import create_access_token, create_refresh_token, decode_access_token, decode_refresh_token
from app.exceptions.handlers import register_exception_handlers
from app.infrastructure.database.models.user import User
from app.infrastructure.database.repositories.auth_session import AuthSessionRepository
from app.infrastructure.database.repositories.user import UserRepository
from app.infrastructure.database.session import SessionFactory, get_db


async def create_user(db):
    identity = uuid4().hex[:16]
    user = await UserRepository(db).create(User(
        username="session_" + identity,
        full_name="Session security regression test",
        email=identity + "@example.com",
        password_hash="unused-test-hash",
        is_active=True,
        is_verified=True,
        is_servicenow_user=False,
    ))
    return user


@pytest.mark.asyncio
async def test_session_creation_requires_issued_session_for_access(db):
    user = await create_user(db)
    service = AuthSessionService(db)
    tokens = await service.create(user.id)
    await db.commit()
    access = decode_access_token(tokens.access_token)
    refresh = decode_refresh_token(tokens.refresh_token)
    assert access[JWT_SESSION_ID] == refresh[JWT_SESSION_ID]
    assert access[JWT_SUBJECT] == str(user.id)
    row = await AuthSessionRepository(db).get(UUID(refresh[JWT_SESSION_ID]))
    assert str(row.refresh_jti) == refresh[JWT_JTI]
    assert row.revoked_at is None
    assert await service.require_access(tokens.access_token) == user.id

    with pytest.raises(InvalidCredentialsError):
        await service.require_access(create_access_token(str(user.id)))
    with pytest.raises(InvalidCredentialsError):
        await service.refresh(create_refresh_token(str(user.id)))


@pytest.mark.asyncio
async def test_refresh_rotation_and_absolute_expiry(db):
    user = await create_user(db)
    service = AuthSessionService(db)
    first = await service.create(user.id)
    await db.commit()
    second = await service.refresh(first.refresh_token)
    first_claims = decode_refresh_token(first.refresh_token)
    second_claims = decode_refresh_token(second.refresh_token)
    assert first_claims[JWT_SESSION_ID] == second_claims[JWT_SESSION_ID]
    assert first_claims[JWT_JTI] != second_claims[JWT_JTI]
    assert second_claims[JWT_EXP] <= first_claims[JWT_EXP]
    assert await service.require_access(second.access_token) == user.id
    # Old access remains valid until expiration, unless the family is revoked.
    assert await service.require_access(first.access_token) == user.id


@pytest.mark.asyncio
async def test_refresh_reuse_revokes_entire_family_even_after_error_rollback(db):
    user = await create_user(db)
    service = AuthSessionService(db)
    first = await service.create(user.id)
    await db.commit()
    second = await service.refresh(first.refresh_token)
    session_id = UUID(decode_refresh_token(second.refresh_token)[JWT_SESSION_ID])
    with pytest.raises(InvalidCredentialsError):
        await service.refresh(first.refresh_token)
    await db.rollback()
    row = await AuthSessionRepository(db).get(session_id)
    assert row.revoked_at is not None
    for token in (first.access_token, second.access_token):
        with pytest.raises(InvalidCredentialsError):
            await service.require_access(token)
    with pytest.raises(InvalidCredentialsError):
        await service.refresh(second.refresh_token)


@pytest.mark.asyncio
async def test_logout_revokes_only_current_session_and_is_idempotent(db):
    user = await create_user(db)
    service = AuthSessionService(db)
    first = await service.create(user.id)
    second = await service.create(user.id)
    await db.commit()
    assert (await service.logout(first.access_token)).message == "Logged out successfully."
    assert (await service.logout(first.access_token)).message == "Logged out successfully."
    with pytest.raises(InvalidCredentialsError):
        await service.require_access(first.access_token)
    with pytest.raises(InvalidCredentialsError):
        await service.refresh(first.refresh_token)
    assert await service.require_access(second.access_token) == user.id
    assert (await service.refresh(second.refresh_token)).refresh_token


@pytest.mark.asyncio
async def test_disabled_account_cannot_access_or_refresh(db):
    user = await create_user(db)
    service = AuthSessionService(db)
    tokens = await service.create(user.id)
    await db.commit()
    user.is_active = False
    await UserRepository(db).update(user)
    await db.commit()
    with pytest.raises(InvalidCredentialsError):
        await service.require_access(tokens.access_token)
    with pytest.raises(InvalidCredentialsError):
        await service.refresh(tokens.refresh_token)


@pytest.mark.asyncio
async def test_token_type_and_expiry_enforced(db):
    user = await create_user(db)
    service = AuthSessionService(db)
    tokens = await service.create(user.id)
    await db.commit()
    sid = decode_access_token(tokens.access_token)[JWT_SESSION_ID]
    expired = create_access_token(str(user.id), session_id=sid,
                                  expires_at=datetime.now(UTC) - timedelta(seconds=5))
    for token in (expired, tokens.refresh_token, "not-a-token"):
        with pytest.raises(InvalidCredentialsError):
            await service.require_access(token)
    with pytest.raises(InvalidCredentialsError):
        await service.refresh(tokens.access_token)


@pytest.mark.asyncio
async def test_session_ownership_matches_signed_subject(db):
    first_user = await create_user(db)
    second_user = await create_user(db)
    service = AuthSessionService(db)
    tokens = await service.create(first_user.id)
    await db.commit()
    sid = decode_access_token(tokens.access_token)[JWT_SESSION_ID]
    mismatched = create_access_token(str(second_user.id), session_id=sid)
    with pytest.raises(InvalidCredentialsError):
        await service.require_access(mismatched)
    with pytest.raises(InvalidCredentialsError):
        await service.logout(mismatched)
    assert await service.require_access(tokens.access_token) == first_user.id


@pytest.mark.asyncio
async def test_concurrent_refreshes_serialize_and_replay_revokes_family():
    """Re-run one refresh token concurrently against independent DB sessions."""
    user_id = None
    try:
        async with SessionFactory() as db:
            user = await create_user(db)
            user_id = user.id
            original = await AuthSessionService(db).create(user.id)
            await db.commit()

        async def rotate():
            async with SessionFactory() as db:
                try:
                    return await AuthSessionService(db).refresh(original.refresh_token)
                except InvalidCredentialsError:
                    return None

        results = await asyncio.gather(rotate(), rotate())
        accepted = [result for result in results if result is not None]
        assert len(accepted) == 1
        async with SessionFactory() as db:
            service = AuthSessionService(db)
            # The losing replay revokes the family, including the winner.
            with pytest.raises(InvalidCredentialsError):
                await service.require_access(accepted[0].access_token)
            with pytest.raises(InvalidCredentialsError):
                await service.refresh(accepted[0].refresh_token)
    finally:
        if user_id is not None:
            async with SessionFactory() as db:
                # FK cascade deletes only this test user's session records.
                await db.execute(delete(User).where(User.id == user_id))
                await db.commit()


def test_logout_route_requires_bearer_and_forwards_current_token():
    app = FastAPI()
    register_exception_handlers(app)
    app.include_router(router)
    mock_service = Mock(logout=AsyncMock(return_value=MessageResponse(message="Logged out successfully.")))
    app.dependency_overrides[get_auth_service] = lambda: mock_service
    client = TestClient(app)
    assert client.post("/auth/logout").status_code == 401
    mock_service.logout.assert_not_awaited()
    response = client.post("/auth/logout", headers={"Authorization": "Bearer test-token"})
    assert response.status_code == 200
    mock_service.logout.assert_awaited_once_with("test-token")


def test_bad_bearer_is_401_not_500():
    app = FastAPI()
    register_exception_handlers(app)
    app.dependency_overrides[get_db] = lambda: Mock()

    @app.get("/protected")
    async def protected(user_id: UUID = Depends(get_current_user_id)):
        return {"user_id": str(user_id)}

    response = TestClient(app).get("/protected", headers={"Authorization": "Bearer bad-token"})
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == "INVALID_CREDENTIALS"
