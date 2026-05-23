from __future__ import annotations

from pydantic import BaseModel, Field
from typing import Any


class PlaceOrderRequest(BaseModel):
    symbol: str = Field(..., pattern=r"^[A-Z]+/[A-Z]+$", description="Symbol, e.g. BTC/USDT")
    type: str = Field(
        default="market",
        pattern=r"^(market|limit|stopMarket|stopLimit|takeProfitMarket|takeProfitLimit|stop_loss_limit)$",
        description="Order type",
    )
    side: str = Field(..., pattern=r"^(buy|sell)$")
    amount: float = Field(..., gt=0, description="Amount in base currency")
    price: float | None = Field(default=None, gt=0, description="Required for limit orders")
    params: dict[str, Any] | None = Field(default=None, description="Extra CCXT params")
    stop_loss: dict[str, Any] | None = Field(
        default=None,
        description="Auto stop-loss config: { stopPrice: float, limitPrice?: float }",
    )
    take_profit: dict[str, Any] | None = Field(
        default=None,
        description="Auto take-profit config: { stopPrice: float, limitPrice?: float }",
    )


class OrderResponse(BaseModel):
    id: str | None = None
    clientOrderId: str | None = None
    symbol: str | None = None
    type: str | None = None
    side: str | None = None
    status: str | None = None
    price: float | None = None
    average: float | None = None
    amount: float | None = None
    filled: float | None = None
    remaining: float | None = None
    cost: float | None = None
    fee: dict[str, Any] | None = None
    fees: list[dict[str, Any]] | None = None
    timestamp: int | None = None
    datetime: str | None = None


class PlaceOrderResponse(BaseModel):
    orders: list[OrderResponse]
    exchange: str


class CancelOrderResponse(BaseModel):
    orderId: str
    symbol: str
    status: str
    result: OrderResponse | None = None


class CancelAllOrdersResponse(BaseModel):
    status: str
    exchange: str
    symbol: str | None = None
    result: Any = None
