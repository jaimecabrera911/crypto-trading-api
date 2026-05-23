from __future__ import annotations

from fastapi import APIRouter, Depends
from app.services.exchange_service import ExchangeService
from app.core.dependencies import get_exchange_service
from app.schemas.exchange import (
    StatusResponse,
    SwitchExchangeRequest,
    SwitchExchangeResponse,
)

router = APIRouter(prefix="/exchange", tags=["Exchange"])


@router.get("/status", response_model=StatusResponse)
async def get_status(
    service: ExchangeService = Depends(get_exchange_service),
) -> StatusResponse:
    result = await service.check_status()
    return StatusResponse(**result)


@router.post("/switch", response_model=SwitchExchangeResponse)
async def switch_exchange(
    request: SwitchExchangeRequest,
    service: ExchangeService = Depends(get_exchange_service),
) -> SwitchExchangeResponse:
    result = await service.switch_exchange(request.exchange)
    return SwitchExchangeResponse(**result)
