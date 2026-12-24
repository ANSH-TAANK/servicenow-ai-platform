"""Session-family lookup and bounded expiry cleanup."""

from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models.auth_session import AuthSession


class AuthSessionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def create(self, session: AuthSession) -> None:
        self._db.add(session)
        await self._db.flush()

    async def get(self, session_id: UUID, *, for_update: bool = False) -> AuthSession | None:
        statement = select(AuthSession).where(AuthSession.id == session_id)
        if for_update:
            statement = statement.with_for_update().execution_options(populate_existing=True)
        result = await self._db.execute(statement)
        return result.scalar_one_or_none()

    async def delete_expired(self, *, batch_size: int = 100) -> None:
        keys = (
            select(AuthSession.id)
            .where(AuthSession.expires_at <= func.now())
            .order_by(AuthSession.expires_at)
            .limit(batch_size)
            .with_for_update(skip_locked=True)
        )
        await self._db.execute(delete(AuthSession).where(AuthSession.id.in_(keys)))
