from __future__ import annotations

import ccxt.async_support as ccxt
from app.core.config import settings, SUPPORTED_EXCHANGES, get_exchange_config
from app.core.exceptions import (
    ExchangeNotSupportedError,
    ExchangeConnectionError,
    ExchangeAuthenticationError,
    RateLimitExceededError,
    InsufficientFundsError,
    InvalidOrderError,
    TradingAPIException,
)
from loguru import logger
from typing import Any
import time
import asyncio


class ExchangeService:
    _instance: ExchangeService | None = None
    _exchange: ccxt.Exchange | None = None
    _active_exchange_name: str = "binance"

    def __new__(cls) -> ExchangeService:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    async def get_instance(cls) -> ExchangeService:
        if cls._instance is None:
            cls._instance = cls()
            await cls._instance._initialize()
        return cls._instance

    async def _initialize(self) -> None:
        exchange_name = settings.active_exchange.lower()
        await self._init_exchange(exchange_name)

    async def _init_exchange(self, exchange_name: str) -> None:
        if exchange_name not in SUPPORTED_EXCHANGES:
            raise ExchangeNotSupportedError(
                detail=f"Exchange '{exchange_name}' not supported. Supported: {SUPPORTED_EXCHANGES}"
            )

        if self._exchange is not None:
            try:
                await self._exchange.close()
            except Exception:
                pass

        exchange_class = getattr(ccxt, exchange_name)
        config = get_exchange_config(exchange_name)

        options: dict[str, Any] = {"defaultType": "spot"}
        if exchange_name in ("bybit", "okx", "kraken"):
            options["adjustForTimeDifference"] = True

        self._exchange = exchange_class({
            "apiKey": config["apiKey"],
            "secret": config["secret"],
            "enableRateLimit": True,
            "rateLimit": 1200,
            "options": options,
        })

        if exchange_name == "okx" and config.get("password"):
            self._exchange.password = config["password"]

        if config.get("testnet"):
            self._exchange.set_sandbox_mode(True)
            logger.info(f"[{exchange_name}] Sandbox/Testnet mode enabled")

        self._active_exchange_name = exchange_name

        await self._sync_time()

        logger.info(f"Exchange initialized: {exchange_name}")

    async def _sync_time(self) -> None:
        if self._exchange is None:
            return
        try:
            if self._exchange.has.get("fetchTime"):
                server_time = await self._exchange.fetch_time()
                local_time = int(time.time() * 1000)
                self._exchange.options["timeDifference"] = local_time - server_time
                logger.info(
                    f"[{self._active_exchange_name}] Time synced: "
                    f"local={local_time}, server={server_time}, "
                    f"diff={self._exchange.options['timeDifference']}ms"
                )
        except Exception as e:
            logger.warning(f"[{self._active_exchange_name}] Time sync failed: {e}")

    async def switch_exchange(self, exchange_name: str) -> dict[str, Any]:
        exchange_name = exchange_name.lower()
        await self._init_exchange(exchange_name)
        return {
            "active_exchange": self._active_exchange_name,
            "testnet": get_exchange_config(exchange_name).get("testnet", True),
        }

    @property
    def exchange(self) -> ccxt.Exchange:
        if self._exchange is None:
            raise ExchangeConnectionError("Exchange not initialized")
        return self._exchange

    @property
    def active_exchange_name(self) -> str:
        return self._active_exchange_name

    # ─── Market Data ───────────────────────────────────────────────────────

    async def check_status(self) -> dict[str, Any]:
        try:
            await self.exchange.fetch_time()
            return {
                "status": "connected",
                "exchange": self._active_exchange_name,
                "testnet": self.exchange.sandbox_mode_enabled if hasattr(self.exchange, 'sandbox_mode_enabled') else True,
                "timestamp": int(time.time() * 1000),
            }
        except ccxt.AuthenticationError as e:
            raise ExchangeAuthenticationError(detail=str(e))
        except ccxt.NetworkError as e:
            raise ExchangeConnectionError(detail=str(e))

    async def get_ticker(self, symbol: str) -> dict[str, Any]:
        self._validate_symbol(symbol)
        try:
            ticker = await self.exchange.fetch_ticker(symbol)
            return {
                "symbol": ticker["symbol"],
                "bid": ticker.get("bid"),
                "ask": ticker.get("ask"),
                "spread": round(ticker.get("ask", 0) - ticker.get("bid", 0), 8) if ticker.get("ask") and ticker.get("bid") else None,
                "last": ticker.get("last"),
                "high": ticker.get("high"),
                "low": ticker.get("low"),
                "baseVolume": ticker.get("baseVolume"),
                "quoteVolume": ticker.get("quoteVolume"),
                "percentage": ticker.get("percentage"),
                "timestamp": ticker.get("timestamp"),
                "datetime": ticker.get("datetime"),
            }
        except ccxt.BadSymbol as e:
            raise InvalidOrderError(detail=f"Invalid symbol: {symbol}")
        except ccxt.NetworkError as e:
            raise ExchangeConnectionError(detail=str(e))

    async def get_orderbook(self, symbol: str, limit: int = 20) -> dict[str, Any]:
        self._validate_symbol(symbol)
        limit = min(max(limit, 1), 100)
        try:
            ob = await self.exchange.fetch_order_book(symbol, limit)
            return {
                "symbol": symbol,
                "bids": ob["bids"][:limit],
                "asks": ob["asks"][:limit],
                "timestamp": ob.get("timestamp"),
                "datetime": ob.get("datetime"),
                "nonce": ob.get("nonce"),
            }
        except ccxt.NetworkError as e:
            raise ExchangeConnectionError(detail=str(e))

    async def get_candles(
        self, symbol: str, timeframe: str = "1h", limit: int = 100
    ) -> list[dict[str, Any]]:
        self._validate_symbol(symbol)
        self._validate_timeframe(timeframe)
        limit = min(max(limit, 1), 1000)
        try:
            ohlcv = await self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
            result: list[dict[str, Any]] = []
            for candle in ohlcv:
                result.append({
                    "timestamp": candle[0],
                    "datetime": self.exchange.iso8601(candle[0]),
                    "open": candle[1],
                    "high": candle[2],
                    "low": candle[3],
                    "close": candle[4],
                    "volume": candle[5],
                })
            return result
        except ccxt.BadSymbol as e:
            raise InvalidOrderError(detail=f"Invalid symbol: {symbol}")
        except ccxt.NetworkError as e:
            raise ExchangeConnectionError(detail=str(e))

    # ─── Account ───────────────────────────────────────────────────────────

    async def get_balance(self, account_type: str = "spot") -> dict[str, Any]:
        try:
            self.exchange.options["defaultType"] = account_type
            balance = await self.exchange.fetch_balance()
            return {
                "exchange": self._active_exchange_name,
                "account_type": account_type,
                "total": {k: v for k, v in balance["total"].items() if v and v > 0},
                "free": {k: v for k, v in balance["free"].items() if v and v > 0},
                "used": {k: v for k, v in balance["used"].items() if v and v > 0},
                "timestamp": balance.get("timestamp"),
                "datetime": balance.get("datetime"),
            }
        except ccxt.AuthenticationError as e:
            raise ExchangeAuthenticationError(detail=str(e))
        except ccxt.NetworkError as e:
            raise ExchangeConnectionError(detail=str(e))

    async def get_positions(self) -> list[dict[str, Any]]:
        try:
            self.exchange.options["defaultType"] = "future"
            positions = await self.exchange.fetch_positions()
            result: list[dict[str, Any]] = []
            for pos in positions:
                if pos.get("contracts", 0) > 0:
                    result.append({
                        "symbol": pos.get("symbol"),
                        "side": "long" if pos.get("side") == "long" or pos.get("contracts", 0) > 0 else "short",
                        "contracts": pos.get("contracts"),
                        "entryPrice": pos.get("entryPrice"),
                        "markPrice": pos.get("markPrice"),
                        "liquidationPrice": pos.get("liquidationPrice"),
                        "margin": pos.get("margin"),
                        "leverage": pos.get("leverage"),
                        "unrealizedPnl": pos.get("unrealizedPnl"),
                        "percentage": pos.get("percentage"),
                        "collateral": pos.get("collateral"),
                        "initialMargin": pos.get("initialMargin"),
                        "maintenanceMargin": pos.get("maintenanceMargin"),
                    })
            return result
        except ccxt.AuthenticationError as e:
            raise ExchangeAuthenticationError(detail=str(e))
        except ccxt.NetworkError as e:
            raise ExchangeConnectionError(detail=str(e))
        finally:
            self.exchange.options["defaultType"] = "spot"

    async def set_leverage(
        self, symbol: str, leverage: int, margin_mode: str = "cross"
    ) -> dict[str, Any]:
        self._validate_symbol(symbol)
        if leverage < 1 or leverage > 125:
            raise InvalidOrderError(detail="Leverage must be between 1 and 125")
        if margin_mode not in ("cross", "isolated"):
            raise InvalidOrderError(detail="margin_mode must be 'cross' or 'isolated'")
        try:
            result = await self.exchange.set_leverage(leverage, symbol)
            return {
                "symbol": symbol,
                "leverage": leverage,
                "margin_mode": margin_mode,
                "result": result,
            }
        except ccxt.BadSymbol as e:
            raise InvalidOrderError(detail=f"Invalid symbol: {symbol}")
        except ccxt.NetworkError as e:
            raise ExchangeConnectionError(detail=str(e))

    # ─── Orders ────────────────────────────────────────────────────────────

    async def create_order(
        self,
        symbol: str,
        order_type: str,
        side: str,
        amount: float,
        price: float | None = None,
        params: dict[str, Any] | None = None,
        stop_loss: dict[str, Any] | None = None,
        take_profit: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        self._validate_symbol(symbol)
        self._validate_order_type(order_type)
        self._validate_side(side)

        if amount <= 0:
            raise InvalidOrderError(detail="Amount must be positive")

        if order_type in ("limit", "stopLimit", "stop_loss_limit") and price is None:
            raise InvalidOrderError(detail=f"Price is required for {order_type} orders")

        params = params or {}

        try:
            order = await self.exchange.create_order(
                symbol=symbol,
                type=order_type,
                side=side,
                amount=amount,
                price=price,
                params=params,
            )

            created_orders: list[dict[str, Any]] = [self._normalize_order(order)]

            if stop_loss:
                sl_order = await self._create_stop_loss(symbol, side, amount, stop_loss)
                created_orders.append(sl_order)

            if take_profit:
                tp_order = await self._create_take_profit(symbol, side, amount, take_profit)
                created_orders.append(tp_order)

            return {
                "orders": created_orders,
                "exchange": self._active_exchange_name,
            }
        except ccxt.InsufficientFunds as e:
            raise InsufficientFundsError(detail=str(e))
        except ccxt.InvalidOrder as e:
            raise InvalidOrderError(detail=str(e))
        except ccxt.AuthenticationError as e:
            raise ExchangeAuthenticationError(detail=str(e))
        except ccxt.RateLimitExceeded as e:
            raise RateLimitExceededError(detail=str(e))
        except ccxt.NetworkError as e:
            raise ExchangeConnectionError(detail=str(e))

    async def _create_stop_loss(
        self, symbol: str, side: str, amount: float, sl_config: dict[str, Any]
    ) -> dict[str, Any]:
        stop_price = sl_config.get("stopPrice")
        if not stop_price:
            raise InvalidOrderError(detail="stopPrice is required for stop loss")

        sl_side = "sell" if side == "buy" else "buy"
        params = {"stopPrice": stop_price, "reduceOnly": True}
        order = await self.exchange.create_order(
            symbol=symbol,
            type="stopMarket" if not sl_config.get("limitPrice") else "stopLimit",
            side=sl_side,
            amount=amount,
            price=sl_config.get("limitPrice"),
            params=params,
        )
        return self._normalize_order(order)

    async def _create_take_profit(
        self, symbol: str, side: str, amount: float, tp_config: dict[str, Any]
    ) -> dict[str, Any]:
        stop_price = tp_config.get("stopPrice")
        if not stop_price:
            raise InvalidOrderError(detail="stopPrice is required for take profit")

        tp_side = "sell" if side == "buy" else "buy"
        params = {"stopPrice": stop_price, "reduceOnly": True}
        order = await self.exchange.create_order(
            symbol=symbol,
            type="takeProfitMarket" if not tp_config.get("limitPrice") else "takeProfitLimit",
            side=tp_side,
            amount=amount,
            price=tp_config.get("limitPrice"),
            params=params,
        )
        return self._normalize_order(order)

    async def cancel_order(self, order_id: str, symbol: str) -> dict[str, Any]:
        self._validate_symbol(symbol)
        try:
            result = await self.exchange.cancel_order(order_id, symbol)
            return {
                "orderId": order_id,
                "symbol": symbol,
                "status": "cancelled",
                "result": self._normalize_order(result) if result else None,
            }
        except ccxt.OrderNotFound as e:
            raise InvalidOrderError(detail=f"Order {order_id} not found")
        except ccxt.NetworkError as e:
            raise ExchangeConnectionError(detail=str(e))

    async def cancel_all_orders(self, symbol: str | None = None) -> dict[str, Any]:
        try:
            if symbol:
                result = await self.exchange.cancel_all_orders(symbol)
            else:
                result = await self.exchange.cancel_all_orders()
            return {
                "status": "all_orders_cancelled",
                "exchange": self._active_exchange_name,
                "symbol": symbol,
                "result": result,
            }
        except ccxt.NetworkError as e:
            raise ExchangeConnectionError(detail=str(e))

    # ─── Private ───────────────────────────────────────────────────────────

    def _normalize_order(self, order: dict[str, Any]) -> dict[str, Any]:
        return {
            "id": order.get("id"),
            "clientOrderId": order.get("clientOrderId"),
            "symbol": order.get("symbol"),
            "type": order.get("type"),
            "side": order.get("side"),
            "status": order.get("status"),
            "price": order.get("price"),
            "average": order.get("average"),
            "amount": order.get("amount"),
            "filled": order.get("filled"),
            "remaining": order.get("remaining"),
            "cost": order.get("cost"),
            "fee": order.get("fee"),
            "fees": order.get("fees"),
            "timestamp": order.get("timestamp"),
            "datetime": order.get("datetime"),
        }

    def _validate_symbol(self, symbol: str) -> None:
        if not symbol or "/" not in symbol:
            raise InvalidOrderError(
                detail=f"Invalid symbol format '{symbol}'. Use format like BTC/USDT"
            )

    def _validate_order_type(self, order_type: str) -> None:
        valid_types = {"market", "limit", "stopMarket", "stopLimit", "takeProfitMarket", "takeProfitLimit", "stop_loss_limit"}
        if order_type not in valid_types:
            raise InvalidOrderError(detail=f"Invalid order type '{order_type}'. Valid: {valid_types}")

    def _validate_side(self, side: str) -> None:
        if side not in ("buy", "sell"):
            raise InvalidOrderError(detail=f"Invalid side '{side}'. Must be 'buy' or 'sell'")

    def _validate_timeframe(self, timeframe: str) -> None:
        valid_timeframes = {"1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d", "3d", "1w", "1M"}
        if timeframe not in valid_timeframes:
            raise InvalidOrderError(
                detail=f"Invalid timeframe '{timeframe}'. Valid: {valid_timeframes}"
            )

    async def close(self) -> None:
        if self._exchange is not None:
            try:
                await self._exchange.close()
            except Exception:
                pass
            self._exchange = None
            logger.info("Exchange connection closed")
