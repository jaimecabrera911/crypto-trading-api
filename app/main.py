from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from loguru import logger
import sys

from app.core.config import settings
from app.api.v1.router import router as v1_router
from app.middlewares.error_handlers import register_exception_handlers
from app.database.session import create_tables, dispose_engine
from app.services.exchange_service import ExchangeService


def configure_logging() -> None:
    logger.remove()
    logger.add(
        sys.stdout,
        level=settings.log_level.upper(),
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
    )
    logger.add(
        "logs/trading_api_{time:YYYY-MM-DD}.log",
        rotation="1 day",
        retention="30 days",
        level="INFO",
        format="{time} | {level: <8} | {name}:{function}:{line} - {message}",
    )


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    configure_logging()
    logger.info("Starting Crypto Trading API...")
    logger.info(f"Active exchange: {settings.active_exchange}")
    logger.info(f"Database: {settings.database_url.split('://')[0]}://...")

    await create_tables()

    await ExchangeService.get_instance()

    yield

    logger.info("Shutting down Crypto Trading API...")
    service = await ExchangeService.get_instance()
    await service.close()
    await dispose_engine()


app = FastAPI(
    title="Crypto Trading API",
    description="Unified REST & WebSocket API for multi-exchange cryptocurrency trading",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)
app.include_router(v1_router)


@app.get("/health", tags=["Health"])
async def health_check() -> dict[str, str | bool]:
    return {
        "status": "healthy",
        "service": "crypto-trading-api",
        "version": "1.0.0",
    }
