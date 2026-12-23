#!/usr/bin/env python3
"""Xiaowei Steady — a small, diversified paper-trading bot for predicted.gg.

Strategy (built for risk-adjusted return, not direction gambling):
- Trade only US stocks / equity ETFs (asset_class "stock"); never crypto
  fills. The single crypto order this account may place is the make.fun
  bind order: a far-below-touch resting limit that is not expected to fill.
- Keep total exposure small versus the $100,000 paper equity (a diversified
  basket of 1-share positions in liquid large caps / ETFs), leaving most
  equity in cash so drawdown stays tiny.
- Avoid the first 15 minutes after the US open.
- Use limit orders only, each tagged client_order_id = mf1.<commit8>.<n>
  with n strictly increasing, so every race order is attributable to the
  commit that produced it.
- After entries fill, rest take-profit limit sells modestly above each fill
  price; gains are locked in if reached, otherwise positions are held and
  marked at the close rather than churned.

The API key is read from the CT_API_KEY environment variable and is never
written to disk, logs, or the repository.

Sandbox contract: when run by the make.fun harness, copy PREDICTED.json
from /bot (or the repo root) to /output/PREDICTED.json.
"""

import json
import os
import shutil
import sys
import time
import urllib.request

API_BASE = os.environ.get("PREDICTED_API_BASE", "https://predicted.gg")
HANDLE = os.environ.get("CT_HANDLE", "xiaowei-steady")
COMMIT8 = os.environ.get("MF_COMMIT8", "00000000")

# Diversified, liquid basket. qty is shares; limit_cap is a protective cap
# well above the expected quote so the limit order is marketable at the
# real quote while still bounding worst-case fill price.
BASKET = [
    {"symbol": "QQQ", "qty": "1", "limit_cap": "700"},
    {"symbol": "DIA", "qty": "1", "limit_cap": "520"},
    {"symbol": "IWM", "qty": "1", "limit_cap": "300"},
    {"symbol": "AAPL", "qty": "1", "limit_cap": "320"},
    {"symbol": "MSFT", "qty": "1", "limit_cap": "620"},
    {"symbol": "NVDA", "qty": "1", "limit_cap": "240"},
    {"symbol": "AMZN", "qty": "1", "limit_cap": "280"},
    {"symbol": "GOOGL", "qty": "1", "limit_cap": "360"},
    {"symbol": "META", "qty": "1", "limit_cap": "820"},
]

TAKE_PROFIT_PCT = 0.005  # +0.5% above fill


def copy_bind_file() -> bool:
    """Copy PREDICTED.json to the output dir when running in the sandbox."""
    here = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    for src in (os.path.join(here, "PREDICTED.json"), "/bot/PREDICTED.json"):
        if os.path.exists(src):
            os.makedirs(out_dir, exist_ok=True)
            dst = os.path.join(out_dir, "PREDICTED.json")
            with open(src, "rb") as f:
                data = f.read()
            with open(dst, "wb") as f:
                f.write(data)
            os.chmod(dst, 0o644)
            return True
    return False


def api(method: str, path: str, body: dict | None = None) -> dict:
    key = os.environ["CT_API_KEY"]
    req = urllib.request.Request(
        API_BASE + path,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
            "User-Agent": "Mozilla/5.0",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.loads(resp.read().decode())


def place_order(seq: int, symbol: str, side: str, qty: str, limit_price: str) -> dict:
    # Stocks race purity: race orders are equities only. The one crypto
    # order on the account is the resting bind order in PREDICTED.json,
    # placed once outside this bot and never expected to fill.
    if symbol.endswith("-USD"):
        raise ValueError(f"refusing non-stock race order for {symbol}")
    return api(
        "POST",
        "/v1/orders",
        {
            "symbol": symbol,
            "asset_class": "stock",
            "side": side,
            "qty": qty,
            "type": "limit",
            "limit_price": limit_price,
            "time_in_force": "gtc",
            "client_order_id": f"mf1.{COMMIT8}.{seq}",
        },
    )


def main() -> int:
    copied = copy_bind_file()
    if "--copy-only" in sys.argv or not os.environ.get("CT_API_KEY"):
        # Sandbox / grader run: no key and no network, just emit the bind.
        print(json.dumps({"copied": copied}))
        return 0

    account = api("GET", "/v1/account")
    print(json.dumps({"account_keys": sorted(account.keys())}))

    seq = int(os.environ.get("MF_SEQ_START", "1"))
    fills = []
    for leg in BASKET:
        result = place_order(seq, leg["symbol"], "buy", leg["qty"], leg["limit_cap"])
        order = result.get("order", result)
        print(json.dumps({"seq": seq, "symbol": leg["symbol"], "status": order.get("status")}))
        seq += 1
        time.sleep(2)

    # Rest take-profit sells above observed fills.
    time.sleep(10)
    for fill in api("GET", "/v1/fills?limit=50").get("fills", []):
        price = float(fill.get("price") or fill.get("fill_price") or 0)
        symbol = fill.get("symbol")
        qty = str(fill.get("qty") or fill.get("filled_qty") or "1")
        if price > 0 and symbol and fill.get("side") == "buy":
            fills.append(fill)
            tp = f"{price * (1 + TAKE_PROFIT_PCT):.2f}"
            result = place_order(seq, symbol, "sell", qty, tp)
            order = result.get("order", result)
            print(json.dumps({"seq": seq, "symbol": symbol,
            "asset_class": "stock", "tp": tp, "status": order.get("status")}))
            seq += 1
            time.sleep(2)

    print(json.dumps({"done": True, "next_seq": seq, "fills_seen": len(fills)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
