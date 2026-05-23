from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from app.services.exchange_service import ExchangeService
from app.core.dependencies import get_exchange_service
from app.schemas.account import (
    BalanceResponse,
    PositionResponse,
    PositionListResponse,
    SetLeverageRequest,
    SetLeverageResponse,
)

router = APIRouter(prefix="/account", tags=["Account"])


@router.get("/balance", response_model=BalanceResponse)
async def get_balance(
    type: str = Query(default="spot", pattern=r"^(spot|future)$", alias="type"),
    service: ExchangeService = Depends(get_exchange_service),
) -> BalanceResponse:
    result = await service.get_balance(type)
    return BalanceResponse(**result)


@router.get("/positions", response_model=list[PositionResponse])
async def get_positions(
    service: ExchangeService = Depends(get_exchange_service),
) -> list[PositionResponse]:
    result = await service.get_positions()
    return [PositionResponse(**p) for p in result]


@router.post("/leverage", response_model=SetLeverageResponse)
async def set_leverage(
    request: SetLeverageRequest,
    service: ExchangeService = Depends(get_exchange_service),
) -> SetLeverageResponse:
    result = await service.set_leverage(
        symbol=request.symbol,
        leverage=request.leverage,
        margin_mode=request.margin_mode,
    )
    return SetLeverageResponse(**result)
