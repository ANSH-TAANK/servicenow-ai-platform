"""
Pytest Fixtures

Purpose:
- Provide reusable fixtures for repository and integration tests.
- Manage database session lifecycle.
- Roll back test database changes even when tests call session.commit().
"""

from collections.abc import AsyncGenerator

import pytest_asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.infrastructure.database.session import SessionFactory

# ============================================================
# Database Session Fixture
# ============================================================


@pytest_asyncio.fixture
async def db() -> AsyncGenerator[AsyncSession, None]:
    """
    Provide a transaction-isolated asynchronous database session.

    The outer session owns a database connection and transaction.
    The test session uses SAVEPOINTs on that connection, allowing
    normal repository commit/rollback operations without committing
    the outer transaction.

    Roll back the outer transaction after the test, including failures.
    """

    async with SessionFactory() as outer_session:
        connection = await outer_session.connection()

        try:
            async with SessionFactory(
                bind=connection,
                join_transaction_mode="create_savepoint",
            ) as session:
                yield session
        finally:
            # The test session has closed before the outer transaction
            # is rolled back, so its savepoints are released safely.
            await outer_session.rollback()
