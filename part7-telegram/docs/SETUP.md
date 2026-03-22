# Telegram Bot Setup Guide

Follow these 5 steps to configure your OpenClaw Telegram Control Panel.

1. **Create the Bot**
   Open Telegram and search for `@BotFather`. Start a chat and type `/newbot`. Follow the prompts to choose a display name and a username (must end in `bot`). 

2. **Get your Bot Token**
   Once created, `@BotFather` will give you a token (e.g., `123456789:ABCdef...`). Keep this secret.
   
3. **Set the Initial Environment Variable**
   On your Azure VM (or locally for testing), run:
   ```bash
   export BOT_TOKEN="your_bot_token_here"
   ```

4. **Get your Chat ID**
   Go to your new bot in Telegram and send it a test message like "hello". Then, run the included script to fetch your specific chat ID:
   ```bash
   bash scripts/get-chat-id.sh
   ```
   *This ID ensures the bot only listens to you.*

5. **Save to Environment**
   Add both variables to your persistent environment (`/etc/environment` on the VM):
   ```
   BOT_TOKEN=your_bot_token_here
   CHAT_ID=your_chat_id_here
   ```
