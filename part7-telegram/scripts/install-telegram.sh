#!/bin/bash
set -e

echo "Installing Telegram daemon service..."
sudo cp /home/azureuser/openclaw/part7-telegram/scripts/telegram.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable telegram.service
sudo systemctl start telegram.service
sudo systemctl status telegram.service --no-pager
echo "Telegram daemon installed and started!"
