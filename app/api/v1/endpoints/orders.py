from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Path
from app.services.exchange_service import ExchangeService
from app.core.dependencies import get_exchange_service
from app.schemas.orders import (
    PlaceOrderRequest,
    PlaceOrderResponse,
    OrderResponse,
    CancelOrderResponse,
    CancelAllOrdersResponse,
)

router = APIRouter(prefix="/orders", tags=["Orders"])


@router.post("/", response_model=PlaceOrderResponse)
async def create_order(
    request: PlaceOrderRequest,
    service: ExchangeService = Depends(get_exchange_service),
) -> PlaceOrderResponse:
    result = await service.create_order(
        symbol=request.symbol,
        order_type=request.type,
        side=request.side,
        amount=request.amount,
        price=request.price,
        params=request.params,
        stop_loss=request.stop_loss,
        take_profit=request.take_profit,
    )
    return PlaceOrderResponse(**result)


@router.delete("/{order_id}", response_model=CancelOrderResponse)
async def cancel_order(
    order_id: str = Path(..., description="Order ID from exchange"),
    symbol: str = Query(..., pattern=r"^[A-Z]+/[A-Z]+$", description="e.g. BTC/USDT"),
    service: ExchangeService = Depends(get_exchange_service),
) -> CancelOrderResponse:
    result = await service.cancel_order(order_id, symbol)
    return CancelOrderResponse(**result)


@router.delete("/cancel-all", response_model=CancelAllOrdersResponse)
async def cancel_all_orders(
    symbol: str | None = Query(default=None, pattern=r"^[A-Z]+/[A-Z]+$", description="Optional symbol filter"),
    service: ExchangeService = Depends(get_exchange_service),
) -> CancelAllOrdersResponse:
    result = await service.cancel_all_orders(symbol)
    return CancelAllOrdersResponse(**result)
