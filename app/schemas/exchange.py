from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Any


class StatusResponse(BaseModel):
    status: str
    exchange: str
    testnet: bool
    timestamp: int


class SwitchExchangeRequest(BaseModel):
    exchange: str = Field(
        ...,
        min_length=2,
        max_length=20,
        pattern=r"^[a-z]+$",
        description="Exchange name: binance, bybit, okx, kraken",
    )


class SwitchExchangeResponse(BaseModel):
    active_exchange: str
    testnet: bool


class ErrorResponse(BaseModel):
    error: bool = True
    error_code: str
    detail: str
