from __future__ import annotations

from typing import Any


class TradingAPIException(Exception):
    status_code: int = 500
    detail: str = "Internal server error"
    error_code: str = "INTERNAL_ERROR"

    def __init__(
        self,
        detail: str | None = None,
        status_code: int | None = None,
        error_code: str | None = None,
        extra: dict[str, Any] | None = None,
    ) -> None:
        self.detail = detail or self.detail
        self.status_code = status_code or self.status_code
        self.error_code = error_code or self.error_code
        self.extra = extra or {}

    def to_dict(self) -> dict[str, Any]:
        return {
            "error": True,
            "error_code": self.error_code,
            "detail": self.detail,
            **self.extra,
        }


class ExchangeConnectionError(TradingAPIException):
    status_code = 502
    detail = "Could not connect to exchange"
    error_code = "EXCHANGE_CONNECTION_ERROR"


class ExchangeAuthenticationError(TradingAPIException):
    status_code = 401
    detail = "Authentication failed with the exchange"
    error_code = "EXCHANGE_AUTH_ERROR"


class RateLimitExceededError(TradingAPIException):
    status_code = 429
    detail = "Rate limit exceeded. Please retry later."
    error_code = "RATE_LIMIT_EXCEEDED"


class InsufficientFundsError(TradingAPIException):
    status_code = 400
    detail = "Insufficient funds for this order"
    error_code = "INSUFFICIENT_FUNDS"


class InvalidOrderError(TradingAPIException):
    status_code = 400
    detail = "Invalid order parameters"
    error_code = "INVALID_ORDER"


class BadRequestError(TradingAPIException):
    status_code = 400
    detail = "Bad request"
    error_code = "BAD_REQUEST"


class ExchangeNotSupportedError(TradingAPIException):
    status_code = 400
    detail = "Exchange not supported"
    error_code = "EXCHANGE_NOT_SUPPORTED"
