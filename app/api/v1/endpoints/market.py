from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from app.services.exchange_service import ExchangeService
from app.core.dependencies import get_exchange_service
from app.schemas.market import TickerResponse, OrderBookResponse, CandleResponse

router = APIRouter(prefix="/market", tags=["Market"])


@router.get("/ticker", response_model=TickerResponse)
async def get_ticker(
    symbol: str = Query(..., pattern=r"^[A-Z]+/[A-Z]+$", description="e.g. BTC/USDT"),
    service: ExchangeService = Depends(get_exchange_service),
) -> TickerResponse:
    result = await service.get_ticker(symbol)
    return TickerResponse(**result)


@router.get("/orderbook", response_model=OrderBookResponse)
async def get_orderbook(
    symbol: str = Query(..., pattern=r"^[A-Z]+/[A-Z]+$", description="e.g. BTC/USDT"),
    limit: int = Query(default=20, ge=1, le=100, description="Depth (1-100)"),
    service: ExchangeService = Depends(get_exchange_service),
) -> OrderBookResponse:
    result = await service.get_orderbook(symbol, limit)
    return OrderBookResponse(**result)


@router.get("/candles", response_model=list[CandleResponse])
async def get_candles(
    symbol: str = Query(..., pattern=r"^[A-Z]+/[A-Z]+$", description="e.g. BTC/USDT"),
    timeframe: str = Query(default="1h", description="1m,5m,15m,30m,1h,4h,1d,1w"),
    limit: int = Query(default=100, ge=1, le=1000, description="Number of candles"),
    service: ExchangeService = Depends(get_exchange_service),
) -> list[CandleResponse]:
    result = await service.get_candles(symbol, timeframe, limit)
    return [CandleResponse(**c) for c in result]
