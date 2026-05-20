#!/usr/bin/env python3
"""
trading_bot CLI — place orders on Binance Futures Testnet.

Usage examples:
  # Market BUY
  python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

  # Limit SELL
  python -m bot.cli --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

  # Stop-Market BUY (bonus)
  python -m bot.cli --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 60000

  # Override API credentials inline (optional; env vars preferred)
  python -m bot.cli --api-key KEY --api-secret SECRET --symbol ETHUSDT --side BUY --type MARKET --quantity 0.01
"""

import argparse
import os
import sys

from .client import BinanceAPIError, BinanceClient
from .logging_config import setup_logger
from .orders import (
    format_order_response,
    place_limit_order,
    place_market_order,
    place_stop_market_order,
)
from .validators import (
    ValidationError,
    validate_order_type,
    validate_price,
    validate_quantity,
    validate_side,
    validate_symbol,
)

logger = setup_logger("trading_bot.cli")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


def _print_request_summary(
    symbol: str,
    side: str,
    order_type: str,
    quantity: float,
    price: float | None,
    stop_price: float | None,
) -> None:
    print("\n┌─── ORDER REQUEST SUMMARY ───────────────────┐")
    print(f"│  Symbol     : {symbol}")
    print(f"│  Side       : {side}")
    print(f"│  Type       : {order_type}")
    print(f"│  Quantity   : {quantity}")
    if price is not None:
        print(f"│  Price      : {price}")
    if stop_price is not None:
        print(f"│  Stop Price : {stop_price}")
    print("└──────────────────────────────────────────────┘\n")


# ---------------------------------------------------------------------------
# Argument parsing
# ---------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="trading_bot",
        description="Place orders on Binance Futures Testnet (USDT-M).",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )

    # Credentials (env vars preferred, but CLI flags override)
    creds = parser.add_argument_group("API credentials (or set env vars)")
    creds.add_argument(
        "--api-key",
        default=_env("BINANCE_API_KEY"),
        metavar="KEY",
        help="Binance Testnet API key [env: BINANCE_API_KEY]",
    )
    creds.add_argument(
        "--api-secret",
        default=_env("BINANCE_API_SECRET"),
        metavar="SECRET",
        help="Binance Testnet API secret [env: BINANCE_API_SECRET]",
    )

    # Order parameters
    order = parser.add_argument_group("Order parameters")
    order.add_argument("--symbol", required=True, help="Trading pair, e.g. BTCUSDT")
    order.add_argument("--side", required=True, help="BUY or SELL")
    order.add_argument(
        "--type", dest="order_type", required=True,
        help="MARKET | LIMIT | STOP_MARKET",
    )
    order.add_argument("--quantity", required=True, help="Contract quantity (float)")
    order.add_argument("--price", default=None, help="Limit price (required for LIMIT)")
    order.add_argument(
        "--stop-price", dest="stop_price", default=None,
        help="Stop trigger price (required for STOP_MARKET)",
    )
    order.add_argument(
        "--tif", default="GTC",
        choices=["GTC", "IOC", "FOK"],
        help="Time-in-force for LIMIT orders (default: GTC)",
    )
    return parser


# ---------------------------------------------------------------------------
# Main entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    # ── Validate credentials ────────────────────────────────────────────────
    if not args.api_key or not args.api_secret:
        parser.error(
            "API credentials are required.\n"
            "Set BINANCE_API_KEY and BINANCE_API_SECRET environment variables,\n"
            "or pass --api-key and --api-secret."
        )

    # ── Validate order fields ────────────────────────────────────────────────
    try:
        symbol = validate_symbol(args.symbol)
        side = validate_side(args.side)
        order_type = validate_order_type(args.order_type)
        quantity = validate_quantity(args.quantity)
        price = validate_price(args.price, order_type)

        stop_price: float | None = None
        if order_type == "STOP_MARKET":
            if args.stop_price is None:
                raise ValidationError("--stop-price is required for STOP_MARKET orders.")
            stop_price = float(args.stop_price)
            if stop_price <= 0:
                raise ValidationError("--stop-price must be greater than 0.")

    except ValidationError as exc:
        print(f"\n✗ Validation error: {exc}\n", file=sys.stderr)
        logger.warning("Validation error: %s", exc)
        sys.exit(2)

    # ── Print request summary ────────────────────────────────────────────────
    _print_request_summary(symbol, side, order_type, quantity, price, stop_price)
    logger.info(
        "CLI invocation → symbol=%s side=%s type=%s qty=%s price=%s stop_price=%s",
        symbol, side, order_type, quantity, price, stop_price,
    )

    # ── Initialise client ────────────────────────────────────────────────────
    try:
        client = BinanceClient(api_key=args.api_key, api_secret=args.api_secret)
    except ValueError as exc:
        print(f"\n✗ Client error: {exc}\n", file=sys.stderr)
        sys.exit(1)

    # ── Place order ──────────────────────────────────────────────────────────
    try:
        if order_type == "MARKET":
            response = place_market_order(client, symbol, side, quantity)
        elif order_type == "LIMIT":
            response = place_limit_order(client, symbol, side, quantity, price, args.tif)
        elif order_type == "STOP_MARKET":
            response = place_stop_market_order(client, symbol, side, quantity, stop_price)
        else:
            # Should never reach here after validate_order_type
            raise ValueError(f"Unhandled order type: {order_type}")

    except (BinanceAPIError, ConnectionError, TimeoutError) as exc:
        print(f"\n✗ Order failed: {exc}\n", file=sys.stderr)
        logger.error("Order failed: %s", exc)
        sys.exit(1)
    except Exception as exc:
        print(f"\n✗ Unexpected error: {exc}\n", file=sys.stderr)
        logger.exception("Unexpected error during order placement.")
        sys.exit(1)

    # ── Print response ───────────────────────────────────────────────────────
    print(format_order_response(response))
    print("\n✓ Order placed successfully!\n")
    logger.info("Order completed → orderId=%s", response.get("orderId"))


if __name__ == "__main__":
    main()
