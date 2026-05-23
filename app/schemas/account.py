from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Any


class BalanceResponse(BaseModel):
    exchange: str
    account_type: str
    total: dict[str, float]
    free: dict[str, float]
    used: dict[str, float]
    timestamp: int | None = None
    datetime: str | None = None


class PositionResponse(BaseModel):
    symbol: str | None = None
    side: str | None = None
    contracts: float | None = None
    entryPrice: float | None = None
    markPrice: float | None = None
    liquidationPrice: float | None = None
    margin: float | None = None
    leverage: float | None = None
    unrealizedPnl: float | None = None
    percentage: float | None = None
    collateral: float | None = None
    initialMargin: float | None = None
    maintenanceMargin: float | None = None


class PositionListResponse(BaseModel):
    positions: list[PositionResponse]


class SetLeverageRequest(BaseModel):
    symbol: str = Field(..., pattern=r"^[A-Z]+/[A-Z]+$", description="Symbol, e.g. BTC/USDT")
    leverage: int = Field(..., ge=1, le=125, description="Leverage 1x-125x")
    margin_mode: str = Field(default="cross", pattern=r"^(cross|isolated)$")


class SetLeverageResponse(BaseModel):
    symbol: str
    leverage: int
    margin_mode: str
    result: Any
