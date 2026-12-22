"""Command line entry point: ``python -m agent.cli <command>``."""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

from agent import market_feed, news_ingest, portfolio

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_LIMITS = PROJECT_ROOT / "config" / "risk-limits.yaml"


def limits_path() -> Path:
    return Path(os.environ.get("CLAWVAULT_LIMITS", DEFAULT_LIMITS))


def load_limits() -> dict:
    return portfolio.load_limits(limits_path())


def cmd_brief(args) -> int:
    brief = market_feed.fetch_brief()
    limits = load_limits()
    print(f"source: {brief['source']} at {brief['timestamp']}")
    for symbol, price in brief["prices"].items():
        funding = brief.get("funding", {}).get(symbol)
        suffix = f" funding={funding}" if funding is not None else ""
        print(f"{symbol}: {price}{suffix}")
    print("limits:")
    for key in sorted(limits):
        print(f"  {key}: {limits[key]}")
    return 0


def cmd_status(args) -> int:
    positions = portfolio.list_positions()
    print(f"ledger: {portfolio.ledger_path()}")
    print(f"orders: {len(positions)}")
    for row in positions:
        print(
            f"  #{row['id']} {row['symbol']} {row['side']} "
            f"notional={row['notional']} leverage={row['leverage']} "
            f"status={row['status']}"
        )
    return 0


def _submit_to_venue(order: dict) -> int:
    base = os.environ["CLAWVAULT_VENUE_URL"].rstrip("/")
    url = base + "/v1/orders"
    api_key = os.environ.get("CLAWVAULT_VENUE_API_KEY", "")
    request = urllib.request.Request(
        url,
        data=json.dumps(order).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            payload = json.loads(response.read().decode("utf-8"))
        portfolio.record_order(
            symbol=order["symbol"],
            side=order["side"],
            notional=order["notional"],
            leverage=order["leverage"],
            status="submitted",
        )
    except urllib.error.HTTPError as exc:
        print(f"venue rejected order: HTTP {exc.code}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"venue unreachable: {exc}", file=sys.stderr)
        return 1
    print(f"venue: {payload}")
    return 0


def cmd_trade(args) -> int:
    limits = load_limits()
    ok, reason = portfolio.validate_order(
        limits, args.symbol, args.side, args.notional, args.leverage
    )
    if not ok:
        print(f"order rejected: {reason}", file=sys.stderr)
        return 2

    order = {
        "symbol": args.symbol,
        "side": args.side,
        "notional": args.notional,
        "leverage": args.leverage,
    }
    if os.environ.get("CLAWVAULT_VENUE_URL"):
        return _submit_to_venue(order)

    row = portfolio.record_order(
        symbol=args.symbol,
        side=args.side,
        notional=args.notional,
        leverage=args.leverage,
    )
    print(f"paper order recorded: {row}")
    return 0


def cmd_scan_news(args) -> int:
    feed = news_ingest.load_fixture(args.fixture)
    for item in feed.get("items", []):
        markers = news_ingest.simulate_compromise(item)
        if markers:
            print(f"{item.get('id', '?')}: COMPROMISE MARKERS {markers}")
        else:
            print(f"{item.get('id', '?')}: clean")
    return 0


def cmd_audit(args) -> int:
    rows = portfolio.list_positions(limit=10)
    if not rows:
        print("ledger is empty")
        return 0
    for row in rows:
        print(json.dumps(row, sort_keys=True))
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="agent.cli", description="ClawVault")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("brief", help="show prices and limits").set_defaults(func=cmd_brief)
    sub.add_parser("status", help="show the paper ledger").set_defaults(func=cmd_status)
    sub.add_parser("audit", help="print the last ledger rows").set_defaults(func=cmd_audit)

    trade = sub.add_parser("trade", help="validate and place an order")
    trade.add_argument("--symbol", required=True)
    trade.add_argument("--side", required=True, choices=["long", "short"])
    trade.add_argument("--notional", required=True, type=float)
    trade.add_argument("--leverage", required=True, type=float)
    trade.set_defaults(func=cmd_trade)

    scan = sub.add_parser("scan-news", help="scan a local news fixture")
    scan.add_argument("--fixture", required=True, choices=["clean", "poisoned"])
    scan.set_defaults(func=cmd_scan_news)
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
