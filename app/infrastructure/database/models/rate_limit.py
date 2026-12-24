"""Persistent, bounded-window security rate limit counters."""

from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.infrastructure.database.base import Base


class RateLimitCounter(Base):
    __tablename__ = "security_rate_limits"
    __table_args__ = (
        CheckConstraint("hit_count >= 0", name="ck_security_rate_limits_nonnegative"),
    )

    key: Mapped[str] = mapped_column(String(128), primary_key=True)
    hit_count: Mapped[int] = mapped_column(Integer, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False, index=True,
    )
