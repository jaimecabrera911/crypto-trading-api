from __future__ import annotations

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Query
from app.services.ws_manager import WebSocketStreamManager
from loguru import logger

router = APIRouter()


@router.websocket("/tickers")
async def ticker_stream(
    ws: WebSocket,
    symbol: str | None = Query(default=None, description="Filter by symbol (e.g. BTC/USDT). Omit for all tickers."),
) -> None:
    await ws.accept()
    logger.info(f"WebSocket /tickers connected (symbol={symbol})")
    manager = WebSocketStreamManager.get_instance()
    try:
        await manager.stream_tickers(ws, symbol)
    except WebSocketDisconnect:
        logger.info("WebSocket /tickers disconnected")
    except Exception as e:
        logger.error(f"WebSocket /tickers error: {e}")
        try:
            await ws.close()
        except Exception:
            pass


@router.websocket("/orderbook")
async def orderbook_stream(
    ws: WebSocket,
    symbol: str = Query(..., description="Symbol e.g. BTC/USDT"),
    limit: int = Query(default=20, ge=1, le=100),
) -> None:
    await ws.accept()
    logger.info(f"WebSocket /orderbook connected (symbol={symbol}, limit={limit})")
    manager = WebSocketStreamManager.get_instance()
    try:
        await manager.stream_orderbook(ws, symbol, limit)
    except WebSocketDisconnect:
        logger.info("WebSocket /orderbook disconnected")
    except Exception as e:
        logger.error(f"WebSocket /orderbook error: {e}")
        try:
            await ws.close()
        except Exception:
            pass


@router.websocket("/user")
async def user_data_stream(ws: WebSocket) -> None:
    await ws.accept()
    logger.info("WebSocket /user connected")
    manager = WebSocketStreamManager.get_instance()
    try:
        await manager.stream_user_data(ws)
    except WebSocketDisconnect:
        logger.info("WebSocket /user disconnected")
    except Exception as e:
        logger.error(f"WebSocket /user error: {e}")
        try:
            await ws.close()
        except Exception:
            pass
