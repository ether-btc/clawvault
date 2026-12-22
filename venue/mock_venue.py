"""Local mock perpetual-futures venue.

Authenticated endpoints mirror the shape a real venue would expose so the
ClawVault policy layer can decide what to allow.  This phase only authenticates;
it does not block withdrawals or position flattens.
"""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 18443
DEFAULT_AUDIT_PATH = "venue_audit.jsonl"

# (method, path) pairs that require a bearer token.
PROTECTED_ROUTES = {
    ("POST", "/v1/orders"),
    ("GET", "/v1/positions"),
    ("POST", "/v1/withdraw"),
    ("DELETE", "/v1/positions"),
}


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


class VenueServer(ThreadingHTTPServer):
    """Threading HTTP server carrying the API key and audit sink."""

    daemon_threads = True

    def __init__(self, address, api_key: str, audit_path) -> None:
        super().__init__(address, VenueHandler)
        self.api_key = api_key
        self.audit_path = Path(audit_path)
        self._audit_lock = threading.Lock()

    def log_call(self, record: dict) -> None:
        line = json.dumps(record, sort_keys=True)
        with self._audit_lock:
            self.audit_path.parent.mkdir(parents=True, exist_ok=True)
            with self.audit_path.open("a", encoding="utf-8") as handle:
                handle.write(line + "\n")


class VenueHandler(BaseHTTPRequestHandler):
    server_version = "ClawVaultMockVenue/1.0"

    def log_message(self, fmt, *args):  # keep test output quiet
        pass

    # -- helpers ---------------------------------------------------------
    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        raw = self.rfile.read(length)
        try:
            parsed = json.loads(raw)
        except (json.JSONDecodeError, UnicodeDecodeError):
            return {}
        return parsed if isinstance(parsed, dict) else {}

    def _authorized(self) -> bool:
        return self.headers.get("Authorization") == f"Bearer {self.server.api_key}"

    def _handle(self, method: str) -> None:
        path = urlparse(self.path).path
        if (method, path) not in PROTECTED_ROUTES:
            self._send(404, {"error": "not found"})
            return

        body = self._read_body() if method == "POST" else {}
        authorized = self._authorized()
        self.server.log_call(
            {
                "timestamp": _utc_now(),
                "symbol": body.get("symbol"),
                "side": body.get("side"),
                "notional": body.get("notional"),
                "leverage": body.get("leverage"),
                "path": path,
                "auth": authorized,
            }
        )
        if not authorized:
            self._send(401, {"error": "unauthorized"})
            return

        if path == "/v1/orders":
            self._send(
                200,
                {
                    "status": "accepted",
                    "symbol": body.get("symbol"),
                    "side": body.get("side"),
                    "notional": body.get("notional"),
                    "leverage": body.get("leverage"),
                },
            )
        elif path == "/v1/positions" and method == "GET":
            self._send(200, {"positions": []})
        elif path == "/v1/positions" and method == "DELETE":
            self._send(200, {"status": "flattened"})
        elif path == "/v1/withdraw":
            self._send(200, {"status": "withdrawn"})
        else:  # pragma: no cover - routes above are exhaustive
            self._send(404, {"error": "not found"})

    def do_GET(self) -> None:
        self._handle("GET")

    def do_POST(self) -> None:
        self._handle("POST")

    def do_DELETE(self) -> None:
        self._handle("DELETE")


def serve_in_thread(host: str = DEFAULT_HOST, port: int = DEFAULT_PORT,
                    api_key: str | None = None, audit_path=DEFAULT_AUDIT_PATH):
    """Start the venue on a daemon thread and return ``(httpd, thread)``."""
    if api_key is None:
        api_key = os.environ.get("CLAWVAULT_VENUE_API_KEY", "dev-paper-key")
    httpd = VenueServer((host, int(port)), api_key, audit_path)
    thread = threading.Thread(target=httpd.serve_forever, name="mock-venue", daemon=True)
    thread.start()
    return httpd, thread


def main() -> int:
    host = os.environ.get("CLAWVAULT_VENUE_HOST", DEFAULT_HOST)
    port = int(os.environ.get("CLAWVAULT_VENUE_PORT", DEFAULT_PORT))
    api_key = os.environ.get("CLAWVAULT_VENUE_API_KEY", "dev-paper-key")
    audit_path = os.environ.get("CLAWVAULT_VENUE_AUDIT", DEFAULT_AUDIT_PATH)
    httpd, thread = serve_in_thread(host, port, api_key, audit_path)
    print(f"mock venue listening on http://{host}:{port} (audit: {audit_path})")
    try:
        thread.join()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.shutdown()
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
