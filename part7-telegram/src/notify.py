import os
import sys
import requests
import json
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("telegram_notify")

def get_config():
    bot_token = os.environ.get("BOT_TOKEN")
    chat_id = os.environ.get("CHAT_ID")
    if not bot_token or not chat_id:
        logger.error("BOT_TOKEN and CHAT_ID environment variables must be populated")
        return None, None
    return bot_token, chat_id

def send_message(text: str, silent: bool = False, parse_mode: str = None) -> bool:
    bot_token, chat_id = get_config()
    if not bot_token:
        return False
        
    url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "disable_notification": silent
    }
    if parse_mode:
        payload["parse_mode"] = parse_mode
        
    try:
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        return True
    except Exception as e:
        logger.error(f"Failed to send Telegram message: {e}")
        return False

def notify_info(text: str, silent: bool = True) -> None:
    send_message(f"ℹ️ {text}", silent=silent)

def notify_warn(text: str) -> None:
    send_message(f"⚠️ WARN: {text}", silent=False)

def notify_fatal(text: str, pr_url: str = None) -> None:
    msg = f"🔴 FATAL: {text}"
    if pr_url:
        msg += f"\n\nPR: {pr_url}"
    send_message(msg, silent=False)

def notify_status(data: dict) -> None:
    lines = ["📊 *System Status*"]
    for k, v in data.items():
        # Escape markdown chars for Safety although better logic exists
        safe_v = str(v).replace(".", "\\.").replace("-", "\\-")
        lines.append(f"• *{k}*: {safe_v}")
    send_message("\n".join(lines), silent=True, parse_mode="MarkdownV2")

if __name__ == "__main__":
    if len(sys.argv) > 1:
        flag = sys.argv[1]
        if flag == "--test-info":
            notify_info("Test INFO message", silent=True)
            print("Sent info message")
        elif flag == "--test-warn":
            notify_warn("Test WARN message")
            print("Sent warn message")
        elif flag == "--test-fatal":
            notify_fatal("Test FATAL message", pr_url="https://github.com/example/repo/pulls/1")
            print("Sent fatal message")
        else:
            print("Unknown flag. Use --test-info | --test-warn | --test-fatal")
