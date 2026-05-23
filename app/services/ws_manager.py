from __future__ import annotations

import ccxt.pro as ccxt_pro
from app.core.config import settings, get_exchange_config
from app.core.exceptions import ExchangeNotSupportedError
from loguru import logger
from typing import Any
import asyncio
from fastapi import WebSocket
import json


class WebSocketStreamManager:
    _instance: WebSocketStreamManager | None = None
    _connections: dict[str, set[WebSocket]] = {}

    def __new__(cls) -> WebSocketStreamManager:
        if cls._instance is None:
            cls._instance = super().__new__(cls)
        return cls._instance

    @classmethod
    def get_instance(cls) -> WebSocketStreamManager:
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    async def register(self, channel: str, ws: WebSocket) -> None:
        if channel not in self._connections:
            self._connections[channel] = set()
        self._connections[channel].add(ws)
        logger.info(f"WebSocket connected to channel '{channel}' (total: {len(self._connections[channel])})")

    async def unregister(self, channel: str, ws: WebSocket) -> None:
        if channel in self._connections:
            self._connections[channel].discard(ws)
            if not self._connections[channel]:
                del self._connections[channel]
        logger.info(f"WebSocket disconnected from channel '{channel}'")

    async def broadcast(self, channel: str, data: dict[str, Any]) -> None:
        if channel not in self._connections:
            return
        dead: set[WebSocket] = set()
        for ws in self._connections[channel]:
            try:
                await ws.send_json(data)
            except Exception:
                dead.add(ws)
        for ws in dead:
            await self.unregister(channel, ws)

    async def stream_tickers(self, ws: WebSocket, symbol: str | None = None) -> None:
        exchange_name = settings.active_exchange.lower()
        exchange_class = getattr(ccxt_pro, exchange_name)
        config = get_exchange_config(exchange_name)

        exchange: ccxt_pro.Exchange = exchange_class({
            "apiKey": config["apiKey"],
            "secret": config["secret"],
            "enableRateLimit": True,
        })

        if config.get("testnet"):
            exchange.set_sandbox_mode(True)

        channel = f"ticker:{symbol or 'all'}"

        try:
            await self.register(channel, ws)
            if symbol:
                while True:
                    ticker = await exchange.watch_ticker(symbol)
                    await ws.send_json({
                        "channel": "ticker",
                        "symbol": ticker.get("symbol"),
                        "data": {
                            "bid": ticker.get("bid"),
                            "ask": ticker.get("ask"),
                            "last": ticker.get("last"),
                            "high": ticker.get("high"),
                            "low": ticker.get("low"),
                            "baseVolume": ticker.get("baseVolume"),
                            "quoteVolume": ticker.get("quoteVolume"),
                            "percentage": ticker.get("percentage"),
                            "timestamp": ticker.get("timestamp"),
                        },
                    })
            else:
                while True:
                    tickers = await exchange.watch_tickers()
                    for sym, ticker in tickers.items():
                        await ws.send_json({
                            "channel": "ticker",
                            "symbol": sym,
                            "data": {
                                "bid": ticker.get("bid"),
                                "ask": ticker.get("ask"),
                                "last": ticker.get("last"),
                                "high": ticker.get("high"),
                                "low": ticker.get("low"),
                                "baseVolume": ticker.get("baseVolume"),
                                "quoteVolume": ticker.get("quoteVolume"),
                                "percentage": ticker.get("percentage"),
                                "timestamp": ticker.get("timestamp"),
                            },
                        })
        except Exception as e:
            logger.error(f"Ticker stream error: {e}")
        finally:
            await self.unregister(channel, ws)
            await exchange.close()

    async def stream_orderbook(self, ws: WebSocket, symbol: str, limit: int = 20) -> None:
        exchange_name = settings.active_exchange.lower()
        exchange_class = getattr(ccxt_pro, exchange_name)
        config = get_exchange_config(exchange_name)

        exchange: ccxt_pro.Exchange = exchange_class({
            "apiKey": config["apiKey"],
            "secret": config["secret"],
            "enableRateLimit": True,
        })

        if config.get("testnet"):
            exchange.set_sandbox_mode(True)

        channel = f"orderbook:{symbol}"

        try:
            await self.register(channel, ws)
            while True:
                ob = await exchange.watch_order_book(symbol, limit)
                await ws.send_json({
                    "channel": "orderbook",
                    "symbol": symbol,
                    "data": {
                        "bids": ob["bids"][:limit],
                        "asks": ob["asks"][:limit],
                        "timestamp": ob.get("timestamp"),
                        "datetime": ob.get("datetime"),
                        "nonce": ob.get("nonce"),
                    },
                })
        except Exception as e:
            logger.error(f"OrderBook stream error: {e}")
        finally:
            await self.unregister(channel, ws)
            await exchange.close()

    async def stream_user_data(self, ws: WebSocket) -> None:
        exchange_name = settings.active_exchange.lower()
        exchange_class = getattr(ccxt_pro, exchange_name)
        config = get_exchange_config(exchange_name)

        exchange: ccxt_pro.Exchange = exchange_class({
            "apiKey": config["apiKey"],
            "secret": config["secret"],
            "enableRateLimit": True,
        })

        if config.get("testnet"):
            exchange.set_sandbox_mode(True)

        channel = "user:orders"

        try:
            await self.register(channel, ws)

            async def stream_orders():
                while True:
                    orders = await exchange.watch_orders()
                    for order in orders:
                        await ws.send_json({
                            "channel": "order_update",
                            "data": {
                                "id": order.get("id"),
                                "symbol": order.get("symbol"),
                                "type": order.get("type"),
                                "side": order.get("side"),
                                "status": order.get("status"),
                                "price": order.get("price"),
                                "amount": order.get("amount"),
                                "filled": order.get("filled"),
                                "remaining": order.get("remaining"),
                                "cost": order.get("cost"),
                                "fee": order.get("fee"),
                                "timestamp": order.get("timestamp"),
                                "datetime": order.get("datetime"),
                            },
                        })

            async def stream_balance():
                while True:
                    balance = await exchange.watch_balance()
                    non_zero = {
                        k: v for k, v in balance["total"].items()
                        if v and v > 0
                    }
                    if non_zero:
                        await ws.send_json({
                            "channel": "balance_update",
                            "data": {
                                "total": non_zero,
                                "free": {k: v for k, v in balance["free"].items() if v and v > 0},
                                "used": {k: v for k, v in balance["used"].items() if v and v > 0},
                                "timestamp": balance.get("timestamp"),
                            },
                        })

            await asyncio.gather(stream_orders(), stream_balance())
        except Exception as e:
            logger.error(f"User data stream error: {e}")
        finally:
            await self.unregister(channel, ws)
            await exchange.close()
