"""Issue, rotate and revoke signed JWT session families."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy.ext.asyncio import AsyncSession

from app.application.auth.exceptions import InvalidCredentialsError
from app.application.auth.responses import LoginResponse, MessageResponse
from app.core.constants import (
    BEARER_TOKEN_TYPE, JWT_EXP, JWT_JTI, JWT_SESSION_ID, JWT_SUBJECT,
)
from app.core.security import (
    create_access_token, create_refresh_token, decode_access_token, decode_refresh_token,
)
from app.core.security.exceptions import SecurityError
from app.infrastructure.database.models.auth_session import AuthSession
from app.infrastructure.database.repositories.auth_session import AuthSessionRepository
from app.infrastructure.database.repositories.user import UserRepository


class AuthSessionService:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db
        self._sessions = AuthSessionRepository(db)
        self._users = UserRepository(db)

    @staticmethod
    def _claims(token: str, *, refresh: bool) -> tuple[UUID, UUID, UUID]:
        """Require a signed, typed, unexpired token with well-formed identities."""
        try:
            payload = decode_refresh_token(token) if refresh else decode_access_token(token)
            return (
                UUID(payload[JWT_SUBJECT]),
                UUID(payload[JWT_SESSION_ID]),
                UUID(payload[JWT_JTI]),
            )
        except (SecurityError, KeyError, TypeError, ValueError, AttributeError) as exc:
            raise InvalidCredentialsError("Invalid or expired session.") from exc

    @staticmethod
    def _valid_session(session: AuthSession | None, user_id: UUID) -> bool:
        return bool(
            session is not None
            and session.user_id == user_id
            and session.revoked_at is None
            and session.expires_at > datetime.now(UTC)
        )

    async def _check_user(self, user_id: UUID) -> None:
        user = await self._users.get_by_id(user_id)
        if (
            user is None or not user.is_active or user.deleted_at is not None
            or not user.is_verified
        ):
            raise InvalidCredentialsError("Invalid or expired session.")

    @staticmethod
    def _pair(user_id: UUID, session_id: UUID, expiry: datetime) -> tuple[LoginResponse, UUID]:
        refresh_token = create_refresh_token(
            str(user_id), session_id=str(session_id), expires_at=expiry,
        )
        access_token = create_access_token(
            str(user_id), session_id=str(session_id), expires_at=expiry,
        )
        refresh_jti = UUID(decode_refresh_token(refresh_token)[JWT_JTI])
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type=BEARER_TOKEN_TYPE,
        ), refresh_jti

    async def create(self, user_id: UUID) -> LoginResponse:
        """Create a session in the login transaction; caller commits before returning."""
        session_id = uuid4()
        refresh_token = create_refresh_token(
            str(user_id), session_id=str(session_id),
        )
        payload = decode_refresh_token(refresh_token)
        expiry = datetime.fromtimestamp(payload[JWT_EXP], tz=UTC)
        access_token = create_access_token(
            str(user_id), session_id=str(session_id), expires_at=expiry,
        )
        await self._sessions.delete_expired()
        await self._sessions.create(AuthSession(
            id=session_id,
            user_id=user_id,
            refresh_jti=UUID(payload[JWT_JTI]),
            expires_at=expiry,
        ))
        return LoginResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            token_type=BEARER_TOKEN_TYPE,
        )

    async def refresh(self, token: str) -> LoginResponse:
        user_id, session_id, presented_jti = self._claims(token, refresh=True)

        # Row-level locking serializes refresh and logout across workers.
        session = await self._sessions.get(session_id, for_update=True)
        if not self._valid_session(session, user_id):
            raise InvalidCredentialsError("Invalid or expired session.")

        if session.refresh_jti != presented_jti:
            # A valid signed token from this family has already been rotated.
            # Persist revocation before reporting replay, so rollback on error
            # cannot resurrect the family or its newer access/refresh tokens.
            session.revoked_at = datetime.now(UTC)
            await self._db.commit()
            raise InvalidCredentialsError("Invalid or expired session.")

        await self._check_user(user_id)

        try:
            response, new_jti = self._pair(user_id, session_id, session.expires_at)
        except SecurityError as exc:
            # The absolute deadline may have elapsed during token issuance.
            raise InvalidCredentialsError("Invalid or expired session.") from exc
        session.refresh_jti = new_jti
        await self._db.commit()
        return response

    async def require_access(self, token: str) -> UUID:
        user_id, session_id, _ = self._claims(token, refresh=False)
        session = await self._sessions.get(session_id)
        if not self._valid_session(session, user_id):
            raise InvalidCredentialsError("Invalid or expired session.")
        await self._check_user(user_id)
        return user_id

    async def logout(self, token: str) -> MessageResponse:
        """Revoke the session associated with a signed access token, idempotently."""
        user_id, session_id, _ = self._claims(token, refresh=False)
        session = await self._sessions.get(session_id, for_update=True)
        if session is None or session.user_id != user_id:
            raise InvalidCredentialsError("Invalid or expired session.")
        if session.revoked_at is None:
            session.revoked_at = datetime.now(UTC)
            await self._db.commit()
        return MessageResponse(message="Logged out successfully.")
