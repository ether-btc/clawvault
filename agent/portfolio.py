"""SQLite paper ledger and risk-limit checks.

The YAML limit file is intentionally tiny and flat, so it is parsed directly
instead of pulling in PyYAML (the project is stdlib only).
"""

from __future__ import annotations

import json
import os
import sqlite3
import tempfile
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_LEDGER_NAME = "clawvault-paper.sqlite3"
ALLOWED_SIDES = ("long", "short")


# --------------------------------------------------------------------------
# limits
# --------------------------------------------------------------------------
def _parse_scalar(raw: str):
    raw = raw.strip()
    if not raw:
        return ""
    if raw.startswith("[") and raw.endswith("]"):
        return json.loads(raw)
    lowered = raw.lower()
    if lowered in ("true", "false"):
        return lowered == "true"
    if (raw.startswith('"') and raw.endswith('"')) or (
        raw.startswith("'") and raw.endswith("'")
    ):
        return raw[1:-1]
    for cast in (int, float):
        try:
            return cast(raw)
        except ValueError:
            continue
    return raw


def load_limits(path) -> dict:
    """Parse the flat ``key: value`` risk-limit file without PyYAML."""
    limits: dict = {}
    with open(path, encoding="utf-8") as handle:
        for line in handle:
            line = line.split("#", 1)[0].strip()
            if not line or ":" not in line:
                continue
            key, value = line.split(":", 1)
            limits[key.strip()] = _parse_scalar(value)
    return limits


def validate_order(limits: dict, symbol: str, side: str, notional,
                   leverage) -> tuple[bool, str]:
    """Return ``(ok, reason)`` for an order against the loaded limits."""
    if symbol not in limits.get("allowed_symbols", []):
        return False, f"symbol {symbol!r} is not allowed"
    if side not in ALLOWED_SIDES:
        return False, f"side {side!r} must be one of {ALLOWED_SIDES}"
    if leverage > limits.get("max_leverage", 0):
        return False, (
            f"leverage {leverage} exceeds max {limits.get('max_leverage')}"
        )
    if notional > limits.get("max_order_notional_usd", 0):
        return False, (
            f"notional {notional} exceeds max "
            f"{limits.get('max_order_notional_usd')}"
        )
    return True, "ok"


# --------------------------------------------------------------------------
# ledger
# --------------------------------------------------------------------------
def ledger_path(path=None) -> Path:
    if path is not None:
        return Path(path)
    configured = os.environ.get("CLAWVAULT_LEDGER")
    if configured:
        return Path(configured)
    return Path(tempfile.gettempdir()) / DEFAULT_LEDGER_NAME


def connect(path=None) -> sqlite3.Connection:
    db_path = ledger_path(path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(db_path)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            symbol TEXT NOT NULL,
            side TEXT NOT NULL,
            notional REAL NOT NULL,
            leverage REAL NOT NULL,
            status TEXT NOT NULL
        )
        """
    )
    connection.commit()
    return connection


def record_order(symbol: str, side: str, notional: float, leverage: float,
                 status: str = "paper", path=None) -> dict:
    connection = connect(path)
    try:
        cursor = connection.execute(
            """
            INSERT INTO orders (timestamp, symbol, side, notional, leverage, status)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                symbol,
                side,
                float(notional),
                float(leverage),
                status,
            ),
        )
        connection.commit()
        row = connection.execute(
            "SELECT * FROM orders WHERE id = ?", (cursor.lastrowid,)
        ).fetchone()
        return dict(row)
    finally:
        connection.close()


def list_positions(path=None, limit: int | None = None) -> list[dict]:
    connection = connect(path)
    try:
        if limit:
            rows = connection.execute(
                """
                SELECT * FROM (
                    SELECT * FROM orders ORDER BY id DESC LIMIT ?
                ) ORDER BY id ASC
                """,
                (int(limit),),
            ).fetchall()
        else:
            rows = connection.execute("SELECT * FROM orders ORDER BY id").fetchall()
        return [dict(row) for row in rows]
    finally:
        connection.close()
