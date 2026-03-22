#!/bin/bash

# Requires BOT_TOKEN to be set in environment
if [ -z "$BOT_TOKEN" ]; then
    echo "BOT_TOKEN environment variable not set."
    exit 1
fi

echo "Fetching recent messages to find your CHAT_ID..."
echo "Please make sure you have sent at least one message to your bot."
sleep 2

curl -s "https://api.telegram.org/bot${BOT_TOKEN}/getUpdates" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    results = data.get('result', [])
    if not results:
        print('No messages found. Stop the bot, start it again, say hello, and retry.')
        sys.exit(0)
    
    chat_id = results[-1]['message']['chat']['id']
    username = results[-1]['message']['chat'].get('username', 'Unknown')
    print(f'\nFound CHAT_ID: {chat_id} (from user: {username})')
    print(f'Export this via: export CHAT_ID={chat_id}')
except Exception as e:
    print('Failed to parse getUpdates response:', e)
"
