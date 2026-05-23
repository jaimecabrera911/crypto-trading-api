from __future__ import annotations

from typing import AsyncGenerator
from app.services.exchange_service import ExchangeService
from app.database.session import get_async_session as get_db_session
from sqlalchemy.ext.asyncio import AsyncSession


async def get_exchange_service() -> AsyncGenerator[ExchangeService, None]:
    service = await ExchangeService.get_instance()
    try:
        yield service
    finally:
        pass


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async for session in get_db_session():
        yield session
