"""Shared, fail-closed rate limit policies, using independent transactions."""

import hashlib
import logging
from dataclasses import dataclass
from http import HTTPStatus
from secrets import randbelow

from app.exceptions.base import BaseApplicationException
from app.infrastructure.database.repositories.rate_limit import (
    RateLimitRepository,
    RateLimitReservation,
)
from app.infrastructure.database.session import SessionFactory

logger = logging.getLogger(__name__)


@dataclass(frozen=True, slots=True)
class RateLimitPolicy:
    scope: str
    limit: int
    window_seconds: int


# Initial conservative policies. Login aliases share the canonical account
# key; IP limits additionally cover attempts for nonexistent accounts.
REGISTRATION_IP = RateLimitPolicy("registration-ip", 5, 15 * 60)
LOGIN_IP = RateLimitPolicy("login-ip", 30, 15 * 60)
LOGIN_ACCOUNT = RateLimitPolicy("login-account", 5, 15 * 60)
LOGIN_UNKNOWN = RateLimitPolicy("login-unknown", 5, 15 * 60)
REFRESH_IP = RateLimitPolicy("refresh-ip", 60, 15 * 60)
VERIFY_IP = RateLimitPolicy("verify-email-ip", 30, 10 * 60)
RESEND_IP = RateLimitPolicy("resend-email-ip", 10, 15 * 60)
INCIDENT_USER = RateLimitPolicy("incident-user", 10, 60)


class RateLimitExceededError(BaseApplicationException):
    def __init__(self, retry_after: int) -> None:
        self.retry_after = max(1, retry_after)
        super().__init__(
            message="Too many requests. Please try again later.",
            error_code="RATE_LIMIT_EXCEEDED",
            status_code=HTTPStatus.TOO_MANY_REQUESTS,
            details={"retry_after": self.retry_after},
        )


def rate_limit_key(policy: RateLimitPolicy, principal: str) -> str:
    # Pseudonymous bucket keys; never store a password, JWT or raw email/IP.
    digest = hashlib.sha256(principal.encode("utf-8")).hexdigest()
    return f"{policy.scope}:{digest}"


class RateLimitService:
    def __init__(self, session_factory=None) -> None:
        self._session_factory = session_factory or SessionFactory

    async def reserve(
        self, policy: RateLimitPolicy, principal: str,
    ) -> RateLimitReservation:
        # Bounded opportunistic cleanup, in a different transaction, to avoid
        # holding expired-row locks while reserving an unrelated bucket.
        if randbelow(32) == 0:
            try:
                async with self._session_factory() as db:
                    await RateLimitRepository(db).delete_expired()
                    await db.commit()
            except Exception:
                logger.warning("Rate limit expiry cleanup failed.", exc_info=True)

        # The counter is committed in its own session before protected work.
        # A downstream rollback cannot refund a failed attempt.
        async with self._session_factory() as db:
            decision = await RateLimitRepository(db).reserve(
                key=rate_limit_key(policy, principal),
                limit=policy.limit,
                window_seconds=policy.window_seconds,
            )
            await db.commit()

        if decision.reservation is None:
            raise RateLimitExceededError(decision.retry_after)
        return decision.reservation

    async def refund_successful_login(self, reservation: RateLimitReservation) -> None:
        # A cleanup failure must not turn valid credentials into a false
        # authentication failure. Keep the conservative count if refund fails.
        try:
            async with self._session_factory() as db:
                await RateLimitRepository(db).refund(reservation)
                await db.commit()
        except Exception:
            logger.warning("Successful login rate limit refund failed.", exc_info=True)
