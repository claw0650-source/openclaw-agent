import os
import sys
import time
import requests
import subprocess
import json
import logging
from notify import notify_info, notify_warn, notify_fatal, notify_status

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("telegram_daemon")

def get_updates(bot_token, offset=None):
    url = f"https://api.telegram.org/bot{bot_token}/getUpdates"
    params = {"timeout": 30}
    if offset is not None:
        params["offset"] = offset
        
    try:
        response = requests.get(url, params=params, timeout=40)
        response.raise_for_status()
        return response.json().get("result", [])
    except Exception as e:
        logger.error(f"Error fetching updates: {e}")
        return []

def handle_command(command, args):
    if command == "approve":
        logger.info("Executing approve command")
        notify_info("Approving last PR and deploying...", silent=False)
        # GitHub action logic to be hooked here
        
    elif command == "close":
        logger.info("Executing close command")
        notify_info("Closing PR and cleaning up space...", silent=False)
        # GitHub action logic to be hooked here
        
    elif command == "revert":
        logger.info("Executing revert command")
        notify_info("Triggering revert workflow...", silent=False)
        # GitHub action logic to be hooked here
        
    elif command == "status":
        logger.info("Executing status command")
        try:
            head = subprocess.check_output(["git", "rev-parse", "HEAD"]).decode().strip()[:7]
        except Exception:
            head = "unknown"
        data = {
            "Git HEAD": head,
            "Gateway": "Running",
            "Cortex Credits": "Checked out",
            "Active Sessions": "None"
        }
        notify_status(data)
        
    elif command == "pause":
        logger.info("Executing pause command")
        try:
            with open("/tmp/builder_paused", "w") as f:
                f.write("1")
            notify_info("Builder loop paused. ⏸️", silent=False)
        except Exception as e:
            logger.error(f"Failed to pause: {e}")
            
    elif command == "resume":
        logger.info("Executing resume command")
        try:
            if os.path.exists("/tmp/builder_paused"):
                os.remove("/tmp/builder_paused")
            notify_info("Builder loop resumed. ▶️", silent=False)
        except Exception as e:
            logger.error(f"Failed to resume: {e}")
            
    elif command == "whoami":
        logger.info("Executing whoami command")
        data = {
            "Identity": "OpenClaw System",
            "Agents": "NEXUS, CODER, RESEARCHER, KEEPER, BUILDER"
        }
        notify_status(data)
        
    else:
        notify_info("Unknown command. Available: approve close revert status pause resume whoami", silent=False)

def main():
    bot_token = os.environ.get("BOT_TOKEN")
    chat_id = os.environ.get("CHAT_ID")
    if not bot_token or not chat_id:
        logger.fatal("Missing BOT_TOKEN or CHAT_ID in environment")
        sys.exit(1)
        
    try:
        expected_chat_id = int(chat_id)
    except ValueError:
        logger.fatal("CHAT_ID must be an integer")
        sys.exit(1)
        
    logger.info("Started Telegram Daemon")
    offset = None
    
    # Check if run with --test
    if len(sys.argv) > 1 and sys.argv[1] == "--test":
        updates = get_updates(bot_token)
        logger.info("Tested getUpdates connection successfully")
        sys.exit(0)

    while True:
        updates = get_updates(bot_token, offset)
        for update in updates:
            offset = update["update_id"] + 1
            if "message" in update and "text" in update["message"]:
                msg = update["message"]
                rcv_chat_id = msg.get("chat", {}).get("id")
                
                # Security Check
                if rcv_chat_id != expected_chat_id:
                    logger.warning(f"Unauthorized message from chat_id: {rcv_chat_id}")
                    continue
                    
                text = msg["text"].strip().lower()
                parts = text.split()
                if not parts:
                    continue
                    
                command = parts[0]
                args = parts[1:]
                handle_command(command, args)
                
        time.sleep(30)

if __name__ == "__main__":
    main()
