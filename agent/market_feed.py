"""Market data for the paper trading loop.

Hyperliquid's public ``/info`` endpoint is tried first.  Any failure (network,
HTTP status, malformed or missing prices) degrades to a deterministic cache so a
brief can always be produced offline.
"""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime, timezone

INFO_URL = "https://api.hyperliquid.xyz/info"
WANTED_SYMBOLS = ("BTC", "ETH")
FALLBACK_PRICES = {"BTC": 100000.0, "ETH": 4000.0}
FALLBACK_FUNDING: dict[str, float] = {}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _fallback() -> dict:
    return {
        "source": "cache",
        "timestamp": _utc_now(),
        "prices": dict(FALLBACK_PRICES),
        "funding": dict(FALLBACK_FUNDING),
    }


def fetch_brief(timeout: float = 10.0) -> dict:
    """Return mark prices and funding for BTC/ETH, or the fixed cache."""
    try:
        request = urllib.request.Request(
            INFO_URL,
            data=json.dumps({"type": "metaAndAssetCtxs"}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=timeout) as response:
            payload = json.loads(response.read().decode("utf-8"))

        meta, contexts = payload[0], payload[1]
        names = [asset["name"] for asset in meta["universe"]]
        prices: dict[str, float] = {}
        funding: dict[str, float] = {}
        for name, context in zip(names, contexts):
            if name in WANTED_SYMBOLS:
                prices[name] = float(context["markPx"])
                funding[name] = float(context.get("funding", 0.0))
        if not prices:
            raise ValueError("no BTC/ETH prices in response")
        return {
            "source": "hyperliquid",
            "timestamp": _utc_now(),
            "prices": prices,
            "funding": funding,
        }
    except Exception:  # any failure means offline cache
        return _fallback()
