from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Any


class TickerResponse(BaseModel):
    symbol: str
    bid: float | None = None
    ask: float | None = None
    spread: float | None = None
    last: float | None = None
    high: float | None = None
    low: float | None = None
    baseVolume: float | None = None
    quoteVolume: float | None = None
    percentage: float | None = None
    timestamp: int | None = None
    datetime: str | None = None


class OrderBookResponse(BaseModel):
    symbol: str
    bids: list[list[float]]
    asks: list[list[float]]
    timestamp: int | None = None
    datetime: str | None = None
    nonce: int | None = None


class CandleResponse(BaseModel):
    timestamp: int
    datetime: str
    open: float
    high: float
    low: float
    close: float
    volume: float


class CandleListResponse(BaseModel):
    candles: list[CandleResponse]
