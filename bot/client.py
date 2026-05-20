import hashlib
import hmac
import time
from typing import Any, Dict, Optional
from urllib.parse import urlencode

import requests

from .logging_config import setup_logger

logger = setup_logger("trading_bot.client")

BASE_URL = "https://demo-fapi.binance.com"
RECV_WINDOW = 5000  # ms


class BinanceAPIError(Exception):
    """Wraps error responses returned by the Binance API."""

    def __init__(self, status_code: int, code: int, msg: str):
        self.status_code = status_code
        self.code = code
        self.msg = msg
        super().__init__(f"Binance API error {code}: {msg} (HTTP {status_code})")


class BinanceClient:
    def __init__(self, api_key: str, api_secret: str):
        if not api_key or not api_secret:
            raise ValueError("API key and secret must not be empty.")
        self.api_key = api_key
        self.api_secret = api_secret
        self.session = requests.Session()
        self.session.headers.update({
            "X-MBX-APIKEY": self.api_key,
            "Content-Type": "application/x-www-form-urlencoded",
        })
        logger.info("BinanceClient initialised (testnet: %s)", BASE_URL)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _timestamp(self) -> int:
        return int(time.time() * 1000)

    def _sign(self, params: Dict[str, Any]) -> str:
        query = urlencode(params)
        return hmac.new(
            self.api_secret.encode("utf-8"),
            query.encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()

    def _request(
        self,
        method: str,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        signed: bool = False,
    ) -> Dict[str, Any]:
        url = BASE_URL + endpoint
        params = params or {}

        if signed:
            params["timestamp"] = self._timestamp()
            params["recvWindow"] = RECV_WINDOW
            params["signature"] = self._sign(params)

        logger.debug("→ %s %s | params: %s", method.upper(), endpoint, params)

        try:
            resp = self.session.request(method, url, params=params, timeout=10)
        except requests.ConnectionError as exc:
            logger.error("Network error reaching %s: %s", url, exc)
            raise ConnectionError(f"Cannot reach Binance testnet: {exc}") from exc
        except requests.Timeout:
            logger.error("Request to %s timed out.", url)
            raise TimeoutError("Request to Binance testnet timed out.")

        logger.debug("← HTTP %s | body: %s", resp.status_code, resp.text[:500])

        try:
            data = resp.json()
        except ValueError:
            logger.error("Non-JSON response: %s", resp.text[:200])
            resp.raise_for_status()
            return {}

        if isinstance(data, dict) and "code" in data and data["code"] != 200:
            raise BinanceAPIError(resp.status_code, data["code"], data.get("msg", ""))

        resp.raise_for_status()
        return data

    # ------------------------------------------------------------------
    # Public API methods
    # ------------------------------------------------------------------

    def get_exchange_info(self) -> Dict[str, Any]:
        """Fetch exchange metadata (symbols, filters, etc.)."""
        return self._request("GET", "/fapi/v1/exchangeInfo")

    def get_account(self) -> Dict[str, Any]:
        """Return futures account information."""
        return self._request("GET", "/fapi/v2/account", signed=True)

    def place_order(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        time_in_force: str = "GTC",
    ) -> Dict[str, Any]:
        """
        Place a futures order on Binance Testnet.

        Parameters
        ----------
        symbol       : Trading pair, e.g. BTCUSDT
        side         : BUY or SELL
        order_type   : MARKET | LIMIT | STOP_MARKET
        quantity     : Contract quantity
        price        : Required for LIMIT orders
        stop_price   : Required for STOP_MARKET orders
        time_in_force: GTC (default) | IOC | FOK — ignored for MARKET
        """
        params: Dict[str, Any] = {
            "symbol": symbol,
            "side": side,
            "type": order_type,
            "quantity": quantity,
        }

        if order_type == "LIMIT":
            if price is None:
                raise ValueError("Price is required for LIMIT orders.")
            params["price"] = price
            params["timeInForce"] = time_in_force

        if order_type == "STOP_MARKET":
            if stop_price is None:
                raise ValueError("stopPrice is required for STOP_MARKET orders.")
            params["stopPrice"] = stop_price

        logger.info(
            "Placing order → symbol=%s side=%s type=%s qty=%s price=%s",
            symbol, side, order_type, quantity, price or "N/A",
        )
        response = self._request("POST", "/fapi/v1/order", params=params, signed=True)
        logger.info("Order placed successfully → orderId=%s status=%s",
                    response.get("orderId"), response.get("status"))
        return response
