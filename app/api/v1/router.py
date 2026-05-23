from __future__ import annotations

from fastapi import APIRouter
from app.api.v1.endpoints import exchange, market, account, orders
from app.api.v1.ws import streams as ws_streams

router = APIRouter(prefix="/api/v1")

router.include_router(exchange.router)
router.include_router(market.router)
router.include_router(account.router)
router.include_router(orders.router)
router.include_router(ws_streams.router)
