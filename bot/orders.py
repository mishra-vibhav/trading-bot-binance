from typing import Optional

from .client import BinanceClient
from .logging_config import setup_logger

logger = setup_logger("trading_bot.orders")


def place_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
) -> dict:
    """Place a MARKET order."""
    logger.info("Market order request: %s %s qty=%s", side, symbol, quantity)
    return client.place_order(
        symbol=symbol,
        side=side,
        order_type="MARKET",
        quantity=quantity,
    )


def place_limit_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    price: float,
    time_in_force: str = "GTC",
) -> dict:
    """Place a LIMIT order."""
    logger.info(
        "Limit order request: %s %s qty=%s @ price=%s TIF=%s",
        side, symbol, quantity, price, time_in_force,
    )
    return client.place_order(
        symbol=symbol,
        side=side,
        order_type="LIMIT",
        quantity=quantity,
        price=price,
        time_in_force=time_in_force,
    )


def place_stop_market_order(
    client: BinanceClient,
    symbol: str,
    side: str,
    quantity: float,
    stop_price: float,
) -> dict:
    """Place a STOP_MARKET order (bonus order type)."""
    logger.info(
        "Stop-market order request: %s %s qty=%s stopPrice=%s",
        side, symbol, quantity, stop_price,
    )
    return client.place_order(
        symbol=symbol,
        side=side,
        order_type="STOP_MARKET",
        quantity=quantity,
        stop_price=stop_price,
    )


def format_order_response(response: dict) -> str:
    """Return a human-readable summary of a Binance order response."""
    lines = [
        "",
        "╔══════════════════════════════════════════╗",
        "║           ORDER RESPONSE DETAILS         ║",
        "╠══════════════════════════════════════════╣",
        f"  Order ID      : {response.get('orderId', 'N/A')}",
        f"  Symbol        : {response.get('symbol', 'N/A')}",
        f"  Side          : {response.get('side', 'N/A')}",
        f"  Type          : {response.get('type', 'N/A')}",
        f"  Status        : {response.get('status', 'N/A')}",
        f"  Orig Qty      : {response.get('origQty', 'N/A')}",
        f"  Executed Qty  : {response.get('executedQty', 'N/A')}",
        f"  Avg Price     : {response.get('avgPrice', response.get('price', 'N/A'))}",
        f"  Time in Force : {response.get('timeInForce', 'N/A')}",
        f"  Client Order  : {response.get('clientOrderId', 'N/A')}",
        "╚══════════════════════════════════════════╝",
    ]
    return "\n".join(lines)
