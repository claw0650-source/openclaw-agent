#!/usr/bin/env python3
"""
notify_telegram.py - Send Telegram notifications from GH Actions.
Usage:
  python3 notify_telegram.py info "message" [--silent]
  python3 notify_telegram.py warn "message"
  python3 notify_telegram.py fatal "message"

Reads BOT_TOKEN and CHAT_ID from environment.
"""
import os
import sys
import json
import urllib.request


def send(bot_token: str, chat_id: str, text: str, disable_notification: bool = False):
    payload = json.dumps({
        "chat_id": chat_id,
        "text": text,
        "disable_notification": disable_notification,
        "parse_mode": "HTML",
    }).encode()
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{bot_token}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode())


def main():
    if len(sys.argv) < 3:
        print("Usage: notify_telegram.py <info|warn|fatal> <message> [--silent]")
        sys.exit(1)

    level = sys.argv[1].lower()
    message = sys.argv[2]
    silent = "--silent" in sys.argv

    bot_token = os.environ.get("BOT_TOKEN", "")
    chat_id = os.environ.get("CHAT_ID", "")

    if not bot_token or not chat_id:
        print("[notify] BOT_TOKEN or CHAT_ID not set - skipping Telegram notification")
        sys.exit(0)

    # Determine notification behavior per level
    if level == "info":
        disable_notification = True  # INFO is always silent
    elif level == "warn":
        disable_notification = silent
    elif level == "fatal":
        disable_notification = False  # FATAL always buzzes
    else:
        disable_notification = silent

    prefix_map = {"info": "[INFO]", "warn": "[WARN]", "fatal": "[FATAL]"}
    prefix = prefix_map.get(level, f"[{level.upper()}]")
    full_message = f"{prefix} {message}"

    try:
        result = send(bot_token, chat_id, full_message, disable_notification)
        print(f"[notify] Sent {level} notification: {result.get('ok')}")
    except Exception as e:
        print(f"[notify] Failed to send Telegram notification: {e}", file=sys.stderr)
        # Don't fail the whole workflow on notification error
        sys.exit(0)


if __name__ == "__main__":
    main()
