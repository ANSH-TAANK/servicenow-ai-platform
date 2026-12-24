"""Atomic PostgreSQL rate-limit reservation, refund and expiry cleanup."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from math import ceil

from sqlalchemy import case, delete, func, or_, select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.models.rate_limit import RateLimitCounter


@dataclass(frozen=True, slots=True)
class RateLimitReservation:
    key: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class RateLimitDecision:
    reservation: RateLimitReservation | None
    retry_after: int = 0


class RateLimitRepository:
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    async def reserve(
        self, *, key: str, limit: int, window_seconds: int,
    ) -> RateLimitDecision:
        if limit < 1 or window_seconds < 1:
            raise ValueError("Rate limit and window must be positive.")

        table = RateLimitCounter.__table__
        now = func.now()
        expires_at = now + timedelta(seconds=window_seconds)
        expired = table.c.expires_at <= now
        statement = insert(table).values(
            key=key, hit_count=1, expires_at=expires_at,
        )
        # The conflicting row is serialized by PostgreSQL. Even concurrent
        # requests cannot reserve more than the configured window capacity.
        statement = statement.on_conflict_do_update(
            index_elements=[table.c.key],
            set_={
                "hit_count": case((expired, 1), else_=table.c.hit_count + 1),
                "expires_at": case((expired, expires_at), else_=table.c.expires_at),
            },
            where=or_(expired, table.c.hit_count < limit),
        ).returning(table.c.expires_at)
        result = await self._db.execute(statement)
        expiry = result.scalar_one_or_none()
        if expiry is not None:
            return RateLimitDecision(RateLimitReservation(key, expiry))

        # No row is returned when the existing window is at capacity.
        result = await self._db.execute(
            select(table.c.expires_at, now).where(table.c.key == key),
        )
        expiry, server_now = result.one()
        retry_after = max(1, ceil((expiry - server_now).total_seconds()))
        return RateLimitDecision(None, retry_after)

    async def refund(self, reservation: RateLimitReservation) -> None:
        """Refund one successful login only within the reservation's window."""
        table = RateLimitCounter.__table__
        await self._db.execute(
            update(table)
            .where(
                table.c.key == reservation.key,
                table.c.expires_at == reservation.expires_at,
                table.c.expires_at > func.now(),
                table.c.hit_count > 0,
            )
            .values(hit_count=table.c.hit_count - 1),
        )

    async def delete_expired(self, *, batch_size: int = 100) -> None:
        table = RateLimitCounter.__table__
        keys = (
            select(table.c.key)
            .where(table.c.expires_at <= func.now())
            .order_by(table.c.expires_at)
            .limit(batch_size)
            .with_for_update(skip_locked=True)
        )
        await self._db.execute(delete(table).where(table.c.key.in_(keys)))
