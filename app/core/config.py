from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field, SecretStr
from typing import Literal
from pathlib import Path


class ExchangeCredentials(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    binance_api_key: str = Field(default="", alias="BINANCE_API_KEY")
    binance_secret_key: SecretStr = Field(default="", alias="BINANCE_SECRET_KEY")
    binance_testnet: bool = Field(default=True, alias="BINANCE_TESTNET")

    bybit_api_key: str = Field(default="", alias="BYBIT_API_KEY")
    bybit_secret_key: SecretStr = Field(default="", alias="BYBIT_SECRET_KEY")
    bybit_testnet: bool = Field(default=True, alias="BYBIT_TESTNET")

    okx_api_key: str = Field(default="", alias="OKX_API_KEY")
    okx_secret_key: SecretStr = Field(default="", alias="OKX_SECRET_KEY")
    okx_passphrase: str = Field(default="", alias="OKX_PASSPHRASE")
    okx_testnet: bool = Field(default=True, alias="OKX_TESTNET")

    kraken_api_key: str = Field(default="", alias="KRAKEN_API_KEY")
    kraken_secret_key: SecretStr = Field(default="", alias="KRAKEN_SECRET_KEY")
    kraken_testnet: bool = Field(default=True, alias="KRAKEN_TESTNET")

    active_exchange: str = Field(default="binance", alias="ACTIVE_EXCHANGE")
    api_host: str = Field(default="0.0.0.0", alias="API_HOST")
    api_port: int = Field(default=8000, alias="API_PORT")
    api_debug: bool = Field(default=False, alias="API_DEBUG")
    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    database_url: str = Field(
        default="sqlite+aiosqlite:///./crypto_trading.db",
        alias="DATABASE_URL",
    )
    max_requests_per_second: int = Field(default=10, alias="MAX_REQUESTS_PER_SECOND")


settings = ExchangeCredentials()


SUPPORTED_EXCHANGES: list[str] = [
    "binance",
    "bybit",
    "okx",
    "kraken",
]

def get_exchange_config(exchange_name: str) -> dict:
    prefix = exchange_name.upper()
    cfg = {
        "apiKey": getattr(settings, f"{prefix.lower()}_api_key", ""),
        "secret": (
            getattr(settings, f"{prefix.lower()}_secret_key", SecretStr("")).get_secret_value()
            if hasattr(settings, f"{prefix.lower()}_secret_key")
            else ""
        ),
        "testnet": getattr(settings, f"{prefix.lower()}_testnet", True),
    }
    if exchange_name == "okx":
        cfg["password"] = settings.okx_passphrase
    return cfg
