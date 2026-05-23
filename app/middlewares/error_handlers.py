from __future__ import annotations

import ccxt
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from loguru import logger

from app.core.exceptions import (
    TradingAPIException,
    ExchangeConnectionError,
    ExchangeAuthenticationError,
    RateLimitExceededError,
    InsufficientFundsError,
    InvalidOrderError,
)


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(TradingAPIException)
    async def trading_api_exception_handler(
        request: Request, exc: TradingAPIException
    ) -> JSONResponse:
        logger.warning(
            f"TradingAPIException [{exc.error_code}]: {exc.detail} | "
            f"path={request.url.path} method={request.method}"
        )
        return JSONResponse(
            status_code=exc.status_code,
            content=exc.to_dict(),
        )

    @app.exception_handler(ccxt.RateLimitExceeded)
    async def ccxt_rate_limit_handler(
        request: Request, exc: ccxt.RateLimitExceeded
    ) -> JSONResponse:
        logger.warning(f"CCXT RateLimitExceeded: {exc}")
        err = RateLimitExceededError(detail=str(exc))
        return JSONResponse(status_code=429, content=err.to_dict())

    @app.exception_handler(ccxt.AuthenticationError)
    async def ccxt_auth_error_handler(
        request: Request, exc: ccxt.AuthenticationError
    ) -> JSONResponse:
        logger.error(f"CCXT AuthenticationError: {exc}")
        err = ExchangeAuthenticationError(detail=str(exc))
        return JSONResponse(status_code=401, content=err.to_dict())

    @app.exception_handler(ccxt.NetworkError)
    async def ccxt_network_error_handler(
        request: Request, exc: ccxt.NetworkError
    ) -> JSONResponse:
        logger.error(f"CCXT NetworkError: {exc}")
        err = ExchangeConnectionError(detail=str(exc))
        return JSONResponse(status_code=502, content=err.to_dict())

    @app.exception_handler(ccxt.InsufficientFunds)
    async def ccxt_insufficient_funds_handler(
        request: Request, exc: ccxt.InsufficientFunds
    ) -> JSONResponse:
        logger.warning(f"CCXT InsufficientFunds: {exc}")
        err = InsufficientFundsError(detail=str(exc))
        return JSONResponse(status_code=400, content=err.to_dict())

    @app.exception_handler(ccxt.InvalidOrder)
    async def ccxt_invalid_order_handler(
        request: Request, exc: ccxt.InvalidOrder
    ) -> JSONResponse:
        logger.warning(f"CCXT InvalidOrder: {exc}")
        err = InvalidOrderError(detail=str(exc))
        return JSONResponse(status_code=400, content=err.to_dict())

    @app.exception_handler(ccxt.BadSymbol)
    async def ccxt_bad_symbol_handler(
        request: Request, exc: ccxt.BadSymbol
    ) -> JSONResponse:
        logger.warning(f"CCXT BadSymbol: {exc}")
        err = InvalidOrderError(detail=str(exc))
        return JSONResponse(status_code=400, content=err.to_dict())

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        logger.error(f"Unhandled exception: {exc} | path={request.url.path}")
        return JSONResponse(
            status_code=500,
            content={
                "error": True,
                "error_code": "INTERNAL_ERROR",
                "detail": "An unexpected error occurred",
            },
        )
