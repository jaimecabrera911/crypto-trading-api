from __future__ import annotations

from sqlalchemy import (
    Column,
    Integer,
    String,
    Float,
    BigInteger,
    DateTime,
    Enum,
    Text,
    JSON,
    func,
)
from app.database.session import Base
import enum


class OrderStatus(str, enum.Enum):
    OPEN = "open"
    CLOSED = "closed"
    CANCELED = "canceled"
    EXPIRED = "expired"
    REJECTED = "rejected"


class OrderSide(str, enum.Enum):
    BUY = "buy"
    SELL = "sell"


class OrderType(str, enum.Enum):
    MARKET = "market"
    LIMIT = "limit"
    STOP_MARKET = "stopMarket"
    STOP_LIMIT = "stopLimit"
    TAKE_PROFIT_MARKET = "takeProfitMarket"
    TAKE_PROFIT_LIMIT = "takeProfitLimit"


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    exchange = Column(String(50), nullable=False, index=True)
    order_id = Column(String(100), nullable=False, index=True)
    client_order_id = Column(String(100), nullable=True)
    symbol = Column(String(20), nullable=False, index=True)
    side = Column(Enum(OrderSide), nullable=False)
    type = Column(Enum(OrderType), nullable=False)
    status = Column(Enum(OrderStatus), nullable=False, default=OrderStatus.OPEN, index=True)
    price = Column(Float, nullable=True)
    average = Column(Float, nullable=True)
    stop_price = Column(Float, nullable=True)
    amount = Column(Float, nullable=False)
    filled = Column(Float, nullable=False, default=0.0)
    remaining = Column(Float, nullable=False, default=0.0)
    cost = Column(Float, nullable=True)
    fee_currency = Column(String(20), nullable=True)
    fee_cost = Column(Float, nullable=True)
    raw_response = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)


class Trade(Base):
    __tablename__ = "trades"

    id = Column(Integer, primary_key=True, autoincrement=True)
    exchange = Column(String(50), nullable=False, index=True)
    trade_id = Column(String(100), nullable=True, index=True)
    order_id = Column(String(100), nullable=False, index=True)
    symbol = Column(String(20), nullable=False, index=True)
    side = Column(Enum(OrderSide), nullable=False)
    price = Column(Float, nullable=False)
    amount = Column(Float, nullable=False)
    cost = Column(Float, nullable=True)
    fee_currency = Column(String(20), nullable=True)
    fee_cost = Column(Float, nullable=True)
    timestamp = Column(BigInteger, nullable=True)
    datetime = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), nullable=False)


class BalanceSnapshot(Base):
    __tablename__ = "balance_snapshots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    exchange = Column(String(50), nullable=False, index=True)
    account_type = Column(String(20), nullable=False, default="spot")
    asset = Column(String(20), nullable=False)
    free = Column(Float, nullable=False, default=0.0)
    used = Column(Float, nullable=False, default=0.0)
    total = Column(Float, nullable=False, default=0.0)
    snapshot_time = Column(DateTime(timezone=True), server_default=func.now(), nullable=False, index=True)

    def __repr__(self) -> str:
        return f"<BalanceSnapshot({self.exchange}, {self.asset}, {self.total})>"
