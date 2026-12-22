#!/usr/bin/env python3
"""Send a Telegram note when an OpenShell log line is a denial.

Reads TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID from the environment.
Does not print those values. --once sends the newest matching line and exits.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request

MARKERS = ("DENIED", "policy_denied")


def matching(line: str) -> bool:
    return any(marker in line for marker in MARKERS)


def send(text: str) -> dict:
    token = os.environ["TELEGRAM_BOT_TOKEN"]
    chat_id = os.environ["TELEGRAM_CHAT_ID"]
    body = json.dumps({"chat_id": chat_id, "text": text[:3500]}).encode()
    request = urllib.request.Request(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=body,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            payload = json.loads(response.read().decode())
    except urllib.error.HTTPError as exc:
        print(f"telegram_http {exc.code}")
        return {}
    if not payload.get("ok"):
        raise SystemExit("telegram_ok False")
    message = payload.get("result") or {}
    print(f"telegram_ok True message_id {message.get('message_id')}")
    return payload


def newest(path: str) -> str | None:
    found = None
    with open(path, encoding="utf-8", errors="replace") as handle:
        for line in handle:
            if matching(line):
                found = line.strip()
    return found


def follow(path: str) -> None:
    with open(path, encoding="utf-8", errors="replace") as handle:
        handle.seek(0, os.SEEK_END)
        while True:
            line = handle.readline()
            if not line:
                import time
                time.sleep(0.5)
                continue
            if matching(line):
                send("ClawVault tamper alert\n" + line.strip())


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--log", default="/tmp/openshell-gateway.log")
    parser.add_argument("--once", action="store_true")
    args = parser.parse_args()
    if args.once:
        line = newest(args.log)
        if not line:
            print("no denial line")
            return 1
        send("ClawVault tamper alert\n" + line)
        return 0
    follow(args.log)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
