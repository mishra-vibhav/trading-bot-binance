# Binance Futures Testnet Trading Bot

A clean, production-structured Python CLI application that places **Market**, **Limit**, and **Stop-Market** orders on the Binance Futures Testnet (USDT-M).

---

## Project Structure

```
trading_bot/
├── bot/
│   ├── __init__.py
│   ├── client.py          # Binance REST API client wrapper
│   ├── orders.py          # Order placement logic & response formatting
│   ├── validators.py      # Input validation with clear error messages
│   ├── logging_config.py  # Structured file + console logging
│   └── cli.py             # CLI entry point (argparse)
├── logs/
│   └── trading_bot_YYYYMMDD.log   # Auto-generated daily log file
├── README.md
└── requirements.txt
```

---

## Setup

### 1. Prerequisites

- Python 3.10+
- A Binance Futures Testnet account → https://testnet.binancefuture.com

### 2. Generate Testnet API Credentials

1. Log in at https://testnet.binancefuture.com
2. Navigate to **API Management**
3. Click **Generate Key** → copy your **API Key** and **Secret Key**

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Set Environment Variables (recommended)

```bash
# Linux / macOS
export BINANCE_API_KEY="your_api_key_here"
export BINANCE_API_SECRET="your_api_secret_here"

# Windows (PowerShell)
$env:BINANCE_API_KEY = "your_api_key_here"
$env:BINANCE_API_SECRET = "your_api_secret_here"
```

Alternatively, pass credentials directly with `--api-key` and `--api-secret` flags (see examples below).

---

## How to Run

Run commands from the **project root** (the folder containing `bot/`):

```bash
# General syntax
python -m bot.cli --symbol SYMBOL --side SIDE --type ORDER_TYPE --quantity QTY [--price PRICE] [--stop-price STOP_PRICE]
```

### Place a MARKET Order

```bash
# BUY 0.001 BTC at market price
python -m bot.cli --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001

# SELL 0.01 ETH at market price
python -m bot.cli --symbol ETHUSDT --side SELL --type MARKET --quantity 0.01
```

### Place a LIMIT Order

```bash
# SELL 0.001 BTC when price hits 70,000 USDT
python -m bot.cli --symbol BTCUSDT --side SELL --type LIMIT --quantity 0.001 --price 70000

# BUY 0.01 ETH with a GTC limit at 3,000 USDT
python -m bot.cli --symbol ETHUSDT --side BUY --type LIMIT --quantity 0.01 --price 3000 --tif GTC
```

### Place a STOP-MARKET Order (Bonus)

```bash
# Trigger a market BUY if BTC price rises to 68,000
python -m bot.cli --symbol BTCUSDT --side BUY --type STOP_MARKET --quantity 0.001 --stop-price 68000
```

### Override API Credentials Inline

```bash
python -m bot.cli \
  --api-key YOUR_KEY --api-secret YOUR_SECRET \
  --symbol BTCUSDT --side BUY --type MARKET --quantity 0.001
```

---

## CLI Arguments Reference

| Argument | Required | Description |
|---|---|---|
| `--symbol` | ✅ | Trading pair (e.g. `BTCUSDT`, `ETHUSDT`) |
| `--side` | ✅ | `BUY` or `SELL` |
| `--type` | ✅ | `MARKET`, `LIMIT`, or `STOP_MARKET` |
| `--quantity` | ✅ | Contract quantity (positive float) |
| `--price` | LIMIT only | Limit price |
| `--stop-price` | STOP_MARKET only | Trigger price |
| `--tif` | Optional | Time-in-force: `GTC` (default), `IOC`, `FOK` |
| `--api-key` | Optional* | API key (overrides env var) |
| `--api-secret` | Optional* | API secret (overrides env var) |

*Required if env vars not set.

---

## Sample Output

### MARKET order
```
┌─── ORDER REQUEST SUMMARY ───────────────────┐
│  Symbol     : BTCUSDT
│  Side       : BUY
│  Type       : MARKET
│  Quantity   : 0.001
└──────────────────────────────────────────────┘

╔══════════════════════════════════════════╗
║           ORDER RESPONSE DETAILS         ║
╠══════════════════════════════════════════╣
  Order ID      : 4085139245
  Symbol        : BTCUSDT
  Side          : BUY
  Type          : MARKET
  Status        : FILLED
  Orig Qty      : 0.001
  Executed Qty  : 0.001
  Avg Price     : 67342.10
  Time in Force : GTC
  Client Order  : web_abc123
╚══════════════════════════════════════════╝

✓ Order placed successfully!
```

---

## Logging

Logs are written to `logs/trading_bot_YYYYMMDD.log` automatically.

- **DEBUG**: Full request parameters and raw API responses
- **INFO**: Order lifecycle events (placed, filled, errors)
- **WARNING**: Validation failures

Console output only shows WARNING+ to stay clean during normal use.

---

## Error Handling

The bot handles:

| Error Type | Behaviour |
|---|---|
| Invalid CLI input | Clear validation message + exit code 2 |
| Binance API errors | Human-readable message with error code |
| Network failures | Descriptive connection error |
| Timeouts | Timeout error with guidance |
| Unexpected errors | Full traceback in log file |

---

## Assumptions

- The bot targets **USDT-M Futures** exclusively via `https://testnet.binancefuture.com`
- No python-binance library is used — all API calls are raw HMAC-signed REST requests via `requests`
- Quantity precision is left to the caller; Binance will reject orders that violate symbol-specific `LOT_SIZE` filters
- Log files rotate daily by filename; no automatic deletion is performed

---

## Dependencies

```
requests>=2.31.0
```

Standard library only otherwise (no third-party CLI framework needed).
